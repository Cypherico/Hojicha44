#!/usr/bin/env python3
"""Check exported schematic, KiCad pad and compiled firmware connections."""
import argparse
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generators"))
from audit_silk import footprints, split_top
from design import GPIO, PARTS, REVISION

VARIANTS = ("mac_left", "mac_right", "win_left", "win_right")


MATRIX_GPIO = {
    "ROW0": (46, 0, 22), "ROW1": (48, 0, 24), "ROW2": (47, 1, 0),
    "ROW3": (27, 0, 11), "COL0": (56, 1, 4), "COL1": (57, 1, 6),
    "COL2": (41, 0, 17), "COL3": (44, 0, 20), "COL4": (4, 1, 11),
    "COL5": (6, 1, 13), **{net: pin for net, pin in GPIO.items() if not net.startswith("DIRECT")},
}
MATRIX_REVISIONS = {"0.7.3", "0.7.4", "0.7.5"}


def check_radio_exclusions(board, half):
    # Independent of the generator's placement and rule serialization.
    zones = [item for kind, item in split_top(board) if kind == "zone" and "(keepout" in item]
    if len(zones) != 2:
        raise ValueError(f"{half}: missing or unexpected antenna exclusions")
    for zone in zones:
        fields = dict(split_top(zone))
        layers = set(re.findall(r'"([^"]+)"', fields.get("layers", "")))
        copper = dict(split_top(fields["keepout"]))
        if (layers != {"F.Cu", "In1.Cu", "In2.Cu", "B.Cu"} or
                any(copper.get(feature) != f"({feature} not_allowed)"
                    for feature in ("tracks", "vias", "pads", "copperpour"))):
            raise ValueError(f"{half}: antenna exclusion permits copper or misses a layer")


def check_hardware(folder, half, revision=REVISION):
    stem = folder / f"Hojicha44-Integrated-{half}"
    xml = ET.parse(stem.with_suffix(".xml"))
    board = stem.with_suffix(".kicad_pcb").read_text()
    if xml.findtext("./design/sheet/title_block/rev") != revision or not re.search(
            rf'\(rev "{re.escape(revision)}"\)', board):
        raise ValueError(f"{half}: PCB or schematic revision differs from {revision}")
    expected_parts = {part.ref: part.mpn for part in PARTS if not part.ref.startswith("TP")}
    if revision in {"0.7.3", "0.7.4", "0.7.5"}:
        expected_parts.pop("R12")
    if revision in {"0.7.3", "0.7.4"}:
        # Historical negative fixtures retain the original guard and reservoir.
        expected_parts.pop("C13")
        expected_parts["C2"] = "GRM188R61A225KE34D"
        if revision == "0.7.3":
            expected_parts.pop("C12")
    mpns = {node.get("ref"): node.findtext("./fields/field[@name='MPN']")
            for node in xml.findall("./components/comp")}
    for ref, mpn in expected_parts.items():
        prefix, number = re.fullmatch(r"(\D+)(\d+)", ref).groups()
        actual_ref = f"{prefix}_{half[0]}{number}"
        if mpns.get(actual_ref) != mpn:
            raise ValueError(f"{half}: {actual_ref} expected {mpn}, found {mpns.get(actual_ref)}")
    schematic = {(n.get("ref"), n.get("pin")): net.get("name")
                 for net in xml.findall("./nets/net") for n in net.findall("node")}
    pads = {}
    for ref, _, _, _, block in footprints(stem.with_suffix(".kicad_pcb")):
        if not ("NiceNano" not in block and "TRRS" not in block):
            raise ValueError(f"{half} obsolete footprint {ref}")
        for kind, item in split_top(block):
            if kind != "pad":
                continue
            pin = re.match(r'\(pad "([^"]*)"', item)[1]
            net = re.search(r'\(net (?:\d+ )?"([^"]+)"\)', item)
            if not net:
                continue
            key = ref, pin
            if not (key not in pads or pads[key] == net[1]):
                raise ValueError(f"{half} duplicate pad disagrees {key}")
            pads[key] = net[1]
    diff = pads.items() ^ schematic.items()
    if not (not diff):
        raise ValueError(f"{half} PCB / schematic parity errors ({len(diff)}): {sorted(diff)[:12]}")
    # Independent critical-pin fixture from Raytac vL §2.5, Nordic QFN32
    # pin table, ADI TS8 pin table, GCT drawing and the defined pack pinout.
    critical = {
        "U1": {28: "VDD", 30: "VDD", 32: "VBUS_SENSE", 34: "USB_DM", 35: "USB_DP",
               40: "RESET", 51: "SWDIO", 53: "SWDCLK"},
        "U2": {1: "VDD", 2: "GND", 3: "BUCK_SW", 4: "VSYS", 12: "VDD",
               13: "SDA", 14: "SCL", 17: "VSET1", 18: "NTC", 19: "VBAT",
               20: "VSYS", 21: "VBUS", 22: "VBUS_SENSE", 23: "CC1", 24: "CC2", 33: "GND"},
        "U3": {1: "BAT_ON", 2: "UV", 3: "OV", 4: "GND", 5: "GUARD_EN", 7: "VBAT", 8: "GATE"},
        "J1": {"A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP",
               "A7": "USB_DM", "B7": "USB_DM"},
        "J2": {1: "PACK_POS", 2: "GND", 3: "NTC", 4: "GND"},
        "Q1": {1: "GATE", 2: "SOURCES", 3: "BAT_ON"},
        "Q2": {1: "GATE", 2: "SOURCES", 3: "GUARDED"},
        "DS1": {1: "GUARDED", 2: "GND"},
        "DS2": {1: "BAT_ON", 2: "GND"},
        "DS3": {1: "CC1", 2: "CC2", 3: "GND"},
        "F1": {1: "PACK_POS", 2: "PACK_FUSED"},
        "R11": {1: "GUARDED", 2: "VBAT"},
        "C11": {1: "BAT_ON", 2: "GND"},
    }
    if revision != "0.7.3":
        critical["C12"] = {1: "VDD", 2: "GND"}
    if revision not in {"0.7.3", "0.7.4"}:
        critical["C13"] = {1: "GUARDED", 2: "SOURCES"}
        critical["C2"] = {1: "VBAT", 2: "GND"}
    if revision not in {"0.7.3", "0.7.4", "0.7.5"}:
        critical["F1"][2] = "FUSE_OUT"
        critical["R12"] = {1: "FUSE_OUT", 2: "PACK_FUSED"}
    for part, expected in critical.items():
        prefix, number = re.fullmatch(r"(\D+)(\d+)", part).groups()
        ref = f"{prefix}_{half[0]}{number}"
        for pin, net in expected.items():
            if not (pads.get((ref, str(pin))) == "/" + net):
                raise ValueError((half, ref, pin, net))
    for pin, net in (("1", "/PACK_FUSED"), ("2", "/BAT_ON")):
        if not (pads[f"SW_{half[0]}PWR1", pin] == net):
            raise ValueError((half, pin, net))
    gpio = MATRIX_GPIO if revision in MATRIX_REVISIONS else GPIO
    scanner = check_matrix if revision in MATRIX_REVISIONS else check_direct
    scanner(half, schematic, mpns)
    if revision not in MATRIX_REVISIONS:
        check_radio_exclusions(board, half)
    mapped = {net[1:]: gpio[net[1:]][1:] for (ref, pin), net in pads.items()
              if ref == f"U_{half[0]}1" and net[1:] in gpio and gpio[net[1:]][0] == int(pin)}
    if mapped.keys() != gpio.keys():
        raise ValueError(f"{half}: radio pin mapping incomplete")
    return mapped


def check_direct(half, pads, mpns):
    hand = half[0]
    switches = {ref for ref in mpns if re.fullmatch(r"SW_[LR]\d+", ref)}
    if switches != {f"SW_{hand}{i:02d}" for i in range(21)}:
        raise ValueError(f"{half}: incorrect direct-input inventory")
    if any(re.fullmatch(r"D_[LR]\d+", ref) for ref in mpns):
        raise ValueError(f"{half}: obsolete matrix diode")
    for i in range(21):
        ref = f"SW_{hand}{i:02d}"
        if (mpns[ref] != "CPG135001S30" or pads.get((ref, "1")) != "/GND"
                or pads.get((ref, "2")) != f"/DIRECT{i:02d}"):
            raise ValueError(f"{half}: incorrect direct-input wiring at {ref}")
        nodes = {key for key, net in pads.items() if net == f"/DIRECT{i:02d}"}
        if nodes != {(ref, "2"), (f"U_{hand}1", str(GPIO[f"DIRECT{i:02d}"][0]))}:
            raise ValueError(f"{half}: incorrect direct-input endpoints for {ref}")


def check_matrix(half, pads, mpns):
    # Fixed 6-column matrix. The fourth row has the three thumb switches.
    # SOD-123 pad 1 is the cathode. Current flows from driven columns
    # through the switch and diode into active-high rows with pull-downs.
    hand = half[0]
    diodes = {ref for ref in mpns if re.fullmatch(r"D_[LR]\d+", ref)}
    switches = {ref for ref in mpns if re.fullmatch(r"SW_[LR]\d+", ref)}
    if (diodes != {f"D_{hand}{i:02d}" for i in range(21)}
            or switches != {f"SW_{hand}{i:02d}" for i in range(21)}):
        raise ValueError(f"{half}: incorrect matrix inventory")
    for i in range(21):
        row, col = divmod(i, 6)
        diode, switch = f"D_{hand}{i:02d}", f"SW_{hand}{i:02d}"
        if mpns[diode] != "1N4148W-7-F" or mpns[switch] != "CPG135001S30":
            raise ValueError(f"{half}: incorrect matrix component at position {i}")
        expected = {(diode, "1"): f"/ROW{row}", (diode, "2"): f"/KEY{i:02d}",
                    (switch, "1"): f"/COL{col}", (switch, "2"): f"/KEY{i:02d}"}
        if any(pads.get(pin) != net for pin, net in expected.items()):
            raise ValueError(f"{half}: matrix polarity or connection mismatch at position {i}")


def read_pins(dts, prop):
    match = re.search(rf"(?m)^\s*{prop} = ([^;]+);", dts)
    if not match:
        raise ValueError(f"Generated devicetree lacks {prop}")
    line = match[1]
    return [(int(port), int(pin, 16), int(flags, 16))
            for port, pin, flags in re.findall(r"&gpio([01]) (0x[\da-f]+) (0x[\da-f]+)", line)]


def check_key_transform(dts, directory, half):
    transform = re.search(r"(?ms)^\tdefault_transform: transform \{(.*?)^\t\};", dts)
    required = ["rows = < 0x5 >;", "columns = < 0xc >;"]
    if (not transform or "zmk,matrix-transform = &default_transform;" not in dts
            or any(field not in transform[1] for field in required)):
        raise ValueError(f"{directory}: incorrect default key transform")
    offset = ["col-offset = < 0x6 >;"] if half == "Right" else []
    if re.findall(r"col-offset = [^;]+;", transform[1]) != offset:
        raise ValueError(f"{directory}: incorrect handed key offset")
    mapping = re.search(r"\bmap = < ([^>]+) >;", transform[1])
    # 36 finger keys and six thumb switches. Four positions are reserved
    # in the thumb row for layout variants, with two encoder presses below.
    expected = [row * 256 + column for row, width in enumerate((12, 12, 12, 10))
                for column in range(width)] + [0x400, 0x406]
    if not mapping or [int(cell, 16) for cell in mapping[1].split()] != expected:
        raise ValueError(f"{directory}: changed logical key or encoder position")


def check_direct_firmware(dts, directory, half):
    found = {}
    combo = re.search(r"(?ms)^\tcombined_scan: kscan_composite \{(.*?)^\t\};", dts)
    matrix = re.search(r"(?ms)^\tkscan0: kscan0 \{(.*?)^\t\};", dts)
    if (matrix and 'status = "disabled";' not in matrix[1]):
        raise ValueError(f"{directory}: legacy electrical scanner is enabled")
    if (not combo or 'zmk,kscan = &combined_scan;' not in dts
            or not combo[1].lstrip().startswith('compatible = "zmk,kscan-composite";')
            or 'rows = < 0x5 >;' not in combo[1] or 'columns = < 0x6 >;' not in combo[1]
            or 'wakeup-source;' not in combo[1]
            or re.search(r"kscan = < &kscan0 >", combo[1])):
        raise ValueError(f"{directory}: incorrect active composite scanner")
    children = re.findall(r"(?s)\bkscan = < &(\w+) >;\s*row-offset = < 0x([\da-f]+) >;", combo[1])
    if set(children) != {("enc_push_kscan", "4"), *((f"direct_row{n}", str(n)) for n in range(4))}:
        raise ValueError(f"{directory}: incorrect direct scanner row offsets")
    check_key_transform(dts, directory, half)
    for row, count in enumerate((6, 6, 6, 3)):
        scan = re.search(rf"(?ms)^\tdirect_row{row}: direct_row{row} \{{(.*?)^\t\}};", dts)
        if (not scan or 'compatible = "zmk,kscan-gpio-direct";' not in scan[1]
                or 'wakeup-source;' not in scan[1] or 'status = "disabled";' in scan[1]):
            raise ValueError(f"{directory}: inactive direct scanner row {row}")
        pins = read_pins(scan[1], "input-gpios")
        if len(pins) != count or any(mode != 0x11 for _, _, mode in pins):
            raise ValueError(f"{directory}: incorrect direct-input pull-up or polarity")
        for column, (port, pin, _) in enumerate(pins):
            found[f"DIRECT{row * 6 + column:02d}"] = port, pin
    encoder = re.search(r"(?ms)^\tenc_push_kscan: kscan_enc_push \{(.*?)^\t\};", dts)
    if not encoder:
        raise ValueError(f"{directory}: missing encoder push scanner")
    return found, encoder[1]


def check_firmware(directory, half, connected):
    dts = (directory / "zephyr.dts").read_text()
    config = set((directory / ".config").read_text().splitlines())
    left_node, right_node = (re.search(rf"(?s){node}: encoder_\w+ \{{(.*?)\n\s*\}};", dts)[1]
                             for node in ("left_encoder", "right_encoder"))
    local, remote = (left_node, right_node) if half == "Left" else (right_node, left_node)
    if not ('status = "okay"' in local and 'status = "disabled"' in remote):
        raise ValueError(directory)
    if not (re.search(r"sensors = < &left_encoder &right_encoder >;", dts)):
        raise ValueError(directory)
    if not ("CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y" in config):
        raise ValueError(directory)
    if not ("CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC_CALIBRATION=y" in config):
        raise ValueError(directory)
    if not ("CONFIG_CLOCK_CONTROL_NRF_K32SRC_500PPM=y" in config):
        raise ValueError(directory)
    if not ("CONFIG_ZMK_BATTERY_REPORTING=y" not in config):
        raise ValueError(directory)
    if not ("CONFIG_USB_SELF_POWERED=y" not in config):
        raise ValueError(directory)
    inputs = []
    if "DIRECT00" in connected:
        found, encoder = check_direct_firmware(dts, directory, half)
        if "CONFIG_ZMK_KSCAN_DIRECT_POLLING=y" in config:
            raise ValueError(f"{directory}: direct keys must use interrupts")
    else:
        matrix = re.search(r"(?ms)^\s*kscan0: kscan0 \{(.*?)^\s*\};", dts)
        if (not matrix or 'compatible = "zmk,kscan-gpio-matrix";' not in matrix[1]
                or 'diode-direction = "col2row";' not in matrix[1]):
            raise ValueError(f"{directory}: compiled matrix diode direction must be col2row")
        inputs.extend((("ROW", matrix[1], "row-gpios", 0x20), ("COL", matrix[1], "col-gpios", 0)))
        found, encoder = {}, dts
    inputs.extend((("ENC_A", local, "a-gpios", 0), ("ENC_B", local, "b-gpios", 0),
                   ("ENC_SW", encoder, "input-gpios", 1)))
    for prefix, node, prop, flags in inputs:
        for index, (port, pin, mode) in enumerate(read_pins(node, prop)):
            if mode != flags:
                raise ValueError((directory, prop, mode))
            found[prefix if prefix.startswith("ENC") else f"{prefix}{index}"] = port, pin
    pair = re.search(r"(?s)pmic_default: pmic_default \{.*?psels = < (0x[\da-f]+) >, < (0x[\da-f]+) >;", dts)
    for name, mux, word in zip(("SCL", "SDA"), (0xb, 0xc), pair.groups()):
        value = int(word, 16)
        if not (value >> 16 == mux):
            raise ValueError((directory, name, word))
        found[name] = ((value >> 5) & 1, value & 0x1f)
    if not (found == connected):
        raise ValueError(f"{directory}: PCB-to-firmware mismatch {found.items() ^ connected.items()}")
    if not (("CONFIG_ZMK_USB=y" in config) == (half == "Left")):
        raise ValueError(f"{directory}: USB mode does not match {half} split role")
    if not ("pmic: pmic@6b" in dts and "zmk,battery = &pmic" in dts):
        raise ValueError(directory)
    expected = {"CONFIG_HOJICHA44_CHARGING_DISABLED=y"}
    policies = {line for line in config if line.startswith("CONFIG_HOJICHA44_")
                and line.endswith("=y")}
    if policies != expected:
        raise ValueError(f"{directory}: unexpected charging policy {policies}")
    if ("CONFIG_ZMK_SPLIT_ROLE_CENTRAL=y" in config) != (half == "Left"):
        raise ValueError(f"{directory}: split role does not match {half}")
    if "CONFIG_ZMK_SETTINGS_RESET_ON_START=y" in config:
        raise ValueError(f"{directory}: application is configured to reset settings")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boards", type=Path)
    parser.add_argument("--firmware", type=Path, help="integrated firmware build directory")
    parser.add_argument("--erc", type=Path, help="directory of current KiCad <Half>-ERC.json reports")
    parser.add_argument("--drc", type=Path, help="directory of current KiCad <Half>-DRC.json reports")
    args = parser.parse_args()
    for half in ("Left", "Right"):
        connected = check_hardware(args.boards, half)
        if args.firmware:
            builds = args.firmware / "build"
            expected = {builds / variant / f"hojicha44_{half.lower()}" / "zephyr"
                        for variant in VARIANTS}
            if set(builds.glob(f"*/hojicha44_{half.lower()}/zephyr")) != expected:
                raise ValueError(f"{half}: missing or unexpected firmware variants")
            for build in sorted(expected):
                check_firmware(build, half, connected)
        if args.drc:
            report = json.loads((args.drc / f"{half}-DRC.json").read_text())
            if not {"unconnected_items", "schematic_parity", "violations"} <= report.keys():
                raise ValueError(f"{half}: report requires PCB DRC with schematic parity enabled")
            findings = sum(len(report[key]) for key in
                           ("violations", "unconnected_items", "schematic_parity"))
            if findings:
                raise ValueError(f"{half}: {findings} PCB DRC or connectivity findings")
        if args.erc:
            report = json.loads((args.erc / f"{half}-ERC.json").read_text())
            if (not {"error", "warning"} <= set(report["included_severities"])
                    or not report["sheets"] or any(sheet["violations"] for sheet in report["sheets"])):
                raise ValueError(f"{half}: ERC violations or incomplete ERC scope")
        print(f"{half}: schematic and PCB agree, all {len(connected)} radio GPIO assignments checked")


if __name__ == "__main__":
    main()
