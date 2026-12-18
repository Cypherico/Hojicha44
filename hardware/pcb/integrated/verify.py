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
from design import GPIO


def check_hardware(folder, half):
    stem = folder / f"Hojicha44-Integrated-{half}"
    xml = ET.parse(stem.with_suffix(".xml"))
    expected_parts = {"R1": "RN73H1JTTD7153B25", "R2": "RN73H1JTTD6492B25",
                      "R3": "RN73H1JTTD1003B25", "R5": "RC0603FR-07100KL",
                      "C11": "GRM1885C1H103JA01J", "Q1": "DMN2056U-7", "Q2": "DMN2056U-7"}
    mpns = {node.get("ref"): node.findtext("./fields/field[@name='MPN']")
            for node in xml.findall("./components/comp")}
    for ref, mpn in expected_parts.items():
        assert mpns.get(f"{ref[0]}_{half[0]}{ref[1:]}") == mpn, (half, ref, mpn)
    schematic = {(n.get("ref"), n.get("pin")): net.get("name")
                 for net in xml.findall("./nets/net") for n in net.findall("node")}
    pads = {}
    for ref, _, _, _, block in footprints(stem.with_suffix(".kicad_pcb")):
        assert "NiceNano" not in block and "TRRS" not in block, f"{half} obsolete footprint {ref}"
        for kind, item in split_top(block):
            if kind != "pad":
                continue
            pin = re.match(r'\(pad "([^"]*)"', item)[1]
            net = re.search(r'\(net (?:\d+ )?"([^"]+)"\)', item)
            if not net:
                continue
            key = ref, pin
            assert key not in pads or pads[key] == net[1], f"{half} duplicate pad disagrees {key}"
            pads[key] = net[1]
    diff = pads.items() ^ schematic.items()
    assert not diff, f"{half} PCB / schematic parity errors ({len(diff)}): {sorted(diff)[:12]}"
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
    for part, expected in critical.items():
        prefix, number = re.fullmatch(r"(\D+)(\d+)", part).groups()
        ref = f"{prefix}_{half[0]}{number}"
        for pin, net in expected.items():
            assert pads.get((ref, str(pin))) == "/" + net, (half, ref, pin, net)
    for pin, net in (("1", "/PACK_FUSED"), ("2", "/BAT_ON")):
        assert pads[f"SW_{half[0]}PWR1", pin] == net, (half, pin, net)
    return {net[1:]: GPIO[net[1:]][1:] for (ref, pin), net in pads.items()
            if ref == f"U_{half[0]}1" and net[1:] in GPIO and GPIO[net[1:]][0] == int(pin)}


def read_pins(dts, prop):
    line = re.search(rf"(?m)^\s*{prop} = ([^;]+);", dts)[1]
    return [(int(port), int(pin, 16), int(flags, 16))
            for port, pin, flags in re.findall(r"&gpio([01]) (0x[\da-f]+) (0x[\da-f]+)", line)]


def check_firmware(directory, half, connected):
    dts = (directory / "zephyr.dts").read_text()
    config = (directory / ".config").read_text()
    left_node, right_node = (re.search(rf"(?s){node}: encoder_\w+ \{{(.*?)\n\s*\}};", dts)[1]
                             for node in ("left_encoder", "right_encoder"))
    local, remote = (left_node, right_node) if half == "Left" else (right_node, left_node)
    assert 'status = "okay"' in local and 'status = "disabled"' in remote, directory
    assert re.search(r"sensors = < &left_encoder &right_encoder >;", dts), directory
    assert "CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y" in config, directory
    assert "CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC_CALIBRATION=y" in config, directory
    assert "CONFIG_CLOCK_CONTROL_NRF_K32SRC_500PPM=y" in config, directory
    assert "CONFIG_ZMK_BATTERY_REPORTING=y" not in config, directory
    assert "CONFIG_USB_SELF_POWERED=y" not in config, directory
    found = {}
    for prefix, prop, flags in (("ROW", "row-gpios", 0x20), ("COL", "col-gpios", 0),
                                ("ENC_A", "a-gpios", 0), ("ENC_B", "b-gpios", 0),
                                ("ENC_SW", "input-gpios", 1)):
        for index, (port, pin, mode) in enumerate(read_pins(local if prefix in ("ENC_A", "ENC_B") else dts, prop)):
            assert mode == flags, (directory, prop, mode)
            found[prefix if prefix.startswith("ENC") else f"{prefix}{index}"] = port, pin
    pair = re.search(r"(?s)pmic_default: pmic_default \{.*?psels = < (0x[\da-f]+) >, < (0x[\da-f]+) >;", dts)
    for name, mux, word in zip(("SCL", "SDA"), (0xb, 0xc), pair.groups()):
        value = int(word, 16)
        assert value >> 16 == mux, (directory, name, word)
        found[name] = ((value >> 5) & 1, value & 0x1f)
    assert found == connected, f"{directory}: PCB-to-firmware mismatch {found.items() ^ connected.items()}"
    assert ("CONFIG_ZMK_USB=y" in config) == (half == "Left"), directory
    assert "pmic: pmic@6b" in dts and "zmk,battery = &pmic" in dts, directory
    assert "CONFIG_HOJICHA44_CHARGING_DISABLED=y" in config, directory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boards", type=Path)
    parser.add_argument("--firmware", type=Path, help="integrated firmware build directory")
    parser.add_argument("--drc", type=Path, help="directory of current KiCad <Half>-DRC.json reports")
    args = parser.parse_args()
    for half in ("Left", "Right"):
        connected = check_hardware(args.boards, half)
        assert connected.keys() == GPIO.keys(), f"{half}: radio pin mapping incomplete"
        if args.firmware:
            builds = list((args.firmware / "build").glob(f"*/hojicha44_{half.lower()}/zephyr"))
            assert len(builds) == 4, f"{half}: expected four firmware variants, found {len(builds)}"
            for build in builds:
                check_firmware(build, half, connected)
        if args.drc:
            report = json.loads((args.drc / f"{half}-DRC.json").read_text())
            if not {"unconnected_items", "schematic_parity", "violations"} <= report.keys():
                raise ValueError(f"{half}: report requires PCB DRC with schematic parity enabled")
            findings = sum(len(report[key]) for key in
                           ("violations", "unconnected_items", "schematic_parity"))
            assert not findings, f"{half}: {findings} PCB DRC or connectivity findings"
        print(f"{half}: schematic and PCB agree, all {len(connected)} radio GPIO assignments checked")


if __name__ == "__main__":
    main()
