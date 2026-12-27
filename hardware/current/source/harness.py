"""Inert ribbon study. The route stops at the header mating datum."""

import json
import math
import sys
from pathlib import Path

import cadquery as cq
import numpy as np
from battery_clearance import intersects_xy, moving_geometry, wire_route
from fit import prism, refs
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

v = Path(sys.argv[1])
m = v / "Mechanical"
for h in ["Left", "Right"]:
    name = "Hojicha44-Integrated-" + h
    pcb = v / "KiCad" / (name + ".kicad_pcb")
    fs = refs(pcb, h)
    x, y, _ = fs["J2"]
    sy = 0 if h == "Left" else 1.9

    info = json.load(
        open("hardware/pcb/integrated/evidence/v0.7.6/mechanical-fit.json")
    )[h]["battery"]
    a, b = info["center_mm"]
    t = math.radians(info["angle_deg"])
    start = (a + 26.5 * math.cos(t), b + 26.5 * math.sin(t))
    stop = (x, sy - 2)
    xx, yy = np.meshgrid(np.arange(65, 254, 0.5), np.arange(-35, 18, 0.5))
    obs = moving_geometry(h, pcb)
    ceiling = np.full(xx.shape, 0.0)
    blocked = unary_union([o.plan for o in obs if o.z - 0.4 < -3.30])
    ceiling[intersects_xy(blocked, xx, yy)] = -10
    route = wire_route(xx, yy, ceiling, start, stop)
    if not route:
        raise RuntimeError(h)
    points = [start] + route["waypoints_mm"][1:-1] + [stop]
    line = LineString(points).simplify(0.32)
    print(
        h,
        "waypoints",
        line.wkt,
        "length",
        line.length,
        "clearance to joints",
        line.distance(blocked),
    )
    z = -3.98
    # A floor envelope and two right-angle changes in the YZ plane.
    floor = prism(line.buffer(1.4, quad_segs=10), z - 0.55, z + 0.55)

    # Width 2.8 mm across the lower turn. Use a circular sector swept in YZ.
    def elbow(dx, dy, cx, cy, cz, upper):
        angles = (
            np.linspace(-math.pi / 2, 0, 25)
            if not upper
            else np.linspace(math.pi / 2, math.pi, 25)
        )
        poly = Polygon(
            [
                (r * math.cos(a), r * math.sin(a))
                for r, angles2 in [(2.55, angles), (1.45, angles[::-1])]
                for a in angles2
            ]
        )
        s = prism(poly, -1.4, 1.4).rotate((0, 0, 0), (1, 0, 0), 90)
        return s.rotate(
            (0, 0, 0), (0, 0, 1), math.degrees(math.atan2(dy, dx))
        ).translate((cx, cy, cz))

    lower = elbow(0, 1, *stop, z + 2, False)
    upper = elbow(0, 1, x, sy + 2, -0.55, True)
    vert = prism(box(x - 1.4, sy - 0.55, x + 1.4, sy + 0.55), z + 2, -0.55)
    top = prism(box(x - 1.4, sy + 2, x + 1.4, y - 2.475), 0.9, 2.0)
    assert not any(
        o.ref != "PCB" and o.plan.intersects(box(x - 1.4, sy - 2, x + 1.4, sy + 0.55))
        for o in obs
    )
    assert line.distance(blocked) > 1.4
    path = cq.Compound.makeCompound([floor, lower, vert, upper, top])
    assert path.isValid()
    cq.exporters.export(path, str(m / (h + "-wire-space.step")))
    print("floor occupied", line.buffer(1.4).intersection(blocked).area)
    for f in [
        m / "Enclosure" / (name + "-tub.step"),
        m / (name + "-PCB-finished-max.step"),
        m / "Plate" / ("Hojicha44-" + h + "-plate.step"),
    ]:
        solid = cq.importers.importStep(str(f)).val()
        overlaps = [
            round(piece.intersect(solid).Volume(), 6)
            for piece in [floor, lower, vert, upper, top]
        ]
        print(h, f.stem, overlaps)
        assert not any(overlaps)
    length = 2.5 + line.length + 2 * math.pi + (-0.55 - z - 2) + (y - 2.475 - sy - 2)
    print(
        "nominal broken-line + R2 centreline from 48 mm body end to mating datum",
        length,
    )
