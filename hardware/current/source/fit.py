"""Machining changes from issued v0.7.6 solids, all coordinates in mechanical mm."""

import json
import sys
from pathlib import Path

import cadquery as cq
from audit_silk import footprints
from check_board import dxf_polylines
from export_case_stls import export_and_check
from gen_plate import dxf_write
from shapely.affinity import rotate, translate
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from specctra import outline, split_top


def wire(r, z):
    return cq.Wire.makePolygon([(x, y, z) for x, y in list(r.coords)[:-1]], close=True)


def prism(p, z, t):
    return cq.Solid.extrudeLinear(
        wire(p.exterior, z), [wire(r, z) for r in p.interiors], (0, 0, t - z)
    )


def save(s, f):
    assert s.isValid() and len(s.Solids()) == 1, f
    cq.exporters.export(s, str(f))
    export_and_check(f, f.with_suffix(".stl"))


def arr(r):
    return list(r.coords)[:-1]


def refs(pcb, h):
    return {
        r.replace("_" + h[0], ""): (x, -y, t)
        for r, x, y, t, b in footprints(pcb)
        if '(layer "F.Cu")' in b.split('(property "Reference"')[0]
    }


def bodies(fs):
    for ref, (x, y, t) in fs.items():
        if ref.startswith(("MT", "FID", "SW", "ENC", "J", "TP")) or ref in ("U1", "U4"):
            continue
        w, length = {
            "U2": (5.1, 5.1),
            "F1": (3.4, 1.8),
            "R11": (5.4, 2.8),
            "U3": (3.4, 3.4),
            "L1": (2.6, 2.6),
            "DS1": (3.8, 1.9),
            "DS2": (2.7, 1.4),
            "DS3": (2.4, 2.65),
            "Q1": (3.2, 3.2),
            "Q2": (3.2, 3.2),
        }.get(ref, (2.45, 1.1))
        yield (
            ref,
            translate(rotate(box(-w / 2, -length / 2, w / 2, length / 2), t), x, y),
        )


def plate_data(src):
    layers = dxf_polylines(src)
    (outer,) = [Polygon(p) for layer, p in layers if layer == "OUTLINE"]
    holes = [Polygon(p) for layer, p in layers if layer == "CUTOUT"]
    return outer.difference(unary_union(holes)), [
        Polygon(p) for layer, p in layers if layer == "PORON"
    ]


def fit(v, h):
    m = v / "Mechanical"
    pl = m / "Plate"
    enc = m / "Enclosure"
    name = "Hojicha44-Integrated-" + h
    pcb = v / "KiCad" / (name + ".kicad_pcb")
    fs = refs(pcb, h)
    board = Polygon([(x, -y) for x, y in outline(split_top(pcb.read_text()))])
    base = Path("hardware/plate/integrated")
    dxf = "Hojicha44-" + h + "-plate.dxf"
    js = "Hojicha44-" + h + "-lands.json"
    lands = json.loads((base / js).read_text())
    old, _ = plate_data(base / dxf)
    x, y, _ = fs["J2"]
    slot = (
        box(124.2, -2.65, 132.4, 5.0)
        if h == "Left"
        else box(197.55, -0.08, 205.45, 6.5)
    )
    # Fillet the remaining external ends around the plug and encoder.
    p = old.difference(slot.buffer(-0.4).buffer(0.4, quad_segs=4))
    assert p.is_valid and p.geom_type == "Polygon"
    pads = [
        translate(
            rotate(box(1.5, -3.25, 4.1, 3.25), a["angle"], origin=(0, 0)),
            a["x"],
            a["y"],
        )
        for a in lands["tabs"]
    ]
    for pad in pads:
        assert p.contains(pad)
    lands["units"] = "mm, mechanical +Y toward USB"
    lands["poron"].update(pad=[6.5, 2.6], center="tab root + 2.8 outward")
    lands["poron"]["spec"].update(
        top_total_free_mm=1.25, bottom_total_free_mm=3.1875, top_seated_target_mm=1.00
    )
    (pl / js).write_text(json.dumps(lands, indent=2) + "\n")
    holes = [arr(i) for i in p.interiors]
    dxf_write(
        pl / dxf,
        dict(
            outline=arr(p.exterior),
            cuts=holes[:-1],
            wins=[],
            enc=holes[-1],
            poron=[arr(i.exterior) for i in pads],
        ),
    )
    p, pads = plate_data(pl / dxf)
    assert p.is_valid and len(p.interiors) >= 21
    solid = prism(p, 1, 2.2)
    cutters = []
    for ref, b in bodies(fs):
        if b.distance(p) < 0.32:
            print(h, ref, b.bounds, round(b.intersection(p).area, 3))
            cutters.append(b.buffer(0.50, quad_segs=5))
    pockets = unary_union(cutters)
    print("pocket to land", pockets.distance(unary_union(pads)))
    assert pockets.distance(unary_union(pads)) > 0.2
    for q in getattr(pockets, "geoms", [pockets]):
        solid = solid.cut(prism(q, 0.85, 1.45))
    save(solid.clean(), (pl / dxf).with_suffix(".step"))
    # Offset matched pocket pairs 0.22 outwards, add material behind each
    # pocket. Bore depth and adhesive gap stay unchanged.
    original = Path("hardware/case/print/integrated")
    tub = cq.importers.importStep(str(original / (name + "-tub.step"))).val()
    centres = [
        f._geomAdaptor().Cylinder().Location()
        for f in tub.Faces()
        if f.geomType() == "CYLINDER" and abs(f.BoundingBox().zlen - 2.2) < 0.001
    ]
    assert len(centres) == 8
    from shapely.ops import nearest_points

    stations = []
    for a in centres:
        c = Point(a.X(), a.Y())
        q = nearest_points(c, board)[1]
        stations.append(
            (
                c.x + 0.22 * (c.x - q.x) / c.distance(q),
                c.y + 0.22 * (c.y - q.y) / c.distance(q),
            )
        )
    (enc / (name + "-magnet-centres.json")).write_text(
        json.dumps(sorted(stations), indent=2) + "\n"
    )
    for part in ["cover", "tub"]:
        f = name + "-" + part + ".step"
        s = cq.importers.importStep("hardware/case/print/integrated/" + f).val()
        start = s.Volume()

        def cyl(r, lo, hi, u, b):
            return cq.Solid.makeCylinder(r, hi - lo, (u, b, lo))

        low, high = (3.20, 5.20) if part == "cover" else (-2.10, 3.20)
        z0, z1 = (3.1, 3.9) if part == "cover" else (1.0, 3.3)
        s = s.fuse(*[cyl(3.90, low, high, *c) for c in stations]).clean()
        s = s.cut(*[cyl(2.15, z0, z1, *c) for c in stations]).clean()
        if part == "cover":
            s = s.cut(prism(box(x - 4.25, y - 10.6, x + 4.25, y + 3.65), 0, 3.65))
        else:
            for profile, z in [(board, -1.90), (Polygon(p.exterior), 0.38)]:
                clearance = profile.buffer(0.77, quad_segs=6).simplify(0.035)
                print(
                    "clearance",
                    z,
                    len(clearance.exterior.coords),
                    clearance.exterior.distance(profile),
                )
                assert clearance.contains(profile.buffer(0.70))
                assert min(Point(*c).distance(clearance) for c in stations) >= 3.75
                print(
                    "protected radial clearance", clearance.exterior.distance(profile)
                )
                assert clearance.contains(profile.buffer(0.57, quad_segs=32))
                s = s.cut(prism(clearance, z, 3.30))
        print(h, part, "removed", start - s.Volume())
        save(s.clean(), enc / f)


if __name__ == "__main__":
    fit(Path(sys.argv[1]), sys.argv[2])
