import itertools
import json
import os
import sys
from pathlib import Path
from shutil import copyfile

import cadquery as cq
from battery_clearance import moving_geometry
from fit import bodies, plate_data, prism, refs
from integrated_case import STOCK_MODELS
from shapely.affinity import rotate, translate
from shapely.geometry import Polygon, box
from specctra import outline, split_top

v = Path(sys.argv[1])
h = sys.argv[2]
name = "Hojicha44-Integrated-" + h
m = v / "Mechanical"
pcb = v / "KiCad" / (name + ".kicad_pcb")
fs = refs(pcb, h)


def load(f):
    return cq.importers.importStep(str(f)).val()


tub, cover = [
    load(m / "Enclosure" / (name + "-" + k + ".step")) for k in ["tub", "cover"]
]
board = load(m / (name + "-PCB-finished-max.step"))
file = m / "Plate" / f"Hojicha44-{h}-plate.dxf"
pl = load(file.with_suffix(".step"))
p, pads = plate_data(file)
old, _ = plate_data(Path("hardware/plate/integrated") / file.name)
plan = Polygon([(x, -y) for x, y in outline(split_top(pcb.read_text()))])


def keys(p):
    return sorted(
        [Polygon(r).wkt for r in p.interiors if abs(Polygon(r).area - 196) < 0.4]
    )


a = [Polygon(r) for r in old.interiors if abs(Polygon(r).area - 196) < 0.4]
assert len(a) == len(keys(p)) == 21 and all(q.intersection(p).area < 0.0001 for q in a)


def cleared(label, shape, targets):
    sums = [round(shape.intersect(s).Volume(), 6) for s in targets]
    print(label, sums, flush=True)
    assert max(sums) < 1e-4, label


def grown(q, d=0.57):
    g = q.buffer(d + 0.014, quad_segs=12).simplify(0.010)
    assert g.contains(q.buffer(d, quad_segs=32))
    return g


assert abs(board.BoundingBox().zmin + 1.32) < 0.002
cleared(
    "board XY swept radius .57 and Z +/- .4",
    prism(grown(plan), -1.72, 0.40),
    [tub, cover],
)
cleared(
    "plate XY swept radius .57 and Z +/- .4",
    prism(grown(Polygon(p.exterior)), 0.55, 2.60),
    [tub, cover],
)
for pad in pads:
    assert p.contains(pad)
    for z, s in [(-1.57, tub), (3.201, cover)]:
        gauge = prism(pad.buffer(0.57), z, z + 0.015)
        fraction = gauge.intersect(s).Volume() / gauge.Volume()
        assert fraction > 0.99999
        print("pad", round(pad.centroid.x, 2), z, round(fraction, 6))
x, y, _ = fs["J2"]
service = box(x - 3.25, y - 9.475, x + 3.25, y - 2.475)
e, f, _ = fs["ENC1"]
body = box(e - 6.85, f - 7.6, e + 6.85, f + 5.95)
print(
    "J2 plate before/after, encoder margin",
    round(service.intersection(old).area, 4),
    service.distance(p),
    service.distance(body),
)
assert min(service.distance(p), service.distance(body)) > 0.2
cleared("J2 swept case", prism(service.buffer(0.60), -0.4, 3.4), [tub, cover])
xc, yc = (128.55, 0) if h == "Left" else (201.5, 1.9)
cleared(
    "6.0 x 3.5 insertion",
    prism(box(xc - 3, yc - 1.75, xc + 3, yc + 1.75), -2.5, 5),
    [board, pl],
)
ux, uy, _ = fs["J1"]
usb = box(ux - 6.175, 46.675, ux + 6.175, 71.675)
print("USB nominal PCB gap", usb.distance(plan))
assert usb.distance(plan) > 0.25
cleared(
    "USB plus .20", prism(usb.buffer(0.2, join_style=2), -1.795, 5.105), [board, pl]
)
cleared(
    "USB x,y,z .4 plus .15",
    prism(usb.buffer(0.55, join_style=2), -2.145, 5.455),
    [tub, cover],
)
for ref, relative in STOCK_MODELS.items():
    x, y, t = fs[ref]
    obj = (
        load(Path(os.environ["KICAD10_3DMODEL_DIR"]) / relative)
        .rotate((0, 0, 0), (0, 0, 1), t)
        .translate((x, y, 0))
    )
    cleared(ref + " vs plate", obj, [pl])
    for dx, dy, dz in itertools.product([-0.4, 0.4], repeat=3):
        cleared(ref + str((dx, dy, dz)), obj.translate((dx, dy, dz)), [tub, cover])
for ref, b in bodies(fs):
    if b.distance(p) < 0.32:
        cleared(
            ref + " nominal 1.20 installed + .15 stack",
            prism(b.buffer(0.25), 0, 1.35),
            [pl],
        )
info = json.load(open("hardware/pcb/integrated/evidence/v0.7.6/mechanical-fit.json"))[
    h
]["battery"]
file = h + "-inert-battery-gauge.step"
copyfile("hardware/case/print/integrated/gauges/" + file, m / file)
x, y = info["center_mm"]
t = info["angle_deg"]
gauge = load(m / file).rotate((0, 0, 0), (0, 0, 1), t).translate((x, y, -6.3))
cleared("installed inert gauge", gauge, [tub, board.translate((0, 0, -0.4))])
area = translate(rotate(box(-24, -11.25, 24, 11.25), t), x, y)
under = min(
    (o.z - 0.4, o.ref) for o in moving_geometry(h, pcb) if o.plan.intersects(area)
)
air = under[0] - gauge.BoundingBox().zmax
print("limiting component", under, "air", air)
assert air > 0.5499
# Inspect the full radial band on the exported solids, including near the USB port.
stations = json.load(open(m / "Enclosure" / (name + "-magnet-centres.json")))
assert len(stations) == 8
for u, b in stations:
    for solid, lo, hi in [(tub, 1.001, 3.199), (cover, 3.201, 3.899)]:
        ring = cq.Solid.makeCylinder(3.75, hi - lo, (u, b, lo)).cut(
            cq.Solid.makeCylinder(2.151, hi - lo, (u, b, lo))
        )
        void = cq.Solid.makeCylinder(2.149, hi - lo, (u, b, lo))
        assert (
            ring.cut(solid).Volume() < 1e-5 and void.intersect(solid).Volume() < 1e-5
        ), (u, b)
print("eight matched magnet pairs, 1.60 mm webs")
assert p.buffer(-0.50).geom_type == "Polygon"
print(
    "1 mm plate erosion test connected, thinnest cut-to-perimeter",
    min(p.exterior.distance(i) for i in p.interiors),
)
# Negative controls drawn from the unchanged reference.
legacy = "hardware/pcb/integrated/kicad/" + name + ".kicad_pcb"
source = Polygon([(x, -y) for x, y in outline(split_top(Path(legacy).read_text()))])
assert source.intersection(usb).area > 10 and old.intersection(service).area > 1
legacy_tub = load("hardware/case/print/integrated/" + name + "-tub.step")
overlap = board.translate((0, 0.4, -0.4)).intersect(legacy_tub).Volume()
print("control old ledge overlap at +Y and -Z", overlap)
assert overlap > 0.4
print("DONE", h)
