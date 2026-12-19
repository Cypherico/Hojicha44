#!/usr/bin/env python3
"""Build the shallow tub and cover interface for the integrated carrier."""
import argparse
import json
from pathlib import Path
import sys

import cadquery as cq

from battery_clearance import footprints, scan_half
from check_component_fit import plate_overlap
from export_case_stls import export_and_check
import gen_case
import params as P
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plate"))
from integrated_plate import guard_reliefs


STOCK_MODELS = {
    "J1": "Connector_USB.3dshapes/USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal.step",
    "J2": "Connector_JST.3dshapes/JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal.step",
    "U1": "RF_Module.3dshapes/Raytac_MDBT50Q.step",
    "U4": "Package_TO_SOT_SMD.3dshapes/SOT-666.step",
}


def load(path):
    return cq.importers.importStep(str(path)).val()


def check_half(args, half):
    board = args.boards / f"Hojicha44-Integrated-{half}.kicad_pcb"
    if args.battery:
        clearance = json.loads((args.battery / "clearance.json").read_text())[half]["mockups"]["LiPol"]
    else:
        clearance = scan_half(args.output, half, board)["mockups"]["LiPol"]
    tub_path = (args.battery or args.output) / f"{half}-LiPol.step"
    original_tub = load(tub_path)
    cover_path = args.cover / f"Hojicha44-{half}-cover.step"
    original_cover = load(cover_path)

    refs = {ref.replace(f"_{half[0]}", ""): (x, -y, turn)
            for ref, x, y, turn, _ in footprints(board)}
    models = {}
    for ref, relative in STOCK_MODELS.items():
        x, y, turn = refs[ref]
        models[ref] = load(args.models / relative).rotate((0, 0, 0), (0, 0, 1), turn).translate((x, y, 0))
    if "DS3" in refs:
        # TI DCK0003A maximum body length including both mold-flash allowances.
        x, y, turn = refs["DS3"]
        cc_tvs = cq.Solid.makeBox(2.4, 2.65, 1.1, (-1.2, -1.325, 0))
        models["DS3"] = cc_tvs.rotate((0, 0, 0), (0, 0, 1), turn).translate((x, y, 0))
    if "C11" in refs:
        x, y, turn = refs["C11"]
        bypass = cq.Solid.makeBox(2.45, 0.95, 0.90, (-1.225, -0.475, 0))
        models["C11"] = bypass.rotate((0, 0, 0), (0, 0, 1), turn).translate((x, y, 0))

    backside = {ref.replace(f"_{half[0]}", "") for ref, _, _, _, block in footprints(board)
                if '(layer "B.Cu")' in block.split('(property "Reference"')[0]}
    for ref, (length, width, height) in {
        "C2": (2.30, 1.10, 1.05), "C12": (2.30, 1.10, 1.0),
        "C13": (2.30, 1.10, 1.0), "R12": (6.10, 2.90, .8),
    }.items():
        if ref in backside:
            x, y, turn = refs[ref]
            underside = cq.Solid.makeBox(length, width, height,
                                         (-length/2, -width/2, -P.PCB_THICK_MAX - height))
            models[ref] = underside.rotate((0, 0, 0), (0, 0, 1), turn).translate((x, y, 0))

    x, y, turn = refs["J1"]
    if not (turn == 180):
        raise ValueError("USB mouth must face the case wall")
    gct_mouth_y = y + 3.675  # GCT drawing PCB edge and checked STEP shell face
    axis_z = 1.655             # 3.31 mm STEP shell height, symmetric mating opening
    fit_allowance = 0.20
    travel = P.POWER_Z_TRAVEL
    mouth_width = P.USB_HOUSING_W + 2 * (fit_allowance + travel)
    mouth_height = P.USB_HOUSING_H + 2 * (fit_allowance + travel)
    overmold = cq.Solid.makeBox(mouth_width, P.USB_HOUSING_REACH, mouth_height,
                               (x - mouth_width/2, gct_mouth_y - travel - fit_allowance,
                                axis_z - mouth_height/2))
    tub = original_tub.cut(overmold).clean()
    cover = original_cover.cut(overmold).clean()
    # The SH header is partly below the inside of the right cover. An
    # underside recess clears suspension travel while preserving its roof.
    jst = models["J2"].BoundingBox()
    jst_margin = travel + 0.15
    jst_pocket = cq.Solid.makeBox(jst.xlen + 2*jst_margin, jst.ylen + 2*jst_margin,
                                jst.zlen + 2*jst_margin,
                                (jst.xmin - jst_margin, jst.ymin - jst_margin, jst.zmin - jst_margin))
    cover_before_jst = cover
    cover = cover.cut(jst_pocket).clean()
    jst_relief = cover_before_jst.Volume() - cover.Volume()
    shell_reduction = original_tub.Volume() - tub.Volume()
    for kind, shell, before in (("tub", tub, original_tub), ("cover", cover, original_cover)):
        if not (shell.isValid() and len(shell.Solids()) == len(before.Solids())):
            raise ValueError(f"{half} disconnected {kind}")
        bound = shell.BoundingBox()
        previous = before.BoundingBox()
        for name in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax"):
            if not (abs(getattr(bound, name) - getattr(previous, name)) < 0.001):
                raise ValueError(f"{half} altered exterior {name}")
        step = args.output / f"Hojicha44-Integrated-{half}-{kind}.step"
        cq.exporters.export(shell, str(step))
        export_and_check(step, step.with_suffix(".stl"))

    # PCB-to-plate geometry shares suspension motion. Case fits use the
    # full travel cube for the three parts with the largest new envelopes.
    min_trimmed_lead_clearance = -P.FLOOR_Z - P.POWER_LEAD_MAX - P.POWER_Z_TRAVEL
    if not (min_trimmed_lead_clearance >= P.FLOOR_CLEAR - 1e-9):
        raise ValueError('Finished switch leads violate the minimum floor clearance')
    interferences = {"USB overmold to plate at maximum travel":
                     max(plate_overlap(overmold.translate((0, 0, dz)), half, args.plates)
                         for dz in (-travel, 0.0, travel))}
    for idx, polygon in enumerate(guard_reliefs(board, half), 1):
        # Remove half of the 0.30 mm allowance from the gauge. This retains
        # 0.15 mm side margin and accommodates DXF rounding of the relief.
        gauge = gen_case.prism(list(polygon.buffer(-0.15).exterior.coords)[:-1], 0.0, 1.45)
        interferences[f"guard component {idx} to plate"] = plate_overlap(gauge, half, args.plates)
    for ref, shape in models.items():
        interferences[f"{ref} to plate"] = plate_overlap(shape, half, args.plates)
        for kind, shell in (("tub", tub), ("cover", cover)):
            interferences[f"{ref} to {kind}"] = max(
                shape.translate((dx, dy, dz)).intersect(shell).Volume()
                for dx in (-travel, travel) for dy in (-travel, travel) for dz in (-travel, travel))
    print(f"{half} local USB shell reduction {shell_reduction:.2f} mm³, interferences {interferences}", flush=True)
    return {"battery": clearance, "USB mouth removal from tub mm3": shell_reduction,
            "USB sill z mm": round(axis_z - mouth_height/2, 3),
            "JST underside relief mm3": jst_relief,
            "slide switch finished projection maximum mm": P.POWER_LEAD_MAX,
            "slide switch clearance at maximum travel mm": round(min_trimmed_lead_clearance, 3),
            "interferences mm3": interferences}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boards", type=Path)
    parser.add_argument("cover", type=Path, help="directory of legacy shallow cover STEP files")
    parser.add_argument("models", type=Path, help="KiCad stock STEP root")
    parser.add_argument("output", type=Path)
    parser.add_argument("--battery", type=Path, help="prior battery sweep for the same board placement")
    parser.add_argument("--plates", type=Path, required=True, help="integrated plate output directory")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report = {half: check_half(args, half) for half in ("Left", "Right")}
    (args.output / "integration.json").write_text(json.dumps(report, indent=2) + "\n")
    if max(value for case in report.values() for value in case["interferences mm3"].values()) > 1e-6:
        raise SystemExit("Integrated case has collisions")


if __name__ == "__main__":
    main()
