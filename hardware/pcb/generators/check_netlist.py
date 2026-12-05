#!/usr/bin/env python3
"""Compare KiCad's schematic connectivity to the placed board's own pad nets."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import xml.etree.ElementTree as ET

from check_board import committed_pads
from gen_pcb import KICAD_CLI

PCB_DIR = Path(__file__).resolve().parents[1] / "kicad"


def check_half(half, cli, scratch):
    project = PCB_DIR / f"Hojicha44-{half}"
    netlist = scratch / f"{half}.xml"
    subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", str(netlist), str(project.with_suffix(".kicad_sch"))], check=True)
    schematic = {
        (node.attrib["ref"], node.attrib["pin"]): net.attrib["name"]
        for net in ET.parse(netlist).findall("./nets/net")
        for node in net.findall("node") if not node.attrib["ref"].startswith("#")
    }
    board = {(ref, pin): net for ref, pin, _, _, _, _, _, net, *_ in
             committed_pads(project.with_suffix(".kicad_pcb")) if pin and net}
    if len(schematic) != 151 or len(set(schematic.values())) != 52:
        raise ValueError(f"{half}: unexpected schematic pin or net count")
    if board != schematic:
        differences = [f"{ref}.{pin}: PCB={board.get((ref, pin))!r} "
                       f"schematic={schematic.get((ref, pin))!r}"
                       for ref, pin in sorted(board.keys() | schematic.keys())
                       if board.get((ref, pin)) != schematic.get((ref, pin))]
        raise ValueError(f"{half}: pad-net mismatch:\n" + "\n".join(differences))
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
