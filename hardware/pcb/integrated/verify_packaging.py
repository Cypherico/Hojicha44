#!/usr/bin/env python3
"""Check the routed antenna keepout against the real board and installed pack."""
import argparse
import json
from pathlib import Path
import re
import sys

from shapely.affinity import rotate, translate
from shapely.geometry import Point, Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "case"))
from battery_clearance import footprints, gen_case
import params
from specctra import outline, split_top


def polygon(block):
    return Polygon((float(x), -float(y)) for x, y in re.findall(r"\(xy ([-.\d]+) ([-.\d]+)\)", block))


def inspect(board, pack, half):
    items = list(split_top(board.read_text()))
    exclusions = [zone for node, zone in items if node == "zone" and '(keepout' in zone]
    for layer in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"):
        for rule in exclusions:
            if not (f'"{layer}"' in rule and all(f"({feature} not_allowed)" in rule for feature in
                                                ("tracks", "vias", "pads", "copperpour"))):
                raise ValueError('An antenna exclusion allows copper or omits a copper layer')
    antenna = max(map(polygon, exclusions), key=lambda poly: poly.area)
    edge = Polygon((x, -y) for x, y in outline(items))
    length, width, _ = pack["max_finished_pack_mm"]
    body = translate(rotate(box(-length/2, -width/2, length/2, width/2), pack["angle_deg"],
                            origin=(0, 0)), *pack["center_mm"])
    _, enclosure = gen_case.build_half(half, include_battery_well=False)
    magnets = [Point(*p).buffer(params.MAG_DIA/2) for p in enclosure["mag_stations"]]
    gnd_vias = []
    components = dict((ref, (x, y, turn, block)) for ref, x, y, turn, block in footprints(board))
    ref = f"U_{half[0]}2"
    x_pm, y_pm, _, _ = components[ref]
    for kind, via in items:
        if kind == "via" and '(net "/GND")' in via:
            x, y = map(float, re.search(r"\(at ([-.\d]+) ([-.\d]+)\)", via).groups())
            if abs(x_pm - x) < 1.75 and abs(y_pm - y) < 1.75:
                gnd_vias.append([x, y])
    if not (gnd_vias):
        raise ValueError(f"{half}: QFN exposed pad lacks a direct plane via")
    if not (edge.covers(antenna) and body.distance(antenna) > 0):
        raise ValueError(half)
    return {
        "antenna_keepout_mm2": round(antenna.area, 3),
        "nearest_PCB_edge_mm": round(antenna.distance(edge.boundary), 3),
        "nearest_pack_plan_mm": round(antenna.distance(body), 3),
        "nearest_magnet_plan_mm": round(min(antenna.distance(m) for m in magnets), 3),
        "QFN_exposed_pad_GND_vias_mm_KiCad": gnd_vias,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("boards", type=Path)
    cli.add_argument("clearance", type=Path)
    args = cli.parse_args()
    packs = json.loads(args.clearance.read_text())
    print(json.dumps({h: inspect(args.boards / f"Hojicha44-Integrated-{h}.kicad_pcb",
                                 packs[h]["mockups"]["LiPol"], h)
                      for h in ("Left", "Right")}, indent=2))


if __name__ == "__main__":
    main()
