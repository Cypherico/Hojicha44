#!/usr/bin/env python3
"""Generate the held two-wire nPM1304 battery-breaker review schematic."""
import argparse
from pathlib import Path

from gen_battery_disconnect import CAPACITOR, RESISTOR, SOT23, pin_block, place
from gen_schematic import LIB_IDS, Sch, get_symbol, load_lib, pin_numbers, pin_offsets, render

CONTROLLER = (
    ("VIN", "power_in", "VIN"), ("UV", "input", "ENABLE"),
    ("OV", "input", "GND"), ("RETRY", "input", "GND"),
    ("GND", "power_in", "GND"), ("SHDN", "input", "ENABLE"),
    ("FAULT", "open_collector", None), ("VOUT", "power_in", "VBAT"),
    ("SENSE", "input", "SENSE"), ("GATE", "output", "GATE"),
)
PARTS = (
    ("J3", "Conn_01x02", "SM02B-SRSS-TB(LF)(SN)",
     "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal", ("PACK", "GND")),
    ("SW1", "SW_SPDT", "Hard battery disconnect", "", (None, "PACK", "VIN")),
    ("Q1", "Q_NMOS_GSD", "DMN3023L-7", SOT23, ("GATE", "COMMON", "VIN")),
    ("Q2", "Q_NMOS_GSD", "DMN3023L-7", SOT23, ("GATE", "COMMON", "INTERMEDIATE")),
    ("Q3", "Q_NMOS_GSD", "DMN3023L-7", SOT23, ("GATE", "INTERMEDIATE", "SENSE")),
    ("R9", "R", "0.27", RESISTOR, ("SENSE", "VBAT")),
    ("R10", "R", "100k", RESISTOR, ("VIN", "ENABLE")),
    ("C4", "C", "100n", CAPACITOR, ("VIN", "GND")),
    ("C5", "C", "47n", CAPACITOR, ("GATE", "COMMON")),
    ("J4", "Conn_01x02", "nPM1304 VBAT fixture", "", ("VBAT", "GND")),
)


def generate(output):
    sch = Sch(output.stem)
    blocks, pins, offsets = load_lib()
    connector = "Conn_01x02"
    LIB_IDS[connector] = f"Connector_Generic:{connector}"
    block = get_symbol("Connector_Generic.kicad_sym", connector)
    blocks[connector] = block.replace(f'(symbol "{connector}"', f'(symbol "{LIB_IDS[connector]}"', 1)
    pins[connector] = pin_numbers(block)
    offsets[connector] = pin_offsets(block)
    symbols = {part[1] for part in PARTS} | {"PWR_FLAG"}
    sch.lib = {name: blocks[name] for name in sorted(symbols)}
    sch.pins = {name: pins[name] for name in symbols}
    sch.offs = {name: offsets[name] for name in symbols}
    for index, part in enumerate(PARTS):
        place(sch, *part, 50.8 + 81.28 * (index % 4), 55.88 + 38.1 * (index // 4))
    symbol = "LTC4368-1"
    pin_block(sch, symbol, CONTROLLER)
    place(sch, "U3", symbol, "LTC4368HMS-1#PBF", "Package_SO:MSOP-10_3x3mm_P0.5mm",
          tuple(pin[2] for pin in CONTROLLER), 111.76, 180.34)
    for index, net in enumerate(("VIN", "GND", "VBAT"), 1):
        x, y = 111.76 + index * 45.72, 231.14
        sch.place("PWR_FLAG", f"#FLG{index:02}", "PWR_FLAG", "", x, y)
        px, py = sch.tip("PWR_FLAG", x, y, "1")
        sch.wire(px, py, px, py + 5.08)
        sch.label(net, px, py + 5.08)
    sch.text("TWO-WIRE BATTERY BREAKER — HELD FOR ELECTRICAL QUALIFICATION",
             157.48, 27.94, 2.54)
    output.write_text(render(sch))
    library = output.with_suffix(".kicad_sym")
    block = sch.lib[symbol].replace(f'"Hojicha44:{symbol}"', f'"{symbol}"', 1)
    library.write_text(f"(kicad_symbol_lib (version 20231120) (generator kicad_symbol_editor)\n"
                       f"{block}\n)\n")
    project = output.with_suffix(".kicad_pro")
    if not project.exists():
        project.write_text("{}\n")
    table = output.with_name("sym-lib-table")
    if not table.exists():
        table.write_text('(sym_lib_table (version 7) (lib (name "Hojicha44") (type "KiCad") '
                         f'(uri "${{KIPRJMOD}}/{library.name}") (options "") (descr "")))\n')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    generate(parser.parse_args().output)
