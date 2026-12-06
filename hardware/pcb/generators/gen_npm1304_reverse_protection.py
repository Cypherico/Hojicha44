#!/usr/bin/env python3
"""Generate the standalone LP272247 / nPM1304 reverse protection schematic."""
import argparse
from pathlib import Path

from gen_schematic import LIB_IDS, Sch, get_symbol, load_lib, pin_offsets, render


COMPARATOR = "TLV3011B"
CMP_LIB = "HojichaProtection"
CMP_PINS = (
    ("1", "OUT", "open_collector", 10.16, 0, 180, "OUT"),
    ("2", "V-", "power_in", 0, -10.16, 90, "GND"),
    ("3", "IN+", "input", -10.16, 2.54, 0, "IN_PLUS"),
    ("4", "IN-", "input", -10.16, -2.54, 0, "IN_MINUS"),
    ("5", "REF", "output", 10.16, -5.08, 180, "REF"),
    ("6", "V+", "power_in", 0, 10.16, 270, "SUPPLY"),
)
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SH = "Connector_JST:JST_SH_"


def comparator_symbol():
    lines = [
        f'(symbol "{COMPARATOR}"',
        '(property "Reference" "U" (at 0 0 0) (effects (font (size 1.27 1.27))))',
        f'(property "Value" "{COMPARATOR}" (at 0 0 0) (effects (font (size 1.27 1.27))))',
        f'(symbol "{COMPARATOR}_0_1" (rectangle (start -7.62 7.62) (end 7.62 -7.62)'
        ' (stroke (width 0.254) (type default)) (fill (type background))))',
        f'(symbol "{COMPARATOR}_1_1"',
    ]
    for pin, name, kind, x, y, angle, _ in CMP_PINS:
        lines.append(f'(pin {kind} line (at {x} {y} {angle}) (length 2.54)'
                     f' (name "{name}" (effects (font (size 1 1))))'
                     f' (number "{pin}" (effects (font (size 1 1)))))')
    return "\n".join(lines + ["))"])


def place(sch, ref, symbol, value, footprint, nets, x, y, mpn=None):
    props_y = y - (17.78 if symbol == COMPARATOR else 8.89)
    sch.place(symbol, ref, value, footprint, x, y, props_at=props_y, mpn=mpn or value)
    for pin, net in zip(sch.pins[symbol], nets):
        px, py = sch.tip(symbol, x, y, pin)
        if abs(px - x) >= 2.54:
            dx = 10.16 if px > x else -21.59
            end = px + dx, py
        else:
            end = px, py + (5.08 if py > y else -2.54)
        sch.wire(px, py, *end)
        sch.label(net, *end)


def generate(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    sch = Sch(output.stem)
    symbols, pins, offsets = load_lib()
    used = ("R", "C", "Q_PMOS_GSD", "Q_NMOS_GSD", "1N4001", "Conn_01x03_Socket", "PWR_FLAG")
    sch.lib = {name: symbols[name] for name in used}
    sch.pins = {name: pins[name] for name in used}
    sch.offs = {name: offsets[name] for name in used}
    two_pin = "Conn_01x02_Socket"
    LIB_IDS[two_pin] = f"Connector:{two_pin}"
    sch.lib[two_pin] = get_symbol("Connector.kicad_sym", two_pin).replace(
        f'"{two_pin}"', f'"{LIB_IDS[two_pin]}"', 1)
    sch.pins[two_pin] = ["1", "2"]
    sch.offs[two_pin] = pin_offsets(sch.lib[two_pin])
    LIB_IDS[COMPARATOR] = f"{CMP_LIB}:{COMPARATOR}"
    symbol = comparator_symbol()
    sch.lib[COMPARATOR] = symbol.replace(f'"{COMPARATOR}"', f'"{LIB_IDS[COMPARATOR]}"', 1)
    sch.pins[COMPARATOR] = [p[0] for p in CMP_PINS]
    sch.offs[COMPARATOR] = {p[0]: (p[3], p[4]) for p in CMP_PINS}

    def resistor(ref, value, code, nets, x, y):
        place(sch, ref, "R", value, R0603, nets, x, y, f"RC0603FR-07{code}L")

    def cap(ref, value, code, nets, x, y):
        place(sch, ref, "C", value, C0603, nets, x, y, f"C0603C{code}K3RACTU")

    def pfet(ref, nets, x, y):
        place(sch, ref, "Q_PMOS_GSD", "DMP2035U-7", SOT23, nets, x, y)

    def diode(ref, nets, x, y, model="BAS116H,115"):
        place(sch, ref, "1N4001", model, "Diode_SMD:D_SOD-123F", nets, x, y)

    sch.text("LP272247 / nPM1304 reverse battery protection", 25.4, 20.32, 3)
    sch.text("STANDALONE ENGINEERING SCHEMATIC   |   LIVE PACK AND FABRICATION HOLD", 25.4, 27.94, 1.5)
    sch.text("1   PACK ADAPTER", 25.4, 43.18, 2)
    place(sch, "J1", two_pin, "LP272247 connector", SH + "BM02B-SRSS-TB_1x02-1MP_P1.00mm_Vertical",
          ("ADAPTER_PLUS", "ADAPTER_MINUS"), 58.42, 60.96, "BM02B-SRSS-TB")
    resistor("R1", "100k", "100K", ("ADAPTER_MINUS", "ADAPTER_WITNESS"), 109.22, 60.96)
    place(sch, "J2", "Conn_01x03_Socket", "Adapter output",
          SH + "BM03B-SRSS-TB_1x03-1MP_P1.00mm_Vertical",
          ("ADAPTER_PLUS", "ADAPTER_WITNESS", "ADAPTER_MINUS"), 172.72, 60.96, "BM03B-SRSS-TB")
    sch.text("J2 to J3 wire map 1 to 1, 2 to 2, 3 to 3", 205.74, 55.88, 1.5)
    sch.text("Put R1 at the battery end of the adapter.", 205.74, 62.23, 1.5)
    sch.text("Confirm the purchased pack pinout before assigning J1.", 205.74, 68.58, 1.5)

    sch.text("2   BIDIRECTIONAL POWER PATH", 25.4, 85.09, 2)
    place(sch, "J3", "Conn_01x03_Socket", "Protection input",
          SH + "BM03B-SRSS-TB_1x03-1MP_P1.00mm_Vertical",
          ("PACK", "PILOT", "GND"), 58.42, 104.14, "BM03B-SRSS-TB")
    pfet("Q1", ("GATE1", "MID", "PACK"), 111.76, 104.14)
    pfet("Q3", ("GATE", "COMMON", "MID"), 168.91, 104.14)
    pfet("Q2", ("GATE", "COMMON", "VBAT"), 226.06, 104.14)
    place(sch, "J4", two_pin, "nPM1304 interface", "", ("VBAT", "GND"), 287.02, 104.14)
    sch.text("Power path  PACK -> Q1 -> MID -> Q3 -> COMMON -> Q2 -> VBAT", 30.48, 121.92, 1.5)
    sch.text("VBAT requires Nordic's local 2.2 uF decoupling at the PMIC.", 30.48, 128.27, 1.5)

    sch.text("3   DIFFERENTIAL POLARITY PROOF AND DEFAULT OFF", 25.4, 137.16, 2)
    for index, part in enumerate((
        ("R2", "1.2M", "1M2", ("PACK", "PILOT")),
        ("R3", "3.3M", "3M3", ("PACK", "IN_MINUS")),
        ("R4", "787k", "787K", ("REF", "IN_MINUS")),
        ("R5", "3.3M", "3M3", ("IN_MINUS", "GND")),
        ("R7", "2.4M", "2M4", ("REF", "IN_PLUS")),
    )):
        resistor(*part, 44.45 + 38.1 * index, 162.56)
    place(sch, "R6", "R", "12M", "Resistor_SMD:R_1206_3216Metric",
          ("PILOT", "IN_PLUS"), 234.95, 162.56, "CRMA1206AF12M0FKEF")
    place(sch, "U1", COMPARATOR, "TLV3011BIDBVR", "Package_TO_SOT_SMD:SOT-23-6",
          tuple(p[6] for p in CMP_PINS), 279.4, 162.56)
    resistor("R10", "100R", "100R", ("COMMON", "SUPPLY"), 336.55, 162.56)
    cap("C1", "100n", "104", ("SUPPLY", "GND"), 374.65, 162.56)

    sch.text("4   GATE SLEW AND INDEPENDENT RAW POLARITY VETO", 25.4, 190.5, 2)
    for index, part in enumerate((
        ("R8", "4.7M", "4M7", ("COMMON", "GATE")),
        ("R9", "220k", "220K", ("OUT", "GATE")),
        ("R11", "1.5M", "1M5", ("MID", "GATE1")),
        ("R12", "220k", "220K", ("SINK1", "GATE1")),
    )):
        resistor(*part, 44.45 + 38.1 * index, 215.9)
    cap("C2", "82n", "823", ("GATE", "COMMON"), 196.85, 215.9)
    cap("C3", "10n", "103", ("GATE1", "MID"), 234.95, 215.9)
    diode("D1", ("GATE1", "GND"), 279.4, 215.9)
    diode("D2", ("GUARD", "SINK1"), 330.2, 215.9, model="BAS70H,115")
    place(sch, "Q4", "Q_NMOS_GSD", "BSS138W-7-F", "Package_TO_SOT_SMD:SOT-323_SC-70",
          ("PACK", "PILOT", "GUARD"), 379.73, 215.9)

    for index, net in enumerate(("GND", "SUPPLY"), 1):
        x, y = 43.18 + 63.5 * index, 243.84
        sch.place("PWR_FLAG", f"#FLG{index:02}", "PWR_FLAG", "", x, y)
        px, py = sch.tip("PWR_FLAG", x, y, "1")
        sch.wire(px, py, px, py + 5.08)
        sch.label(net, px, py + 5.08)
    sch.text("See hardware/spec/npm1304-reverse-protection.md for limits and verification.", 25.4, 265.43, 1.5)
    output.write_text(render(sch).replace('(rev "0.0")', '(rev "R1")'))
    library = output.with_suffix(".kicad_sym")
    library.write_text(f"(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n{symbol}\n)\n")
    output.with_name("sym-lib-table").write_text(
        f'(sym_lib_table (version 7) (lib (name "{CMP_LIB}") (type "KiCad") '
        f'(uri "${{KIPRJMOD}}/{library.name}") (options "") (descr "")))\n')
    output.with_suffix(".kicad_pro").write_text("{}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", type=Path,
                        default=Path(__file__).resolve().parents[1] / "circuits/npm1304"
                        / "npm1304-reverse-protection.kicad_sch")
    generate(parser.parse_args().output)
