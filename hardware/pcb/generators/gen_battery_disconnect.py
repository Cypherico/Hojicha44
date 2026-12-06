#!/usr/bin/env python3
"""Generate the held battery-disconnect review schematic, independent of either carrier."""
import argparse
from pathlib import Path

from gen_schematic import LIB_IDS, Sch, load_lib, render

# Ordered by actual package pad. Inputs of unused NAND sections go to GND.
COMPARATOR = (
    ("OUTA", "output", "VALID_POWER"), ("INA-", "input", "REFERENCE"),
    ("INA+", "input", "SENSE_POWER"), ("VEE", "power_in", "GND"),
    ("INB+", "input", "SENSE_ID"), ("INB-", "input", "REFERENCE"),
    ("OUTB", "output", "VALID_ID"), ("VCC", "power_in", "CONTROL"),
)
NAND = (
    ("1A", "input", "VALID_POWER"), ("1B", "input", "VALID_ID"),
    ("1Y", "output", "GATE"), ("2A", "input", "GND"),
    ("2B", "input", "GND"), ("2Y", "output", None),
    ("GND", "power_in", "GND"), ("3Y", "output", None),
    ("3A", "input", "GND"), ("3B", "input", "GND"),
    ("4Y", "output", None), ("4A", "input", "GND"),
    ("4B", "input", "GND"), ("VCC", "power_in", "CONTROL"),
)
RESISTOR = "Resistor_SMD:R_0603_1608Metric"
CAPACITOR = "Capacitor_SMD:C_0603_1608Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
DIODE = "Diode_SMD:D_SOD-123F"
PART_NUMBERS = {
    "R1": "ERJ-P08F2R20V",
    "R2": "RC0603FR-072M2L",
    "R3": "RC0603FR-072M2L",
    "R4": "RC0603FR-074M7L",
    "R5": "RC0603FR-071ML",
    "R6": "RC0603FR-0710ML",
    "R7": "RC0603FR-071KL",
    "R8": "RC0603FR-071KL",
    "C1": "GRM188R71C104KA01D",
    "C2": "GRM188R71C104KA01D",
    "C3": "GRM188R71C105KA12D",
    "J1": "Simulator fixture",
    "J2": "Simulator fixture",
}

# Counterpart to battery-disconnect.cir. Pins follow the KiCad library symbols.
PASSIVES = (
    ("Q1", "Q_PMOS_GSD", "DMP1045U-7", SOT23, ("GATE", "COMMON", "PACK")),
    ("Q2", "Q_PMOS_GSD", "DMP1045U-7", SOT23, ("GATE", "COMMON", "SERIES")),
    ("R1", "R", "2.2", "Resistor_SMD:R_1206_3216Metric", ("SERIES", "FUSED")),
    ("F1", "Fuse", "1206L020/30YR", "Fuse:Fuse_1206_3216Metric", ("FUSED", "PROTECTED")),
    ("D1", "1N4001", "BAS116H,115", DIODE, ("SENSE_POWER", "DIODE_POWER")),
    ("D2", "1N4001", "BAS116H,115", DIODE, ("SENSE_ID", "DIODE_ID")),
    ("D3", "1N4001", "BAT54H,115", DIODE, ("CONTROL", "COMMON")),
    ("R2", "R", "2.2M", RESISTOR, ("SENSE_POWER", "GND")),
    ("R3", "R", "2.2M", RESISTOR, ("SENSE_ID", "GND")),
    ("R4", "R", "4.7M", RESISTOR, ("COMMON", "REFERENCE")),
    ("R5", "R", "1M", RESISTOR, ("REFERENCE", "GND")),
    ("R6", "R", "10M", RESISTOR, ("COMMON", "GATE")),
    ("C1", "C", "100n", CAPACITOR, ("CONTROL", "GND")),
    ("C2", "C", "100n", CAPACITOR, ("CONTROL", "GND")),
    ("C3", "C", "1u", CAPACITOR, ("CONTROL", "GND")),
    ("R7", "R", "1k", RESISTOR, ("PACK", "DIODE_POWER")),
    ("R8", "R", "1k", RESISTOR, ("PACK_ID", "DIODE_ID")),
    ("J1", "Conn_01x03_Socket", "Pack simulator", "", ("PACK", "GND", "PACK_ID")),
    ("J2", "Conn_01x03_Socket", "Protected interface", "", ("PROTECTED", "GND", None)),
)


def pin_block(sch, name, pins):
    """A single-unit package symbol makes unused inputs and supply pins visible."""
    LIB_IDS[name] = f"Hojicha44:{name}"
    height = 2.54 * (len(pins) / 2 + 1)
    lines = [f'(symbol "{LIB_IDS[name]}"',
             '(property "Reference" "U" (at 0 0 0) (effects (font (size 1.27 1.27))))',
             f'(property "Value" "{name}" (at 0 0 0) (effects (font (size 1.27 1.27))))',
             f'(symbol "{name}_0_1" (rectangle (start -7.62 2.54) (end 7.62 {-height})'
             ' (stroke (width 0.254) (type default)) (fill (type background))))',
             f'(symbol "{name}_1_1"']
    offsets = {}
    for index, (label, kind, _) in enumerate(pins):
        left = index < len(pins) // 2
        x, angle = (-10.16, 0) if left else (10.16, 180)
        y = -2.54 * (index % (len(pins) // 2))
        number = str(index + 1)
        offsets[number] = (x, y)
        lines.append(f'(pin {kind} line (at {x} {y} {angle}) (length 2.54)'
                     f' (name "{label}" (effects (font (size 1 1))))'
                     f' (number "{number}" (effects (font (size 1 1)))))')
    sch.lib[name] = "\n".join(lines + ["))"])
    sch.pins[name] = list(offsets)
    sch.offs[name] = offsets


def place(sch, ref, symbol, value, footprint, nets, x, y):
    mpn = PART_NUMBERS.get(ref, value)
    sch.place(symbol, ref, value, footprint, x, y, props_at=y - 7.62, mpn=mpn)
    for number, net in enumerate(nets, 1):
        px, py = sch.tip(symbol, x, y, str(number))
        if net is None:
            sch.no_connect(px, py)
            continue
        if abs(px - x) >= 2.54:
            end = px + (5.08 if px > x else -5.08), py
        else:
            end = px, py + (5.08 if py > y else -5.08)
        sch.wire(px, py, *end)
        sch.label(net, *end)


def generate(path):
    sch = Sch(path.stem)
    blocks, pins, offsets = load_lib()
    symbols = {item[1] for item in PASSIVES} | {"PWR_FLAG"}
    sch.lib = {name: blocks[name] for name in sorted(symbols)}
    sch.pins = {name: pins[name] for name in symbols}
    sch.offs = {name: offsets[name] for name in symbols}
    pin_block(sch, "TLV7032DGKR", COMPARATOR)
    pin_block(sch, "SN74HCS00DR", NAND)
    for index, part in enumerate(PASSIVES):
        place(sch, *part, 50.8 + 81.28 * (index % 4), 55.88 + 38.1 * (index // 4))
    place(sch, "U1", "TLV7032DGKR", "TLV7032DGKR",
          "Package_SO:VSSOP-8_3x3mm_P0.65mm", tuple(p[2] for p in COMPARATOR), 111.76, 256.54)
    place(sch, "U2", "SN74HCS00DR", "SN74HCS00DR",
          "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", tuple(p[2] for p in NAND), 243.84, 256.54)
    for index, net in enumerate(("GND", "CONTROL"), 1):
        x, y = 50.8 + index * 45.72, 307.34
        sch.place("PWR_FLAG", f"#FLG{index:02}", "PWR_FLAG", "", x, y)
        px, py = sch.tip("PWR_FLAG", x, y, "1")
        sch.wire(px, py, px, py + 5.08)
        sch.label(net, px, py + 5.08)
    sch.text("EXPERIMENTAL BATTERY DISCONNECT — NO FABRICATION OR LIVE PACK USE", 157.48, 27.94, 2.54)
    path.write_text(render(sch))
    library = path.with_suffix(".kicad_sym")
    names = ("TLV7032DGKR", "SN74HCS00DR")
    symbols = "\n".join(sch.lib[name].replace(f'"Hojicha44:{name}"', f'"{name}"', 1)
                        for name in names)
    library.write_text(f"(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n"
                       f"{symbols}\n)\n")
    project = path.with_suffix(".kicad_pro")
    if not project.exists():
        project.write_text("{}\n")
    table = path.with_name("sym-lib-table")
    if not table.exists():
        table.write_text('(sym_lib_table (version 7) (lib (name "Hojicha44") (type "KiCad") '
                         f'(uri "${{KIPRJMOD}}/{library.name}") (options "") (descr "")))\n')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    generate(parser.parse_args().output)
