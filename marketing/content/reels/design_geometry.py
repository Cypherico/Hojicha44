"""Extract the exact design geometry used in the Hojicha44 motion graphics."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys
from io import StringIO

import cadquery as cq
import ezdxf
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "hardware/case"))
sys.path.insert(0, str(ROOT / "hardware/pcb/generators"))
import gen_cover as cover
import gen_case as case
import params
from check_board import committed_pads
from frame import read_design


def board_revision(revision):
    path = "layout/generated/v2/outlines/board.dxf"
    dxf = subprocess.check_output(["git", "show", f"{revision}:{path}"], cwd=ROOT, text=True)
    board = [[], []]
    for entity in ezdxf.read(StringIO(dxf)).modelspace():
        if entity.dxftype() == "ARC":
            points = [list(v)[:2] for v in entity.flattening(.0015)]
        else:
            points = [list(entity.dxf.start)[:2], list(entity.dxf.end)[:2]]
        board[int(points[0][0] > params.MIRROR_AX)].append(points)
    return board


def interpolate_y(edges, x):
    edges = [segment for edge in edges for segment in zip(edge, edge[1:])]
    return max(y + (y2-y) * (x-x1)/(x2-x1) for (x1,y),(x2,y2) in edges
               if min(x1, x2) <= x <= max(x1, x2) and x1 != x2)


def top_loops(solid):
    z = solid.BoundingBox().zmax
    return [
        [[list(v.toTuple())[:2] for v in wire.sample(.07)[0]] for wire in
         [face.outerWire(), *face.innerWires()]]
        for face in solid.Faces() if abs(face.Center().z - z) < .0001
        and face.geomType() == "PLANE" and face.normalAt().z > .99
    ]


def openings():
    plate = ROOT / "hardware/plate/Hojicha44-Left-plate.dxf"
    holes = case.read_cutouts(str(plate))
    assert len(holes) == 22
    width, height = params.CAP_FOOT_W, params.CAP_FOOT_H
    gap = 2 * params.CAP_CLEAR
    caps = [top_loops(cover.rrect(width, height, params.CAP_ROUND, x, y, angle, 0, 1))[0][0]
            for x, y, angle in holes]
    cutters = [cover.rrect(width + gap, h, params.CAP_ROUND, x, y, angle, 0, 1)
               for x, y, angle, h in cover.key_openings(holes, height + gap)]
    merged = sorted(cutters[0].fuse(*cutters[1:]).clean().Solids(),
                    key=lambda solid: solid.Volume(), reverse=True)
    counts = [sum(solid.isInside(cq.Vector(x, y, .5)) for x, y, _ in holes)
              for solid in merged]
    assert counts == [18, 3, 1], counts
    return {"cap_footprints": caps, "centers": holes, "merged": [top_loops(s)[0] for s in merged],
            "counts": counts, "cap_size": [width, height],
            "radius": params.CAP_ROUND, "clearance": params.CAP_CLEAR}


def routed_key():
    path = ROOT / "hardware/pcb/kicad/Hojicha44-Left.kicad_pcb"
    board = read_design(path)
    names = dict(re.findall(r'^\s*\(net (\d+) "([^"]+)"\)', board, re.M))
    pads_from_board = committed_pads(path)
    rows = [p for p in pads_from_board if p[0] in ("SW_L09", "D_L09") and p[7]]
    nets = {p[7] for p in rows}
    tracks = []
    for ax, ay, bx, by, layer, net in re.findall(
            r'\(segment \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\)'
            r' \(width [-\d.]+\) \(layer "([FB])\.Cu"\) \(net (\d+)\)', board):
        # read_design already returns the model's y-up coordinates.
        tracks.append([float(ax), float(ay), float(bx), float(by), layer, names.get(net, "")])
    assert len(nets) == 3 and nets <= {track[-1] for track in tracks}, nets
    # committed_pads reads KiCad storage coordinates, so flip its Y once.
    pads = [[p[0], p[1], p[2], -p[3], p[7]] for p in rows]
    for ref, pad, x, y, net in pads:
        error = min(np.hypot(px - x, py - y) for a, b, c, d, _, name in tracks
                    if name == net for px, py in ((a, b), (c, d)))
        assert error < .001, (ref, pad, net, error)
    tracks = [track for track in tracks if track[-1] in nets]
    degree = Counter((x, y, net) for a, b, c, d, _, net in tracks
                     for x, y in ((a, b), (c, d)))
    junctions = {point for point, count in degree.items() if count != 2}
    for _, _, x, y, _, _, _, net, *_ in pads_from_board:
        if net in nets:
            point = (round(x, 3), round(-y, 3), net)
            if point in degree:
                junctions.add(point)
    for x, y, number in re.findall(
            r'\(via \(at ([-\d.]+) ([-\d.]+)\)[^\n]*?\(net (\d+)\)', board):
        point = (float(x), float(y), names.get(number))
        if point in degree:
            junctions.add(point)
    assert {(x, y, net) for _, _, x, y, net in pads} <= junctions
    return {"nodes": sorted(junctions), "nets": sorted(nets), "tracks": tracks}


def main(output):
    old, new = [board_revision(rev) for rev in ("81c1835^", "81c1835")]
    x = np.linspace(192, 201, 901)
    offsets = [abs(interpolate_y(old[1], v) - interpolate_y(new[1], v)) for v in x]
    peak = float(x[np.argmax(offsets)])
    bump = [peak, interpolate_y(old[1], peak), interpolate_y(new[1], peak)]
    assert .39 < max(offsets) < .43, (bump, max(offsets))
    output.write_text(json.dumps({"mirror": {"old": old, "new": new, "bump": bump,
                                           "axis": params.MIRROR_AX},
                                  "opening": openings(), "key": routed_key()}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
