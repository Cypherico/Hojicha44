#!/usr/bin/env python3
"""Build the LP272247 adapter from its KiCad schematic and routed geometry.

Run with KiCad's Python (pcbnew), passing the path to Freerouting CLI.
"""
from pathlib import Path
import argparse
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import pcbnew as pcb

from gen_npm1304_integrated import OUTPUT
from gen_pcb import KICAD_CLI, STOCK_FP

STEM = "Hojicha44-LP272247-Pack-Harness"
PLACEMENT = {
    "J201": (55, 58.2),
    "J202": (55, 50.9),
    "TH201": (57.6, 54.1),
    "R1": (53.5, 54.1),
}


def point(x, y):
    return pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))


def origin(footprint, xml, root_uuid):
    identifiers = pcb.KIID_PATH()
    identifiers.push_back(pcb.KIID(root_uuid))
    identifiers.push_back(pcb.KIID(xml.findtext("tstamps")))
    footprint.SetPath(identifiers)


def build(scratch):
    schematic = OUTPUT / f"{STEM}.kicad_sch"
    netlist = scratch / "adapter.xml"
    subprocess.run([KICAD_CLI, "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", str(netlist), str(schematic)], check=True)
    xml = ET.parse(netlist)
    board = pcb.BOARD()
    board.GetDesignSettings().SetBoardThickness(pcb.FromMM(.6))
    title = board.GetTitleBlock()
    title.SetTitle("Hojicha44 LP272247 Pack Adapter")
    title.SetComment(0, "Engineering verification only. Fabrication and live battery holds apply.")
    root_uuid = re.search(r'\(uuid "([^"]+)"\)', schematic.read_text())[1]
    nets = {}
    pin_nets = {}
    for net in xml.findall("./nets/net"):
        name = net.get("name")
        info = pcb.NETINFO_ITEM(board, name)
        board.Add(info)
        nets[name] = info
        for pin in net.findall("./node"):
            pin_nets[pin.get("ref"), pin.get("pin")] = name

    expected = set()
    for component in xml.findall("./components/comp"):
        ref = component.get("ref")
        library, name = component.findtext("footprint").split(":")
        folder = (OUTPUT if library == "HojichaIntegrated" else Path(STOCK_FP)) / f"{library}.pretty"
        footprint = pcb.FootprintLoad(str(folder), name)
        footprint.SetFPID(pcb.LIB_ID(library, name))
        footprint.SetReference(ref)
        footprint.SetValue(component.findtext("value"))
        footprint.SetPosition(point(*PLACEMENT[ref]))
        footprint.Reference().SetLayer(pcb.F_Fab)
        footprint.Value().SetVisible(False)
        field = pcb.PCB_FIELD(footprint, pcb.FIELD_T_USER, "MPN")
        field.SetText(component.findtext("fields/field[@name='MPN']"))
        field.SetVisible(False)
        footprint.Add(field)
        origin(footprint, component, root_uuid)
        board.Add(footprint)
        for pad in footprint.Pads():
            terminal = ref, pad.GetNumber()
            if terminal in pin_nets:
                expected.add(terminal)
                pad.SetNet(nets[pin_nets[terminal]])
    if expected != pin_nets.keys():
        raise ValueError(f"Pad mapping mismatch: {pin_nets.keys()-expected}")

    perimeter = ((49, 49), (61, 49), (61, 61.65), (49, 61.65))
    for start, end in zip(perimeter, perimeter[1:] + perimeter[:1]):
        line = pcb.PCB_SHAPE(board)
        line.SetShape(pcb.SHAPE_T_SEGMENT)
        line.SetLayer(pcb.Edge_Cuts)
        line.SetStart(point(*start))
        line.SetEnd(point(*end))
        line.SetWidth(pcb.FromMM(.05))
        board.Add(line)

    for label, x, y in (("+", 52, 52.4), ("-", 58, 52.4), ("LP272247", 55, 55.7)):
        text = pcb.PCB_TEXT(board)
        text.SetText(label)
        text.SetLayer(pcb.B_SilkS)
        text.SetTextSize(point(.8, .8))
        text.SetTextThickness(pcb.FromMM(.14))
        text.SetMirrored(True)
        text.SetPosition(point(x, y))
        board.Add(text)
    return board


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("freerouting", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="hojicha-pack-pcb-") as directory:
        scratch = Path(directory)
        board = build(scratch)
        design, session = scratch / "adapter.dsn", scratch / "adapter.ses"
        if not pcb.ExportSpecctraDSN(board, str(design)):
            raise RuntimeError("Specctra export failed")
        subprocess.run([str(args.freerouting.resolve()), "-de", str(design), "-do",
                        str(session), "-mp", "12", "-mt", "1"], check=True)
        if not pcb.ImportSpecctraSES(board, str(session)):
            raise RuntimeError("Specctra session import failed")
        pcb.SaveBoard(str(OUTPUT / f"{STEM}.kicad_pcb"), board)


if __name__ == "__main__":
    main()
