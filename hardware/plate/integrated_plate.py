#!/usr/bin/env python3
"""Produce the guard-component reliefs in the integrated polycarbonate plate."""
import argparse
from pathlib import Path
import sys

from shapely.geometry import LineString, Polygon, box
from shapely.ops import nearest_points, unary_union

import gen_plate

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pcb/generators"))
from audit_silk import footprints
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "case"))
import params


# Maximum body/lead envelopes in local PCB coordinates, including package
# drawing tolerance. Positive 90° rotation uses the physical CAD Y-up frame.
GUARD_BOUNDS = {
    "U3": (3.05, 3.10),
    "Q1": (2.70, 3.15), "Q2": (2.70, 3.15),
    "DS1": (3.80, 1.90), "DS2": (2.70, 1.40),
}


def guard_reliefs(path, half):
    from shapely.affinity import rotate, translate

    for ref, x, y, angle, _ in footprints(path):
        part = ref.replace(f"_{half[0]}", "")
        if part in GUARD_BOUNDS:
            width, length = GUARD_BOUNDS[part]
            envelope = box(-width/2, -length/2, width/2, length/2).buffer(0.30, quad_segs=4)
            yield translate(rotate(envelope, angle, origin=(0, 0)), x, -y)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boards", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for half in ("Left", "Right"):
        path = args.boards / f"Hojicha44-Integrated-{half}.kicad_pcb"
        res, errors = gen_plate.build_half(half)
        if not (not errors):
            raise ValueError(errors)
        old = unary_union([Polygon(p) for p in res["wins"]])
        new = unary_union([old, *guard_reliefs(path, half)])
        if half == "Right" and new.geom_type == "MultiPolygon":
            if not (len(new.geoms) == 2):
                raise ValueError('Right-hand guard relief has unexpected disconnected regions')
            # Join the input-clamp relief to the opening. The intervening
            # 0.35 mm sliver is below the polycarbonate web minimum.
            a, b = nearest_points(*new.geoms)
            if not (a.distance(b) < gen_plate.WEB_MIN):
                raise ValueError('Right-hand guard relief bridge exceeds the permitted span')
            new = new.union(LineString([a, b]).buffer(0.45, quad_segs=4))
        removed = new.difference(old)
        boundary = Polygon(res["outline"])
        structural = [Polygon(p) for p in res["cuts"] + res["poron"] + [res["enc"]]]
        min_web = min(removed.distance(p) for p in [boundary.boundary, *structural])
        if not (new.geom_type == "Polygon" and not new.interiors and new.is_valid):
            raise ValueError(f"{half} relief topology")
        if not (boundary.covers(removed) and min_web >= gen_plate.WEB_MIN + 0.03):
            raise ValueError((half, min_web))
        res["wins"] = [list(new.exterior.coords)[:-1]]
        gen_plate.emit(half, args.output, res, gasket={
            "material_candidate": "Rogers PORON 4701-30, nominal 320 kg/m³",
            "top_total_free_mm": params.TOP_FOAM_T,
            "bottom_total_free_mm": params.FOAM_T,
            "top_seated_target_mm": round(params.TOP_GAP, 3),
            "bottom_seated_target_mm": round(params.FOAM_T * (1 - params.PRELOAD), 3),
            "includes_adhesive_and_backing": True,
            "all_dimensions_are_targets": True,
            "order_hold": "Measure stack force versus displacement and qualify PSA, part numbers and travel before ordering",
        })
        print(f"{half}: {removed.area:.2f} mm² extra plate relief, {min_web:.2f} mm minimum adjacent web")


if __name__ == "__main__":
    main()
