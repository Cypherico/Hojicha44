#!/usr/bin/env python3
"""Build the integrated carriers from KiCad netlists and reference mechanical geometry."""
import argparse
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew as pcb

import gen_pcb as reference
from gen_npm1304_adapter_pcb import origin, point
from gen_npm1304_integrated import OUTPUT
from audit_silk import split_top
from check_board import board_instances


# Coordinates in the established design frame. The right carrier mirrors
# placement anchors while retaining the actual handed switch geometry.
PLACEMENT = {
    "J101": (118, 47.6, 180, 180),
    "SW101": (104.3, 51, 0, 0),
    "U101": (120.25, 22.3, -90, 90),
    "U103": (118.0, 37.4, 90, 90),
    "R101": (118.2, 34.5, 90, 90),
    "R102": (116.72, 34.5, 90, 90),
    "D123": (125.0, 46.6, 90, 90),
    "U104": (127.1, 38.7, 0, 180),
    "R108": (128.2, 44.45, 0, 180), "R109": (125, 44.05, 0, 180),
    "R110": (128.2, 45.95, 0, 180), "R111": (123.8, 29.9, 0, 180),
    "R112": (122.4, 31.8, 0, 180), "C111": (120.6, 36.35, 90, 270),
    "C112": (114.65, 14.15, 0, 0), "C113": (120.7, 39.45, 90, 270),
    "Y101": (110.2, 27.0, 270, 90), "C101": (108.1, 28.55, 90, 270),
    "C102": (110.25, 23.85, 0, 180), "C103": (110.32, 22.25, 0, 180),
    "U102": (110.65, 35.8, 90, 90),
    "L101": (110, 31.0, 270, 270), "NT101": (106.55, 34.25, 0, 0),
    "C104": (110.5, 41.45, 0, 0), "C105": (110.7, 43.6, 0, 0),
    "C106": (107.95, 40.45, 90, 90), "C107": (115.8, 31.55, 0, 0),
    "C108": (112.65, 31.55, 180, 180), "C109": (108.1, 31.20, 90, 90),
    "C110": (115.05, 35.15, 90, 90), "R103": (105.85, 37, 0, 0),
    "RN104": (105.4, 32.3, 0, 0), "RN107": (112.3, 0.3, 0, 180),
    "J102": (121.5, 7.3, 0, 180),
    "J103": (109.75, 17.05, 90, 270),
    "SW102": (116.4, 16.9, 0, 180), "SW103": (124.1, 32.15, 0, 180),
    "Q1": (107.6, 37.7, 0, 180), "Q3": (111.6, 37.7, 0, 180),
    "Q2": (116.85, 37.7, 0, 180), "Q4": (108.5, 47.3, 0, 180),
    "U1": (109.0, 43.6, 0, 180),
    "D1": (105.7, 44.75, 90, 270), "D2": (103.5, 50.0, 0, 180),
    "R2": (103.35, 47.95, 0, 180), "R3": (107.0, 50.0, 90, 270),
    "R4": (110.85, 51.7, 90, 270), "R5": (105.75, 52.4, 0, 180),
    "R6": (105.15, 54.45, 0, 180), "R7": (109.6, 28.25, 0, 180),
    "R8": (113.1, 28.25, 0, 180), "R9": (116.5, 28.25, 0, 180),
    "R10": (116.5, 30.2, 0, 180), "R11": (116.8, 44.7, 90, 270),
    "R12": (110.0, 55.15, 90, 270),
    "C1": (111, 46.7, 90, 270), "C2": (108.0, 34.0, 0, 180),
    "C3": (114.0, 34.0, 0, 180),
}
PMIC_GROUP = frozenset(('U102', 'L101', 'NT101', 'C104', 'C105', 'C106', 'C107', 'C108', 'C109', 'C110', 'R103', 'RN104'))
RIGHT_OVERRIDES = {
    "R103": (212.10, 40.35), "RN104": (203.7, 31.0), "C106": (211.15, 43.0),
    "C101": (213.2, 28.75), "C107": (211.45, 29.25),
    "C108": (211.10, 31.75), "C110": (213.65, 36.8), "C112": (203.95, 29.2),
    "Q1": (214.2, 40.5),
}
RIGHT_ROTATIONS = {"C107": 90}

BACK = frozenset(("Q1", "Q2", "Q3", "Q4", "U1", "D1", "D2", "R2", "R3", "R4",
                  "R5", "R6", "R7", "R8", "R9", "R10", "R11", "R12", "C1", "C2",
                  "C3", "U104", "C111", "C113", "R108", "R109", "R110",
                  "R111", "R112", "SW102"))


def load_footprint(identifier):
    library, name = identifier.split(":")
    if library == "HojichaIntegrated":
        folder = OUTPUT / f"{library}.pretty"
    elif library == "Hojicha44":
        folder = Path(reference.PCB_DIR) / f"{library}.pretty"
    else:
        folder = Path(reference.STOCK_FP) / f"{library}.pretty"
    item = pcb.FootprintLoad(str(folder), name)
    if item is None:
        raise ValueError(identifier)
    item.SetFPID(pcb.LIB_ID(library, name))
    if library == "Hojicha44":
        for model in item.Models():
            model.m_Filename = model.m_Filename.replace(
                "${KIPRJMOD}/Hojicha44.3dshapes", "${KIPRJMOD}/../../kicad/Hojicha44.3dshapes")
    return item


def mechanical_placements(source, tag):
    positions = board_instances(source.read_text())
    fixed = {"ENC101": positions[f"ENC_{tag}1"], "J104": positions[f"J_{tag}1"]}
    fixed.update({f"SW{i+1}": positions[f"SW_{tag}{i:02d}"] for i in range(21)})
    fixed.update({f"D{i+101}": positions[f"D_{tag}{i:02d}"] for i in range(21)})
    return fixed


def seed_matrix_routes(board, source, tag):
    """Keep the switch-field routing outside the new controller placement."""
    pieces = split_top(source.read_text())
    assignments = {}
    for kind, block in pieces:
        if kind != "net":
            continue
        code, name = re.fullmatch(r'\(net (\d+) "([^"]*)"\)', block).groups()
        column_or_row = re.fullmatch(r"/((?:COL|ROW)\d+)_[LR]", name)
        diode = re.fullmatch(r"Net-\(D_[LR](\d+)-A\)", name)
        if column_or_row:
            assignments[code] = "/" + column_or_row[1]
        elif diode:
            assignments[code] = f"/K{int(diode[1]) + 1}_A"

    def switch_field(x, y):
        x = x if tag == "L" else 2 * reference.MIRROR_AXIS - x
        return x < 101.0 or y > 10.0

    def position(block, token):
        coordinates = re.search(rf"\({token} (-?[\d.]+) (-?[\d.]+)\)", block)
        return tuple(map(float, coordinates.groups()))

    def measurement(block, token):
        return pcb.FromMM(float(re.search(rf"\({token} ([\d.]+)\)", block)[1]))

    for kind, block in pieces:
        if kind not in ("segment", "via"):
            continue
        code = re.search(r"\(net (\d+)\)", block)[1]
        if code not in assignments:
            continue
        if kind == "segment":
            start, end = (position(block, token) for token in ("start", "end"))
            if not (switch_field(*start) and switch_field(*end)):
                continue
            item = pcb.PCB_TRACK(board)
            item.SetStart(point(*start))
            item.SetEnd(point(*end))
            item.SetWidth(measurement(block, "width"))
            original_layer = re.search(r'\(layer "([^"]+)"\)', block)[1]
            if original_layer == "In2.Cu":
                continue
            item.SetLayer({"F.Cu": pcb.F_Cu, "B.Cu": pcb.B_Cu, "In1.Cu": pcb.In2_Cu}[original_layer])
        else:
            where = position(block, "at")
            if not switch_field(*where):
                continue
            item = pcb.PCB_VIA(board)
            item.SetPosition(point(*where))
            item.SetWidth(measurement(block, "size"))
            item.SetDrill(measurement(block, "drill"))
            item.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        net = board.FindNet(assignments[code])
        if net is None:
            raise ValueError(f"Unknown matrix net {assignments[code]}")
        item.SetNet(net)
        board.Add(item)


def add_outline(board, tag):
    for start, end in reference.outline_segments(tag):
        edge = pcb.PCB_SHAPE(board)
        edge.SetShape(pcb.SHAPE_T_SEGMENT)
        edge.SetLayer(pcb.Edge_Cuts)
        edge.SetWidth(pcb.FromMM(.05))
        edge.SetStart(point(start[0], -start[1]))
        edge.SetEnd(point(end[0], -end[1]))
        board.Add(edge)


def add_ground_plane(board, tag):
    edges = {}
    for start, end in reference.outline_segments(tag):
        edges.setdefault(start, set()).add(end)
        edges.setdefault(end, set()).add(start)
    if any(len(neighbours) != 2 for neighbours in edges.values()):
        raise ValueError("Carrier perimeter must be a single closed loop")
    origin = min(edges)
    path = [origin]
    previous = None
    while True:
        current = path[-1]
        following = min(edges[current] - {previous})
        if following == origin:
            break
        path.append(following)
        previous = current
    if len(path) != len(edges):
        raise ValueError("Carrier perimeter contains multiple loops")
    zone = pcb.ZONE(board)
    zone.SetLayer(pcb.In1_Cu)
    zone.SetNet(board.FindNet("/GND"))
    zone.SetZoneName("Continuous ground reference")
    zone.SetLocalClearance(pcb.FromMM(.2))
    zone.SetMinThickness(pcb.FromMM(.18))
    zone.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    area = zone.Outline()
    area.NewOutline()
    for x, y in path:
        area.Append(point(x, -y))
    board.Add(zone)


STACKUP = """(stackup
            (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
            (layer "F.Cu" (type "copper") (thickness 0.035))
            (layer "dielectric 1" (type "prepreg") (thickness 0.12) (material "FR4") (epsilon_r 4.1))
            (layer "In1.Cu" (type "copper") (thickness 0.035))
            (layer "dielectric 2" (type "core") (thickness 0.70) (material "FR4") (epsilon_r 4.1))
            (layer "In2.Cu" (type "copper") (thickness 0.035))
            (layer "dielectric 3" (type "prepreg") (thickness 0.12) (material "FR4") (epsilon_r 4.1))
            (layer "B.Cu" (type "copper") (thickness 0.035))
            (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
            (copper_finish "ENIG")
        )"""


def add_antenna_keepout(board, tag):
    # Package clearance plus an uninterrupted RF window to the free edge.
    zone = pcb.ZONE(board)
    layers = pcb.LSET()
    for layer in (pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.B_Cu):
        layers.AddLayer(layer)
    zone.SetLayerSet(layers)
    zone.SetIsRuleArea(True)
    zone.SetDoNotAllowZoneFills(True)
    zone.SetDoNotAllowTracks(True)
    zone.SetDoNotAllowVias(True)
    zone.SetDoNotAllowPads(True)
    zone.SetZoneName("Raytac antenna to board edge")
    area = zone.Outline()
    area.NewOutline()
    for x, y in ((124.3, 15.85), (132, 15.85), (132, 28.75), (124.3, 28.75)):
        area.Append(point(x if tag == "L" else 2 * reference.MIRROR_AXIS - x, -y))
    board.Add(zone)


def place(item, ref, fixed, tag):
    if ref in fixed:
        x, y, angle = fixed[ref]
        item.SetPosition(point(x, y))
        if ref.startswith("D"):
            item.SetLayerAndFlip(pcb.B_Cu)
        item.SetOrientationDegrees(angle)
        return
    x, y, left_angle, right_angle = PLACEMENT[ref]
    if tag == "R":
        if ref in PMIC_GROUP:
            x += 2 * (reference.MIRROR_AXIS - PLACEMENT["U102"][0])
        else:
            x = 2 * reference.MIRROR_AXIS - x
        x, y = RIGHT_OVERRIDES.get(ref, (x, y))
        right_angle = RIGHT_ROTATIONS.get(ref, right_angle)
    item.SetPosition(point(x, -y))
    if ref in BACK:
        item.SetLayerAndFlip(pcb.B_Cu)
    item.SetOrientationDegrees(left_angle if tag == "L" else right_angle)


def locked_trace(board, net, layer, width, locations):
    for a, b in zip(locations, locations[1:]):
        track = pcb.PCB_TRACK(board)
        track.SetStart(a)
        track.SetEnd(b)
        track.SetLayer(layer)
        track.SetWidth(pcb.FromMM(width))
        track.SetNet(board.FindNet(net))
        track.SetLocked(True)
        board.Add(track)


def locked_via(board, net, location):
    via = pcb.PCB_VIA(board)
    via.SetPosition(location)
    via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
    via.SetWidth(pcb.FromMM(.50))
    via.SetDrill(pcb.FromMM(.30))
    via.SetNet(board.FindNet(net))
    via.SetLocked(True)
    board.Add(via)


def route_buck_power(board):
    """Keep the switch node and the high di/dt input on the component layer."""
    pmic = board.FindFootprintByReference("U102")
    inductor = board.FindFootprintByReference("L101")
    capacitor = board.FindFootprintByReference("C108")
    start = pmic.FindPadByNumber("3").GetPosition()
    end = inductor.FindPadByNumber("1").GetPosition()
    elbow = pcb.VECTOR2I(start.x, end.y - abs(start.x - end.x))
    locked_trace(board, "/BUCK_SW", pcb.F_Cu, .25, (start, elbow, end))

    buck = pmic.FindPadByNumber("4").GetPosition()
    sys = pmic.FindPadByNumber("20").GetPosition()
    bypass = capacitor.FindPadByNumber("1").GetPosition()
    cap_y = pcb.FromMM(-32.55)
    down_leg = pcb.FromMM(.20)
    bend = bypass.y - cap_y
    bypass_via = pcb.VECTOR2I(bypass.x + down_leg - bend, cap_y + down_leg)
    buck_bend_x = buck.x + pcb.FromMM(.19)
    locked_trace(board, "/VSYS", pcb.F_Cu, .25, (
        buck, pcb.VECTOR2I(buck.x, cap_y - pcb.FromMM(.19)),
        pcb.VECTOR2I(buck_bend_x, cap_y), pcb.VECTOR2I(bypass.x - bend, cap_y),
        bypass_via, bypass,
    ))
    sys_via = pcb.VECTOR2I(sys.x, sys.y - pcb.FromMM(1.5))
    locked_trace(board, "/VSYS", pcb.F_Cu, .25, (sys, sys_via))
    locked_via(board, "/VSYS", sys_via)
    locked_via(board, "/VSYS", bypass_via)
    bend_y = bypass_via.y - abs(bypass_via.x - sys_via.x)
    locked_trace(board, "/VSYS", pcb.In2_Cu, .35, (
        sys_via, pcb.VECTOR2I(sys_via.x, bend_y), bypass_via,
    ))


def escape_pmic_pins(board):
    pmic = board.FindFootprintByReference("U102")
    for pin, net, distance in (("14", "/SCL", .90), ("15", "/SHPHLD", 1.45)):
        start = pmic.FindPadByNumber(pin).GetPosition()
        end = pcb.VECTOR2I(start.x + pcb.FromMM(distance), start.y)
        locked_trace(board, net, pcb.F_Cu, .15, (start, end))
        locked_via(board, net, end)

    start = pmic.FindPadByNumber("19").GetPosition()
    bend = pcb.VECTOR2I(start.x, start.y - pcb.FromMM(.61))
    end = pcb.VECTOR2I(bend.x + pcb.FromMM(.55), bend.y - pcb.FromMM(.55))
    locked_trace(board, "/VBAT", pcb.F_Cu, .19, (start, bend, end))
    locked_via(board, "/VBAT", end)


def populate(board, fixed, schematic, xml, tag):
    root_uuid = re.search(r'\(uuid "([^"]+)"\)', schematic.read_text())[1]
    nets = {}
    terminals = {}
    for net in xml.findall("./nets/net"):
        name = net.get("name")
        info = board.FindNet(name)
        if not info:
            info = pcb.NETINFO_ITEM(board, name)
            board.Add(info)
        nets[name] = info
        for node in net.findall("./node"):
            terminals[node.get("ref"), node.get("pin")] = name

    found = set()
    for component in xml.findall("./components/comp"):
        ref = component.get("ref")
        item = load_footprint(component.findtext("footprint"))
        board.Add(item)
        place(item, ref, fixed, tag)
        item.SetReference(ref)
        item.SetValue(component.findtext("value"))
        if ref in ("J103", "NT101"):
            item.SetAttributes(item.GetAttributes() & ~pcb.FP_EXCLUDE_FROM_BOM)
        item.Reference().SetLayer(pcb.F_Fab if not item.IsFlipped() else pcb.B_Fab)
        item.Value().SetVisible(False)
        mpn = pcb.PCB_FIELD(item, pcb.FIELD_T_USER, "MPN")
        mpn.SetText(component.findtext("fields/field[@name='MPN']"))
        mpn.SetVisible(False)
        item.Add(mpn)
        origin(item, component, root_uuid)
        for pad in item.Pads():
            terminal = ref, pad.GetNumber()
            if terminal in terminals:
                pad.SetNet(nets[terminals[terminal]])
                found.add(terminal)
            else:
                pad.SetNetCode(0)
    if found != terminals.keys():
        raise ValueError(f"{tag}: missing pad assignments {terminals.keys()-found}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("freerouting", type=Path)
    parser.add_argument("side", choices=("Left", "Right"))
    parser.add_argument("--placed-only", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    tag = args.side[0]
    stem = f"Hojicha44-{args.side}-Integrated"
    schematic = OUTPUT / f"{stem}.kicad_sch"
    source = Path(reference.PCB_DIR) / f"Hojicha44-{args.side}.kicad_pcb"
    with tempfile.TemporaryDirectory(prefix="hojicha-carrier-") as directory:
        scratch = Path(directory)
        netlist = scratch / "carrier.xml"
        subprocess.run([reference.KICAD_CLI, "sch", "export", "netlist", "--format", "kicadxml",
                        "-o", str(netlist), str(schematic)], check=True)
        board = pcb.BOARD()
        board.SetCopperLayerCount(4)
        settings = board.GetDesignSettings()
        settings.SetBoardThickness(pcb.FromMM(1.10))
        title = board.GetTitleBlock()
        title.SetTitle(stem)
        title.SetComment(0, "Engineering evaluation. Fabrication and live battery holds apply.")
        title.SetComment(2, "frame: storage-yneg")
        fixed = mechanical_placements(source, tag)
        add_outline(board, tag)
        add_antenna_keepout(board, tag)
        populate(board, fixed, schematic, ET.parse(netlist), tag)
        add_ground_plane(board, tag)
        seed_matrix_routes(board, source, tag)
        route_buck_power(board)
        escape_pmic_pins(board)
        result = args.output or OUTPUT / f"{stem}.kicad_pcb"
        board.SetFileName(str(result))
        if not args.placed_only:
            design, session = scratch / "carrier.dsn", scratch / "carrier.ses"
            if not pcb.ExportSpecctraDSN(board, str(design)):
                raise RuntimeError("Specctra export failed")
            rules = design.read_text().replace("(width 200)", "(width 150)").replace(
                "(clearance 200)", "(clearance 150)").replace("600:300_um", "500:300_um")
            via = rules.index('(padstack "Via[0-3]_500:300_um"')
            rules = rules[:via] + rules[via:].replace(" 600)", " 500)")
            rules = rules.replace("(layer In1.Cu\n      (type signal)", "(layer In1.Cu\n      (type power)")
            design.write_text(rules)
            subprocess.run([str(args.freerouting.resolve()), "-de", str(design), "-do",
                            str(session), "--router.autorouter.max_passes=19", "--router.max_threads=1",
                            "--router.autorouter.via_in_pad=false",
                            "--router.fanout.enabled=false",
                            "--router.optimizer.enabled=false"], check=True)
            if not pcb.ImportSpecctraSES(board, str(session)):
                raise RuntimeError("Specctra session import failed")
        if not pcb.SaveBoard(str(result), board, True) or not result.is_file():
            raise RuntimeError(f"Unable to save {result}")
        result.write_text(result.read_text().replace("(setup\n", "(setup\n\t\t" + STACKUP + "\n", 1))


if __name__ == "__main__":
    main()
