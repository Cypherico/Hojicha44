"""Generate a shallow left-half underside taper and a separate wrist rest from recorded CAD."""
from math import isclose
from pathlib import Path
import sys

import cadquery as cq

from verify_geometry import check_mesh

TENT_DEG = 2
MIN_TAPER = 0.6
WRIST_GAP = 2.0
OVERLAP_LIMIT = 1e-5


def translated_to_desk(tub, cover, floor_z):
    return tuple(part.translate((0, 0, -floor_z)) for part in (tub, cover))


def floor_outline(tub, floor_z):
    faces = [face for face in tub.Faces() if face.BoundingBox().zlen < 1e-5
             and abs(face.Center().z - floor_z) < 1e-5]
    return max(faces, key=lambda face: face.Area()).outerWire()


def tented_case(tub, cover, outline, floor_z):
    axis_start, axis_end = (0, 0, floor_z), (0, 1, floor_z)
    rotated_floor = outline.rotate(axis_start, axis_end, -TENT_DEG)
    shift = (0, 0, MIN_TAPER - rotated_floor.BoundingBox().zmin)

    def pose(part):
        return part.rotate(axis_start, axis_end, -TENT_DEG).translate(shift)

    posed_tub, posed_cover = pose(tub), pose(cover)
    stock = cq.Solid.extrudeLinear(outline, [], (0, 0, -20))
    above_desk = cq.Solid.makeBox(600, 600, 100, (-300, -300, 0))
    taper = pose(stock).intersect(above_desk)
    overlap = taper.intersect(posed_tub).Volume()
    assert overlap < OVERLAP_LIMIT, overlap
    joined = posed_tub.fuse(taper).clean()
    check_solid("tapered tub", joined)
    assert isclose(joined.Volume(), tub.Volume() + taper.Volume(), abs_tol=1e-4)
    assert isclose(posed_cover.Volume(), cover.Volume(), abs_tol=1e-4)
    assert abs(joined.BoundingBox().zmin) < 1e-5
    check_separate("underside taper", taper, (posed_tub, posed_cover))
    print(f"Taper: {TENT_DEG} deg, {MIN_TAPER:.2f}–{taper.BoundingBox().zmax:.2f} mm "
          f"thick, {taper.Volume():.2f} mm³ added below the original floor", flush=True)
    return joined, posed_cover


def make_wrist_rest(outline, floor_z):
    offset, = outline.offset2D(WRIST_GAP, "arc")
    cutter = cq.Solid.extrudeLinear(offset.translate((0, 0, -floor_z - 1)), [], (0, 0, 15))
    blank = (cq.Workplane("XY", origin=(0, 0, 1))
             .moveTo(-8, -27).lineTo(-8, -59)
             .spline([(2, -73), (36, -87), (79, -107), (112, -112), (130, -101)],
                     includeCurrent=True)
             .lineTo(134, -27).close().extrude(10).val())
    rest = blank.cut(cutter).clean()
    palm_edge = [edge for edge in rest.Edges()
                 if edge.geomType() == "BSPLINE" and abs(edge.Center().z - 11) < 1e-5]
    assert len(palm_edge) == 1
    return rest.fillet(2.0, palm_edge).clean()


def check_solid(name, shape):
    assert shape.isValid() and len(shape.Solids()) == 1, name
    assert shape.Volume() > 0, name


def check_separate(name, accessory, parts):
    for kind, part in zip(("tub", "cover"), parts):
        overlap = accessory.intersect(part).Volume()
        assert overlap < OVERLAP_LIMIT, (name, kind, overlap)
        print(f"{name} / {kind}: {overlap:.8f} mm³ overlap",
              flush=True)


def write_parts(destination, parts):
    destination.mkdir(parents=True, exist_ok=True)
    for name, part in parts.items():
        check_solid(name, part)
        mesh = destination / f"{name}.stl"
        cq.exporters.export(part, str(mesh))
        check_mesh(mesh, part.Volume())
        if name == "rest" or (name == "tub" and destination.name == "tent"):
            filename = destination / f"{name}.step"
            cq.exporters.export(part, str(filename))
            check_solid(name, cq.importers.importStep(str(filename)).val())


def main(source, destination):
    tub, cover = (cq.importers.importStep(str(source / f"Hojicha44-Left-{part}.step")).val()
                  for part in ("tub", "cover"))
    floor_z = tub.BoundingBox().zmin
    outline = floor_outline(tub, floor_z)
    flat = translated_to_desk(tub, cover, floor_z)
    tented = tented_case(tub, cover, outline, floor_z)
    rest = make_wrist_rest(outline, floor_z)
    check_separate("wrist rest", rest, flat)
    overlap = tented[0].intersect(tented[1]).Volume()
    assert overlap < OVERLAP_LIMIT, overlap

    gap = rest.distance(flat[0])
    assert isclose(gap, WRIST_GAP, abs_tol=1e-4), gap
    print(f"Wrist rest minimum gap: {gap:.2f} mm", flush=True)

    write_parts(destination / "flat", dict(zip(("tub", "cover"), flat)))
    write_parts(destination / "tent", dict(zip(("tub", "cover"), tented)))
    write_parts(destination / "wrist", dict(zip(("tub", "cover", "rest"), (*flat, rest))))
    print("CAD checks and STEP round trips passed.", flush=True)


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
