#!/usr/bin/env python3
"""Check the exported prototype CAM data and the USB trace geometry."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generators"))
from audit_silk import footprints, split_top
from design import REVISION


GERBERS = {
    "gtl": "Copper,L1,Top", "g1": "Copper,L2,Inr",
    "g2": "Copper,L3,Inr", "gbl": "Copper,L4,Bot",
    "gts": "Soldermask,Top", "gbs": "Soldermask,Bot",
    "gto": "Legend,Top", "gbo": "Legend,Bot",
    "gtp": "Paste,Top", "gbp": "Paste,Bot", "gm1": "Profile,NP",
}
# Absolute CAM coordinates in mm. Use the signed Y from the production drill
# files, which is the inverse of the KiCad board editor's Y coordinate.
CRITICAL_CAM = {
    "Left": {
        "qfn": {(125.6, 43.5), (125.6, 44.5), (126.5, 44.5)},
        "bypass_drill": (119.725, 15.325),
        "bypass_paste": {(119.725, 14.5), (121.275, 14.5)},
        "vddio_paste": {(125.725, 36.40), (127.275, 36.40)},
        "vddio_vias": {(125.725, 37.50), (127.14, 36.80)},
        "guard_paste": {(127.225, 13.475), (128.775, 13.475)},
        "guard_vias": {(127.062, 13.0), (128.938, 13.95)},
        "reservoir_paste": {(128.225, 48.00), (129.775, 48.00)},
        "reservoir_vias": {(128.225, 47.307), (129.775, 48.0)},
        "damper_paste": {(129.65, 26.3875), (129.65, 31.0125)},
        "damper_vias": {(129.8, 26.6)},
    },
    "Right": {
        "qfn": {(210.6, 43.5), (211.5, 43.5), (212.4, 43.5)},
        "bypass_drill": (213.45, 12.725),
        "bypass_paste": {(214.5, 12.725), (214.5, 14.275)},
        "vddio_paste": {(209.115, 38.20), (210.665, 38.20)},
        "vddio_vias": {(209.114, 39.166), (212.20, 38.80)},
        "guard_paste": {(210.725, 13.475), (212.275, 13.475)},
        "guard_vias": {(210.562, 13.0), (212.438, 13.95)},
        "reservoir_paste": {(211.725, 48.0), (213.275, 48.0)},
        "reservoir_vias": {(211.652, 48.073), (213.46, 48.0)},
        "damper_paste": {(213.3375, 29.2), (217.9625, 29.2)},
        "damper_vias": {(213.3, 27.8), (215.839, 27.589)},
    },
}
PLANE_SAMPLE_MM = 0.05


def check_cam(directory, prefix, half, revision=REVISION):
    from gerber_assembly import by_component, plots

    result = {}
    critical = CRITICAL_CAM[half]
    guard_snubber = revision not in {"0.7.3", "0.7.4"}
    direct_keys = revision not in {"0.7.3", "0.7.4", "0.7.5"}
    for extension, function in GERBERS.items():
        (path,) = directory.glob(f"{prefix}-*.{extension}")
        text = path.read_text()
        if not (f"%TF.FileFunction,{function}*%" in text and text.rstrip().endswith("M02*")):
            raise ValueError(path)
        if not ("%TF.SameCoordinates,Original*%" in text and f",{revision}*%" in text):
            raise ValueError(path)
        result[path.name] = function
        if extension == "gtp" or (extension == "gbp" and revision != "0.7.3"):
            if not ("%FSLAX46Y46*%" in text and "%MOMM*%" in text):
                raise ValueError(path)
            flashes = {(int(x) / 1e6, int(y) / 1e6)
                       for x, y in re.findall(r"(?m)^X(-?\d+)Y(-?\d+)D03\*$", text)}
            key, part = ("bypass_paste", "C11") if extension == "gtp" else ("vddio_paste", "C12")
            if not critical[key] <= flashes:
                raise ValueError((path, f"missing {part} stencil apertures"))
            if extension == "gbp" and guard_snubber:
                for key, part in (("guard_paste", "C13"), ("reservoir_paste", "C2")):
                    if not critical[key] <= flashes:
                        raise ValueError((path, f"missing {part} bottom stencil apertures"))
            if extension == "gbp" and direct_keys:
                damper = by_component(plots(directory, "gbp"))[f"R_{half[0]}12"]
                centers = {(round(shape.centroid.x, 5), round(shape.centroid.y, 5)) for shape in damper}
                if centers != critical["damper_paste"]:
                    raise ValueError((path, "incorrect R12 bottom stencil apertures"))
    for kind, plating in (("PTH", "Plated"), ("NPTH", "NonPlated")):
        path = directory / f"{prefix}-{kind}.drl"
        text = path.read_text()
        if not (text.startswith("M48") and text.rstrip().endswith("M30")):
            raise ValueError(path)
        if not ("METRIC" in text and "absolute / metric / decimal" in text):
            raise ValueError(path)
        if not (f"TF.FileFunction,{plating},1,4,{kind}" in text):
            raise ValueError(path)
        tools = {tool: float(size) for tool, size in re.findall(r"(?m)^(T\d+)C([.\d]+)$", text)}
        if not (tools):
            raise ValueError(path)
        result[path.name] = tools
        if kind == "PTH":
            points = set()
            for tool, lines in re.findall(r"(?m)^(T\d+)\n((?:[XY].*\n)+)", text):
                if tools[tool] == 0.25:
                    points.update((float(x), float(y)) for x, y in
                                  re.findall(r"(?m)^X(-?[.\d]+)Y(-?[.\d]+)$", lines))
            if not (critical["qfn"] | {critical["bypass_drill"]} <= points):
                raise ValueError((path, "missing 0.25 mm vias"))
            if revision != "0.7.3" and not critical["vddio_vias"] <= points:
                raise ValueError((path, "missing C12 supply vias"))
            if guard_snubber:
                if not critical["guard_vias"] <= points:
                    raise ValueError((path, "missing Q2 C13 via-in-pad pair"))
                if not critical["reservoir_vias"] <= points:
                    raise ValueError((path, "missing C2 supply vias"))
            if direct_keys and not critical["damper_vias"] <= points:
                raise ValueError((path, "missing damper vias"))
    path = directory / f"{prefix}.d356"
    ipc = path.read_text()
    if not (ipc.rstrip().endswith("999")):
        raise ValueError(path)
    for net, pin in (("BAT_ON", 1), ("GND", 2)):
        if not (re.search(rf"(?m)^327/{net}\s+C_{half[0]}11\s*-{pin}\s", ipc)):
            raise ValueError((path, net, pin))
    if revision != "0.7.3":
        for net, pin in (("VDD", 1), ("GND", 2)):
            if not re.search(rf"(?m)^327/{net}\s+C_{half[0]}12\s*-{pin}\s+A04", ipc):
                raise ValueError((path, "C12 IPC pad absent or incorrect", net, pin))
    if guard_snubber:
        for ref, nets in (("13", ("GUARDED", "SOURCES")), ("2", ("VBAT", "GND"))):
            for pin, net in enumerate(nets, 1):
                if not re.search(rf"(?m)^327/{net}\s+C_{half[0]}{ref}\s*-{pin}\s+A04", ipc):
                    raise ValueError((path, f"C{ref} IPC pad absent or incorrect", net, pin))
    if direct_keys:
        for pin, net in ((1, "FUSE_OUT"), (2, "PACK_FUSED")):
            if not re.search(rf"(?m)^327/{net}\s+R_{half[0]}12\s*-{pin}\s+A04", ipc):
                raise ValueError((path, "R12 IPC pad absent or incorrect", net, pin))
        for number in range(21):
            site = f"SW_{half[0]}{number:02d}"
            for pin, net in ((1, "GND"), (2, f"DIRECT{number:02d}")):
                if not re.search(rf"(?m)^327/{net}\s+{site}\s*-{pin}\s+A04", ipc):
                    raise ValueError((path, "Socket IPC pad absent or incorrect", site, net, pin))
    if re.search(r"(?i)nice.?nano|trrs", ipc):
        raise ValueError(path)
    result["critical_export_checks"] = {
        "qfn_PTH_mm": sorted(critical["qfn"]),
        "bypass_ground_PTH_mm": critical["bypass_drill"],
        "bypass_TOP_paste_mm": sorted(critical["bypass_paste"]),
        "IPC_D_356_C11": {"1": "BAT_ON", "2": "GND"},
    }
    if revision != "0.7.3":
        result["critical_export_checks"].update({
            "vddio_BOT_paste_mm": sorted(critical["vddio_paste"]),
            "vddio_PTH_mm": sorted(critical["vddio_vias"]),
            "IPC_D_356_C12": {"1": "VDD", "2": "GND"},
        })
    if guard_snubber:
        result["critical_export_checks"].update({
            "guard_BOT_paste_mm": sorted(critical["guard_paste"]),
            "guard_PTH_mm": sorted(critical["guard_vias"]),
            "IPC_D_356_C13": {"1": "GUARDED", "2": "SOURCES"},
            "reservoir_BOT_paste_mm": sorted(critical["reservoir_paste"]),
            "reservoir_PTH_mm": sorted(critical["reservoir_vias"]),
            "IPC_D_356_C2": {"1": "VBAT", "2": "GND"},
        })
    if direct_keys:
        result["critical_export_checks"].update({
            "damper_BOT_paste_mm": sorted(critical["damper_paste"]),
            "damper_PTH_mm": sorted(critical["damper_vias"]),
            "IPC_D_356_R12": {"1": "FUSE_OUT", "2": "PACK_FUSED"},
            "IPC_D_356_direct_sockets": 21,
        })
    return result


def point_in_polygon(x, y, polygon):
    crossings = sum((y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0)
                    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]))
    return crossings % 2


def usb_geometry(pcb):
    items = split_top(pcb.read_text())
    ground = []
    for kind, zone in items:
        if kind != "zone" or '(net "/GND")' not in zone:
            continue
        for node, shape in split_top(zone):
            if node == "filled_polygon" and '(layer "In1.Cu")' in shape:
                coords = re.findall(r"\(xy ([-.\d]+) ([-.\d]+)\)", shape)
                ground.append([(float(x), float(y)) for x, y in coords])
    if not (ground):
        raise ValueError(f"Refill the ground plane and save {pcb} before checking CAM")
    nets = {net: {"segment length totals mm by layer": {}, "via count": 0,
                  "centerline outside In1 ground projection mm": 0.0}
            for net in ("USB_DP", "USB_DM")}
    strips = {net: [] for net in nets}
    for kind, item in items:
        if kind not in {"segment", "via"}:
            continue
        net = re.search(r'\(net (?:\d+ )?"/(USB_D[PM])"\)', item)
        if not net:
            continue
        data = nets[net[1]]
        if kind == "via":
            data["via count"] += 1
            continue
        layer = re.search(r'\(layer "([^"]+)"\)', item)[1]
        ends = [tuple(map(float, re.search(rf"\({side} ([-.\d]+) ([-.\d]+)\)", item).groups()))
                for side in ("start", "end")]
        lengths = data["segment length totals mm by layer"]
        length = math.dist(*ends)
        lengths[layer] = lengths.get(layer, 0) + length
        if layer == "F.Cu":
            width = float(re.search(r"\(width ([-.\d]+)\)", item)[1])
            strips[net[1]].append((*ends, width))
            n = max(1, math.ceil(length / PLANE_SAMPLE_MM))
            (x0, y0), (x1, y1) = ends
            for i in range(n):
                s = (i + 0.5) / n
                x, y = x0 + s * (x1 - x0), y0 + s * (y1 - y0)
                if not any(point_in_polygon(x, y, shape) for shape in ground):
                    data["centerline outside In1 ground projection mm"] += length / n
    for net, data in nets.items():
        lengths = data["segment length totals mm by layer"]
        if not (lengths):
            raise ValueError(f"Missing routed USB traces in {pcb}")
        for layer, length in lengths.items():
            lengths[layer] = round(length, 3)
        key = "centerline outside In1 ground projection mm"
        data[key] = round(data[key], 3)
        if not (data["via count"] == 0 and data[key] == 0 and set(lengths) == {"F.Cu"}):
            raise ValueError(f"{pcb.name}: {net} return-path check failed: {data}")
    nets["straight_parallel_sections"] = impedance_sections(strips)
    return nets


def impedance_sections(strips):
    stack = json.loads(Path(__file__).with_name("stackup.json").read_text())
    h = stack["layers"][2]["mm"]
    er = stack["layers"][2]["er"]
    copper = stack["layers"][1]["mm"]
    result = []
    for start, end, width in strips["USB_DP"]:
        length = math.dist(start, end)
        dx, dy = ((b - a) / length for a, b in zip(start, end))
        for a, b, other_width in strips["USB_DM"]:
            if abs((b[0] - a[0]) * dy - (b[1] - a[1]) * dx) > 0.002:
                continue
            projections = sorted(((x - start[0]) * dx + (y - start[1]) * dy) for x, y in (a, b))
            overlap = min(length, projections[1]) - max(0, projections[0])
            pitch = abs((a[0] - start[0]) * dy - (a[1] - start[1]) * dx)
            gap = pitch - (width + other_width) / 2
            if overlap < 0.5 or gap <= 0 or pitch > 1.5:
                continue
            # Closed-form edge-coupled microstrip screen. Heterogeneous mask,
            # copper etch and short connector fan-out need a shop field solve.
            single = [87 / math.sqrt(er + 1.41) * math.log(5.98 * h / (0.8 * w + copper))
                      for w in (width, other_width)]
            impedance = sum(single) * (1 - 0.48 * math.exp(-0.96 * gap / h))
            result.append({"overlap_mm": round(overlap, 3), "gap_mm": round(gap, 3),
                           "widths_mm": [width, other_width], "unmasked_approx_ohms": round(impedance, 1)})
    if not (result):
        raise ValueError("Missing coupled USB segments")
    return sorted(result, key=lambda section: -section["overlap_mm"])


def check_assembly(stem, directory, half, cam):
    from gerber_assembly import by_component, plots, via_map

    def read_csv(path):
        with path.open(newline="") as stream:
            return list(csv.DictReader(stream))

    side = half[0]
    sockets = {f"SW_{side}{i:02d}" for i in range(21)}
    hand_fit = {f"ENC_{side}1", f"SW_{side}PWR1"}
    paste = {face: by_component(plots(cam, extension))
             for face, extension in (("top", "gtp"), ("bottom", "gbp"))}
    registration = read_csv(directory / f"{half}-manual-sockets.csv")
    if not ({row["ref"] for row in registration} == sockets and len(registration) == 21):
        raise ValueError(half)
    for row in registration:
        ref = row["ref"]
        actual = {(round(ap.centroid.x, 6), round(ap.centroid.y, 6))
                  for ap in paste["bottom"][ref]}
        named = {(float(row[f"aperture{i}_x_mm"]), float(row[f"aperture{i}_y_mm"]))
                 for i in (1, 2)}
        if not (row["side"] == "bottom" and ref not in paste["top"] and len(actual) == 2 and actual == named):
            raise ValueError(ref)
    treatments = read_csv(cam / "Via-Treatment.csv")
    expected = [{key: str(value) for key, value in item.items()} for item in via_map(cam)]
    if not (treatments == expected):
        raise ValueError((half, "via treatment map differs from released plots"))
    netlist = ET.parse(stem.with_suffix(".xml"))
    items = {comp.get("ref"): comp.findtext("./fields/field[@name='MPN']")
             for comp in netlist.findall("./components/comp")
             if comp.find("./property[@name='exclude_from_bom']") is None}
    if not (all(items.values())):
        raise ValueError((half, "empty MPN"))
    bom = read_csv(directory / f"{half}-BOM.csv")
    positions = read_csv(directory / f"{half}-positions.csv")
    bom_items = {}
    for row in bom:
        refs = []
        for group in row["Refs"].split(","):
            first, sep, last = group.partition("-")
            if not sep:
                refs.append(first)
                continue
            start = re.fullmatch(r"(\D+)(\d+)", first)
            end = re.fullmatch(r"(\D+)(\d+)", last)
            if not (start and end and start[1] == end[1]):
                raise ValueError((half, group))
            refs.extend(f"{start[1]}{n:0{len(start[2])}d}" for n in range(int(start[2]), int(end[2]) + 1))
        if not (len(refs) == int(row["Qty"]) and not set(refs).intersection(bom_items)):
            raise ValueError((half, row))
        bom_items.update(dict.fromkeys(refs, row["MPN"]))
    if not (bom_items == items):
        raise ValueError((half, "BOM part mismatches", bom_items.items() ^ items.items()))
    if not (not any(re.search(r"(?i)nice.?nano|trrs", row["Value"] + row["MPN"]) for row in bom)):
        raise ValueError(half)
    pcb = {ref: (x, y, angle, block)
           for ref, x, y, angle, block in footprints(stem.with_suffix(".kicad_pcb"))}
    machine = {row["Ref"] for row in positions if not row["Ref"].startswith("FID_")}
    expected_machine = items.keys() - hand_fit - sockets
    if not (machine == expected_machine):
        raise ValueError((half, machine ^ expected_machine))
    if not ({row["Ref"] for row in positions if row["Ref"].startswith("FID_")} == {
        ref for ref in pcb if ref.startswith("FID_")}):
        raise ValueError((half, "fiducials"))
    if not (len(positions) == len({row["Ref"] for row in positions})):
        raise ValueError((half, "duplicate placement"))
    for row in positions:
        ref = row["Ref"]
        x, y, angle, block = pcb[ref]
        side_in_pcb = "top" if re.search(r'\(layer "F.Cu"\)', block.split('(property "Reference"')[0]) else "bottom"
        if not (row["Side"] == side_in_pcb):
            raise ValueError((half, ref, "assembly side"))
        if ref in machine:
            if not ([face for face in paste if ref in paste[face]] == [row["Side"]]):
                raise ValueError((half, ref, "paste side"))
        if not (math.isclose(x, float(row["PosX"]), abs_tol=0.001)):
            raise ValueError((half, ref, "placement X origin"))
        if not (math.isclose(-y, float(row["PosY"]), abs_tol=0.001)):
            raise ValueError((half, ref, "placement Y origin"))
        if not (abs((float(row["Rot"]) - angle + 180) % 360 - 180) <= 0.001):
            raise ValueError((half, ref, "rotation"))
    return {"bom_parts": len(items), "smt_parts": len(machine), "manual_through_hole": sorted(hand_fit),
            "fiducials_in_machine_data": len(positions) - len(machine),
            "manual_bottom_sockets": len(sockets), "mapped_fill_cap_vias": len(treatments),
            "via_sites_intersecting_paste": sum(bool(row["paste_components"]) for row in treatments)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boards", type=Path)
    parser.add_argument("cam", type=Path, help="directory with Left and Right export folders")
    parser.add_argument("--assembly", type=Path, help="directory with Left and Right BOM and placement exports")
    args = parser.parse_args()
    result = {}
    for half in ("Left", "Right"):
        prefix = f"Hojicha44-Integrated-{half}"
        result[half] = {
            "usb_draft_geometry": usb_geometry(args.boards / f"{prefix}.kicad_pcb"),
            "exported_CAM": check_cam(args.cam / half, prefix, half),
        }
        if args.assembly:
            result[half]["checked_assembly"] = check_assembly(args.boards / prefix, args.assembly / half, half, args.cam / half)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
