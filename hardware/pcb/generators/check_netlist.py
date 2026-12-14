#!/usr/bin/env python3
"""Compare KiCad's schematic connectivity to the placed board's own pad nets."""
import argparse
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import subprocess
import xml.etree.ElementTree as ET

from check_board import committed_pads
from audit_silk import footprints
from battery_circuit import PARTS
from gen_pcb import KICAD_CLI

PCB_DIR = Path(__file__).resolve().parents[1] / "kicad"


def check_half(half, cli, scratch):
    project = PCB_DIR / f"Hojicha44-{half}"
    netlist = scratch / f"{half}.xml"
    subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", str(netlist), str(project.with_suffix(".kicad_sch"))], check=True)
    data = ET.parse(netlist)
    schematic = {
        (node.attrib["ref"], node.attrib["pin"]): net.attrib["name"]
        for net in data.findall("./nets/net")
        for node in net.findall("node") if not node.attrib["ref"].startswith("#")
    }
    board = {(ref, pin): net for ref, pin, _, _, _, _, _, net, *_ in
             committed_pads(project.with_suffix(".kicad_pcb")) if pin and net}
    counts = len(schematic), len(set(schematic.values()))
    if counts != (141, 51):
        raise ValueError(f"{half}: schematic pins/nets {counts}, expected (141, 51)")
    if board != schematic:
        differences = [f"{ref}.{pin}: PCB={board.get((ref, pin))!r} "
                       f"schematic={schematic.get((ref, pin))!r}"
                       for ref, pin in sorted(board.keys() | schematic.keys())
                       if board.get((ref, pin)) != schematic.get((ref, pin))]
        raise ValueError(f"{half}: pad-net mismatch:\n" + "\n".join(differences))
    values = {comp.attrib["ref"]: comp.findtext("value")
              for comp in data.findall("./components/comp")}
    board_parts = {ref: block for ref, _, _, _, block in
                   footprints(project.with_suffix(".kicad_pcb"))}
    for part in PARTS:
        ref = part.reference.format(half[0])
        matching_value = re.search(r'\(property "Value" "([^"]+)"', board_parts[ref])
        if (matching_value is None or matching_value.group(1) != part.value
                or values.get(ref) != part.value):
            raise ValueError(f"{half}: battery part {ref} does not match {part.value}")
    print(f"{half}: all {len(board)} PCB pin/net assignments match "
          f"the {len(set(board.values()))} named KiCad schematic nets")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad-cli", default=KICAD_CLI)
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        for half in ("Left", "Right"):
            check_half(half, args.kicad_cli, Path(temp))


if __name__ == "__main__":
    main()
