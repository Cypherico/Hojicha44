#!/usr/bin/env python3
"""Build both integrated schematic and PCB sources from design.py and the key geometry."""
import argparse
import json
from dataclasses import replace
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
PCB = HERE.parent
sys.path.insert(0, str(PCB / "generators"))

import audit_silk as audit
import gen_pcb as carrier
import gen_schematic as schgen

from design import PARTS, RADIO_EXCLUSIONS, REVISION
from specctra import export_dsn, import_ses, outline, translate
from placement import courtyard, place_near

# C12 is placed against the two per-hand PMIC routes. Coordinates are
# native KiCad millimetres, with capacitor pad 1 on the left.
VDDIO_BYPASS = {"Left": (126.50, -36.40), "Right": (209.89, -38.20)}
# C13 is under Q2 to reuse its drain via and limit snubber loop length.
GUARD_SNUBBER = {"Left": (128.00, -13.475), "Right": (211.50, -13.475)}
VBAT_RESERVOIR = {"Left": (129.00, -48.0), "Right": (212.50, -48.0)}
GUARD_DAMPER = {"Left": (129.65, -28.70, 90), "Right": (215.65, -29.20, 0)}

LAYERS = ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
SEED = PCB / "kicad"
FOOTPRINT_LIBRARY = HERE / "footprints" / "Integrated.pretty"
STACKUP = json.loads((HERE / "stackup.json").read_text())


def footprint_id(ident, ref=""):
    name = ident.split(":", 1)[1]
    if ref.startswith(("SW_L", "SW_R")) and ref[-2:] in {"18", "19", "20"}:
        name += f"_Thumb{ref[-2:]}_{ref[3]}"
    return f"Integrated:{name}"


def footprint(ident):
    return (FOOTPRINT_LIBRARY / (footprint_id(ident).split(":")[1] + ".kicad_mod")).read_text()


def instance_id(block, ref):
    return re.sub(r'\(footprint "([^"]+)"',
                  lambda match: f'(footprint "{footprint_id(match[1], ref)}"', block, count=1)


def parts_for(half):
    tag = half[0]
    def adapted(part):
        prefix, number = re.fullmatch(r"(\D+)(\d+)", part.ref).groups()
        ref = f"{prefix}_{tag}{number}"
        if half == "Left" and part.ref == "U2":
            # The board edge crowds the PMIC's right-hand rail pads.
            return replace(part, ref=ref, offset=(8.0, -11.5))
        if half == "Left" and part.ref == "DS2":
            # Use the available copper corridor on the inner side of the switch.
            return replace(part, ref=ref, offset=(6.0, 16.25), angle=180)
        if half == "Left" and part.ref == "C11":
            return replace(part, ref=ref, offset=(6.0, 18.0), angle=180)
        if part.ref == "DS3":
            offset, angle = ((-6.5, -12.25), 90) if half == "Left" else ((-7.0, -8.0), 180)
            return replace(part, ref=ref, offset=offset, angle=angle)
        return replace(part, ref=ref)

    return [adapted(part) for part in PARTS]


def package_pins(part):
    return list(dict.fromkeys(re.findall(r'\(pad "([^"]+)"', footprint(part.footprint))))


def labels(part, name):
    pin_map = part.names or part.pins
    pad_numbers = package_pins(part)
    known = {str(pin) for pin in part.pins}
    if known - set(pad_numbers):
        raise ValueError(f"{part.ref}: absent pads {known - set(pad_numbers)}")
    if not (not (set(pad_numbers) - known) or name == "Radio"):
        raise ValueError(part)
    # Lay out pins in two columns with one grid cell between labels.
    half = (len(pad_numbers) + 1) // 2
    edge = 15.24 if len(pad_numbers) > 4 else 7.62
    top = round((half - 1) * 1.27, 2)
    body = [
        f'(symbol "Integrated:{name}"',
        schgen.prop("Reference", part.ref.split("_")[0], 0, top + 5.08),
        schgen.prop("Value", part.mpn, 0, -top - 5.08),
        schgen.prop("Footprint", footprint_id(part.footprint), 0, 0, hide=True),
        f'(symbol "{name}_0_1"',
        schgen.rect(-edge, top + 2.54, edge, -top - 2.54),
        ")",
        f'(symbol "{name}_1_1"',
    ]
    pin_types = {
        "Radio": {28: "power_in", 30: "power_in", 32: "power_in"},
        "Power": {1: "power_out", 20: "power_out", 22: "power_out"},
    }.get(name, {})
    for i, pin in enumerate(pad_numbers):
        side = -1 if i < half else 1
        key = int(pin) if pin.isdigit() else pin
        label = pin_map.get(key) or str(pin)
        body.append(schgen.pin_def(pin, label, side * (edge + 2.54),
                                  round(top - i % half * 2.54, 2),
                                  0 if side == -1 else 180,
                                  pin_types.get(key, "passive")))
    return "\n".join(body + [")", ")"])


def connect(s, symbol, at, nets):
    for pin, offset in s.offs[symbol].items():
        x, y = s.tip(symbol, *at, pin)
        name = nets.get(pin)
        if name:
            end = x - 7.62 if offset[0] < 0 else x + 7.62
            s.wire(x, y, end, y)
            s.label(name, end, y)
        else:
            s.no_connect(x, y)


def schematic(half, directory, parts):
    tag = half[0]
    name = f"Hojicha44-Integrated-{half}"
    s = schgen.Sch(name)
    schgen.REV = REVISION
    stock_lib, stock_pins, stock_offsets = schgen.load_lib()
    for symbol in ("SW_Push", "1N4001", "RotaryEncoder_Switch", "SW_SPDT"):
        s.lib[symbol] = stock_lib[symbol]
        s.pins[symbol] = stock_pins[symbol]
        s.offs[symbol] = stock_offsets[symbol]
    for symbol in ("Fiducial", "MountingHole"):
        s.lib[symbol] = schgen.get_symbol("Mechanical.kicad_sym", symbol).replace(
            f'(symbol "{symbol}"', f'(symbol "Mechanical:{symbol}"', 1)
        s.pins[symbol] = []
        schgen.LIB_IDS[symbol] = f"Mechanical:{symbol}"
    library = []
    idents = {"U1": "Radio", "U2": "Power", "U3": "Guard"}
    for part in parts:
        prefix, number = re.fullmatch(r"([^_]+)_[LR](\d+)", part.ref).groups()
        alias = idents.get(prefix + number, prefix + number)
        block = labels(part, alias)
        library.append(block.replace("Integrated:", "", 1))
        s.lib[alias] = block
        s.pins[alias] = schgen.pin_numbers(block)
        s.offs[alias] = schgen.pin_offsets(block)
        schgen.LIB_IDS[alias] = f"Integrated:{alias}"

    # Logical 4 x 6 cell array. Named columns and rows replace the rails.
    for i in range(21):
        row, col = divmod(i, 6)
        x, y = round(35.56 + col * 57.15, 2), round(170.18 + row * 22.86, 2)
        sw, diode = f"SW_{tag}{i:02d}", f"D_{tag}{i:02d}"
        s.place("SW_Push", sw, f"K{i:02d}", footprint_id(":".join(carrier.FP_SRC["SW"]), sw),
                x, y, mpn="CPG135001S30")
        s.place("1N4001", diode, "1N4148W", footprint_id(":".join(carrier.FP_SRC["DIODE"])),
                x + 15.24, y, mpn="1N4148W-7-F")
        connect(s, "SW_Push", (x, y), {"1": f"COL{col}", "2": f"KEY{i:02d}"})
        connect(s, "1N4001", (x + 15.24, y), {"1": f"ROW{row}", "2": f"KEY{i:02d}"})
    for sym, ident, value, kind, at, nets in (
        ("RotaryEncoder_Switch", f"ENC_{tag}1", "E33-VT6C2-M45T", "ENC", (304.8, 260.35),
         {"A": "ENC_A", "B": "ENC_B", "C": "GND", "S1": "ENC_SW", "S2": "GND"}),
        ("SW_SPDT", f"SW_{tag}PWR1", "PWR_SW", "PWR", (210.82, 119.38),
         {"1": "PACK_FUSED", "2": "BAT_ON"}),
    ):
        s.place(sym, ident, value, footprint_id(":".join(carrier.FP_SRC[kind])), *at,
                mpn="450301014042" if kind == "PWR" else value)
        connect(s, sym, at, nets)
    seed = SEED / f"Hojicha44-{half}.kicad_pcb"
    mechanical = [block for ref, _, _, _, block in audit.footprints(seed)
                  if ref.startswith((f"FID_{tag}", f"MT_{tag}"))]
    for i, block in enumerate(mechanical):
        ref = re.search(r'\(property "Reference" "([^"]+)"', block)[1]
        value = re.search(r'\(property "Value" "([^"]+)"', block)[1]
        foot = re.match(r'\(footprint "([^"]+)"', block)[1]
        s.place("Fiducial" if ref.startswith("FID") else "MountingHole", ref, value, footprint_id(foot),
                368.30 + 25.40 * i, 157.48)
        s.body[-1] = s.body[-1].replace("(in_bom yes)", "(in_bom no)")

    # Place the wide modules across the top, passives and service pads below.
    for i, part in enumerate(parts):
        prefix, number = re.fullmatch(r"([^_]+)_[LR](\d+)", part.ref).groups()
        ident = prefix + number
        alias = idents.get(ident, ident)
        if i < 4:
            at = ((60.96, 132.08, 213.36, 269.24)[i], 63.50)
        elif i < 6:
            at = (325.12 + (i - 4) * 62.23, 46.99)
        else:
            at = (24.13 + 48.26 * ((i - 6) % 11), 289.56 + 30.48 * ((i - 6) // 11))
        s.place(alias, part.ref, part.mpn, footprint_id(part.footprint), *at, mpn=part.mpn)
        if prefix == "TP":
            s.body[-1] = s.body[-1].replace("(in_bom yes)", "(in_bom no)")
        connect(s, alias, at, {str(p): n for p, n in part.pins.items()})

    path = directory / (name + ".kicad_sch")
    path.write_text(schgen.render(s))
    (directory / "Integrated.kicad_sym").write_text(
        '(kicad_symbol_lib (version 20250114) (generator "hojicha44")\n'
        + "\n".join(library) + "\n)\n")
    (directory / "sym-lib-table").write_text(
        '(sym_lib_table (version 7) (lib (name "Integrated")(type "KiCad")'
        '(uri "${KIPRJMOD}/Integrated.kicad_sym")(options "")(descr "")))\n')
    (directory / "fp-lib-table").write_text(
        '(fp_lib_table (version 7) (lib (name "Integrated")(type "KiCad")'
        '(uri "${KIPRJMOD}/Integrated.pretty")(options "")(descr "Integrated carrier land patterns")))\n')
    # Use the exact legacy geometry settings and the new PCB's dense
    # native footprint rules. The USB footprint's locator-to-copper
    # spacing is 0.194 mm from the GCT land pattern.
    project = json.loads((SEED / f"Hojicha44-{half}.kicad_pro").read_text())
    project["meta"]["filename"] = name + ".kicad_pro"
    rules = project["board"]["design_settings"]["rules"]
    rules.update(min_clearance=0.125, min_hole_clearance=0.15,
                 min_track_width=0.15,
                 min_through_hole_diameter=0.25, min_via_diameter=0.56,
                 min_copper_edge_clearance=0.20)
    default = project["net_settings"]["classes"][0]
    default.update(clearance=0.125, track_width=0.15, via_diameter=0.56, via_drill=0.25)
    project["net_settings"]["netclass_patterns"] = []
    (directory / (name + ".kicad_pro")).write_text(json.dumps(project, indent=2) + "\n")

    # Export independently with KiCad, using real symbol/pin semantics.
    net = directory / (name + ".net")
    subprocess.run([carrier.KICAD_CLI, "sch", "export", "netlist", "--format",
                    "kicadsexpr", "-o", str(net), str(path)], check=True)
    xml = directory / (name + ".xml")
    subprocess.run([carrier.KICAD_CLI, "sch", "export", "netlist", "--format",
                    "kicadxml", "-o", str(xml), str(path)], check=True)
    return name, ET.parse(xml)


def with_nets(footprint_text, nets):
    children = audit.split_top(footprint_text)
    for kw, pad in children:
        if kw != "pad":
            continue
        number = re.match(r'\(pad "([^"]*)"', pad)[1]
        if not number:
            continue
        update = re.sub(r'\(net \d+ "(?:[^"\\]|\\.)*"\)', "", pad)
        if number in nets:
            code, name = nets[number]
            update = update[:-1].rstrip() + f'\n\t\t(net {code} "{name}")\n\t)'
        footprint_text = footprint_text.replace(pad, update, 1)
    return footprint_text


def matrix_copper(seed, nodes, tag, trunk_anchor):
    """Keep local switch traces and the matrix trunks outside the new power bay."""
    old_to_new = {}
    for code, number in re.findall(rf'^\s*\(net (\d+) "Net-\(D_{tag}(\d{{2}})-A\)"\)$', seed, re.M):
        old_to_new[code] = nodes[f"D_{tag}{number}"]["2"][0]
    if not (len(old_to_new) == 21):
        raise ValueError('Legacy matrix mapping must contain all 21 switches')
    local = set(old_to_new)
    new_nets = {name: code for pins in nodes.values() for code, name in pins.values()}
    if trunk_anchor:
        for code, name in re.findall(rf'^\s*\(net (\d+) "(/(?:ROW|COL)\d)_{tag}"\)$', seed, re.M):
            old_to_new[code] = new_nets[name]
    x, y = trunk_anchor or (0, 0)
    # 180-degree enclosure symmetry does not mirror the handed SMT layouts.
    # Keep a larger rectangle on both ends than the component courtyards.
    bay = (x - 20, y - 26, x + 26, y + 33)
    for kind, item in audit.split_top(seed):
        if kind in {"segment", "via"}:
            net = re.search(r"\(net (\d+)\)", item)
            if net and net[1] in old_to_new:
                if net[1] not in local:
                    points = [(float(px), float(py)) for px, py in re.findall(
                        r"\((?:at|start|end) ([-.\d]+) ([-.\d]+)\)", item)]
                    xs, ys = zip(*points)
                    if min(xs) < bay[2] and max(xs) > bay[0] and min(ys) < bay[3] and max(ys) > bay[1]:
                        continue
                yield item[:net.start(1)] + old_to_new[net[1]] + item[net.end(1):]


def match_symbol(block, components, ref):
    comp = components[ref]
    value = comp.findtext("value")
    block = re.sub(r'\(property "Value" "[^"]*"', f'(property "Value" "{value}"', block, count=1)
    mpn = comp.findtext("./fields/field[@name='MPN']")
    identity = f'\n\t(path "/{comp.findtext("tstamps")}")\n'
    if mpn is not None:
        identity += f'\t(property "MPN" "{mpn}" (at 0 0 0) (layer "F.Fab") (hide yes) (effects (font (size 1 1))))\n'
    return block.rstrip()[:-1] + identity + ")"


def board(half, directory, name, xml, parts, session, router_seed, reuse_trunks):
    tag = half[0]
    seed = SEED / f"Hojicha44-{half}.kicad_pcb"
    original = seed.read_text()
    head = original.split('(net 0 "")')[0] + '(net 0 "")\n'
    head = re.sub(r'\(rev "[^"]*"\)', f'(rev "{REVISION}")', head, count=1)
    head = re.sub(r'\(comment 2 "[^"]*"\)', '(comment 2 "Integrated engineering candidate. Fabrication hold.")', head)
    start, end = head.index("(stackup"), head.index("(pad_to_mask_clearance")
    layers = []
    for layer in STACKUP["layers"]:
        props = [f'(type "{layer["type"]}")', f'(thickness {layer["mm"]})']
        if "er" in layer:
            props += [f'(material "{layer["material"]}")', f'(epsilon_r {layer["er"]})',
                      f'(loss_tangent {layer["loss_tangent"]})']
        layers.append(f'(layer "{layer["name"]}" {" ".join(props)})')
    head = head[:start] + "(stackup\n" + "\n".join(layers) + '\n(copper_finish "ENIG"))\n' + head[end:]
    by_ref = {}
    components = {comp.get("ref"): comp for comp in xml.findall("./components/comp")}
    for net in xml.findall("./nets/net"):
        code, netname = net.get("code"), net.get("name")
        head += f'\t(net {code} "{netname}")\n'
        for node in net.findall("node"):
            by_ref.setdefault(node.get("ref"), {})[node.get("pin")] = (code, netname)

    retained = re.compile(rf"(?:SW_{tag}(?:\d{{2}}|PWR1)|D_{tag}\d{{2}}|ENC_{tag}1|FID_{tag}[123]|MT_{tag}[12])$")
    kept = [(ref, x, y, rot, block) for ref, x, y, rot, block in audit.footprints(seed)
            if retained.fullmatch(ref) and ref != f"FID_{tag}2"]
    blocks = [match_symbol(with_nets(instance_id(block, ref), by_ref.get(ref, {})), components, ref)
              for ref, _, _, _, block in kept]
    occupied = [area for _, x, y, rot, block in kept if (area := courtyard(block, x, y, rot))]
    loops = carrier.outline_loops(tag)

    def inside(x, y):
        return carrier.inside_outline(loops, x, -y)

    fixed = {f"U_{tag}1", f"J_{tag}1"}
    sorted_parts = sorted(parts, key=lambda p: (
        0 if p.ref in fixed else (1 if p.ref[0] in {"U", "J", "Q"} else 2),
        5 if p.ref == f"C_{tag}11" else 4 if p.ref == f"DS_{tag}3" else 3 if p.ref.startswith("TP") else 0))

    mx, my, _ = carrier.load_points()["mcu" if tag == "L" else "mirror_mcu"]
    for part in sorted_parts:
        src = footprint(part.footprint)
        dx, dy = part.offset
        # Left/right circuits use the same handed SMT cells for assembly.
        if tag == "R" and part.ref == f"J_{tag}2":
            dx -= 10
        target = mx + dx, -my + dy
        if part.ref == f"C_{tag}12":
            x, y = VDDIO_BYPASS[half]
        elif part.ref == f"C_{tag}13":
            x, y = GUARD_SNUBBER[half]
        elif part.ref == f"R_{tag}12":
            x, y, angle = GUARD_DAMPER[half]
            part = replace(part, angle=angle)
        elif part.ref == f"C_{tag}2":
            x, y = VBAT_RESERVOIR[half]
            # Preserve the other placements that use the original top-side
            # courtyard as a reservation while reusing the routed session.
            occupied.append(courtyard(footprint("Capacitor_SMD:C_0603_1608Metric"), x, y, part.angle))
        elif part.ref in fixed:
            x, y = target
            occupied.append(courtyard(src, x, y, part.angle))
        else:
            x, y = place_near(part.ref, src, target, part.angle, occupied, inside, search=12)
        placed = carrier.embed(src, footprint_id(part.footprint), part.ref, part.mpn, x, y,
                               part.angle, {})
        if part.angle:
            for kind, block in audit.split_top(placed):
                if kind == "pad":
                    adjusted = re.sub(r'(\(at [-\d.]+ [-\d.]+)(?: ([-\d.]+))?\)',
                                      lambda m: f"{m[1]} {(float(m[2] or 0) + part.angle) % 360:g})",
                                      block, count=1)
                    placed = placed.replace(block, adjusted, 1)
        if part.ref == f"U_{tag}1":
            for left, top, right, bottom in RADIO_EXCLUSIONS:
                coords = [translate(x, y, part.angle, u, v)
                          for u, v in ((left, top), (right, top), (right, bottom), (left, bottom))]
                vertices = " ".join(f"(xy {u:.3f} {v:.3f})" for u, v in coords)
                blocks.append(f'''(zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu")
                  (hatch edge 0.5) (keepout (tracks not_allowed) (vias not_allowed)
                  (pads not_allowed) (copperpour not_allowed) (footprints allowed))
                  (polygon (pts {vertices})))''')
                xs, ys = zip(*coords)
                occupied.append((min(xs), min(ys), max(xs), max(ys)))
        blocks.append(match_symbol(with_nets(placed, by_ref.get(part.ref, {})), components, part.ref))

    fid_id = ":".join(carrier.FP_SRC["FID"])
    fid = footprint(fid_id)
    fx, fy = place_near(f"FID_{tag}2", fid, (mx - 42 if tag == "L" else mx + 42, -my - 15), 0,
                        occupied, inside, search=14)
    blocks.append(match_symbol(carrier.embed(fid, footprint_id(fid_id), f"FID_{tag}2", "FIDUCIAL", fx, fy, 0, {}),
                               components, f"FID_{tag}2"))

    # Match the molded shell and existing plate perimeter.
    edges = [block for kind, block in audit.split_top(original)
             if kind == "gr_line" and '(layer "Edge.Cuts")' in block]
    outfile = directory / (name + ".kicad_pcb")
    fixed_copper = list(matrix_copper(original, by_ref, tag, (mx, -my) if reuse_trunks else None))
    board_text = head + "\n".join(edges + blocks + fixed_copper) + "\n)\n"
    dsn = directory / (name + ".dsn")
    route_start = import_ses(router_seed, board_text) if router_seed else board_text
    export_dsn(dsn, route_start, fixed_count=len(fixed_copper))
    if session:
        board_text = import_ses(session, board_text)
        board_text = add_vddio_bypass(board_text, half, by_ref)
        board_text = add_guard_snubber(board_text, half, by_ref)
        board_text = add_vbat_reservoir(board_text, half, by_ref)
        board_text = add_guard_damper(board_text, half, by_ref)
    perimeter = " ".join(f"(xy {x} {y})" for x, y in outline(audit.split_top(board_text)))
    ground = next(net.get("code") for net in xml.findall("./nets/net") if net.get("name") == "/GND")
    zone = f'''(zone (net {ground}) (net_name "/GND") (layer "In1.Cu")
      (hatch edge 0.5) (connect_pads (clearance 0.15)) (min_thickness 0.15)
      (fill yes (thermal_gap 0.20) (thermal_bridge_width 0.25))
      (polygon (pts {perimeter})))'''
    board_text = board_text.rstrip()[:-1] + zone + "\n)\n"
    outfile.write_text(board_text)
    print(f"{half}: {len(components)} footprints, {len(by_ref)} electrical references at {outfile}")


def add_vddio_bypass(board, half, by_ref):
    half_tag = half[0]
    x, y = VDDIO_BYPASS[half]
    vdd, gnd = (by_ref[f"C_{half_tag}12"][pin][0] for pin in ("1", "2"))
    pad_vdd, pad_gnd = (x - .775, y), (x + .775, y)
    # Left acquires VDD on its trace from the buck output to the pulls.
    # Right branches from the existing VDD through via near the PMIC.
    tap = (125.725, -37.50) if half == "Left" else (209.114, -39.166)
    ground = (127.14, -36.80) if half == "Left" else (212.20, -38.80)
    vias = [(ground, gnd)]
    if half == "Left":
        vias.append((tap, vdd))
    objects = [f'(via (at {point[0]} {point[1]}) (size 0.56) (drill 0.25) '
               f'(layers "F.Cu" "B.Cu") (net {net}))' for point, net in vias]

    def trace(a, b, net):
        if a != b:
            objects.append(f'(segment (start {a[0]:.3f} {a[1]:.3f}) (end {b[0]:.3f} {b[1]:.3f}) '
                           f'(width 0.20) (layer "B.Cu") (net {net}))')

    trace(tap, pad_vdd, vdd)
    trace(pad_gnd, ground, gnd)
    return board.rstrip()[:-1] + "\n".join(objects) + "\n)\n"


def add_guard_snubber(board, half, by_ref):
    x, y = GUARD_SNUBBER[half]
    guarded, sources = (by_ref[f"C_{half[0]}13"][pin][0] for pin in ("1", "2"))
    # Tap the FET lands directly to eliminate the top-side source spur.
    drain_via = (x - .938, -13.0)
    source_via = (x + .938, -13.95)
    records = [f'(via (at {source_via[0]} {source_via[1]}) (size 0.56) (drill 0.25) '
               f'(layers "F.Cu" "B.Cu") (net {sources}))']
    for start, end, net in (
        (drain_via, (x - .775, y), guarded),
        (source_via, (x + .775, y), sources),
    ):
        records.append(f'(segment (start {start[0]:.3f} {start[1]:.3f}) (end {end[0]:.3f} {end[1]:.3f}) '
                       f'(width 0.25) (layer "B.Cu") (net {net}))')
    return board.rstrip()[:-1] + "\n".join(records) + "\n)\n"


def add_vbat_reservoir(board, half, by_ref):
    # Use the original VBAT pin escape and top ground branch. Keep the
    # taller hold-up capacitor below the plate in its existing XY pocket.
    if half == "Left":
        vbat_via, ground_via = (128.225, -47.307), (129.775, -48.0)
    else:
        vbat_via, ground_via = (211.652, -48.073), (213.46, -48.0)
    vbat, gnd = (by_ref[f"C_{half[0]}2"][pin][0] for pin in ("1", "2"))
    x, y = VBAT_RESERVOIR[half]
    # Remove the old top capacitor stub, which now ends in bare copper.
    old_pad = x - .775, y
    stub = [block for kind, block in audit.split_top(board) if kind == "segment"
            and '(layer "F.Cu")' in block and f'(net {vbat})' in block and
            {tuple(map(float, xy)) for xy in re.findall(
                r"\((?:start|end) ([-.\d]+) ([-.\d]+)\)", block)} == {old_pad, vbat_via}]
    if len(stub) != 1:
        raise ValueError(f"{half}: old VBAT capacitor trace does not match the routed session")
    board = board.replace(stub[0], "", 1)
    records = [f'(via (at {ground_via[0]} {ground_via[1]}) (size 0.56) (drill 0.25) '
               f'(layers "F.Cu" "B.Cu") (net {gnd}))']
    for start, end, net in (
        (vbat_via, (x - .775, y), vbat),
        (ground_via, (x + .775, y), gnd),
    ):
        records.append(f'(segment (start {start[0]:.3f} {start[1]:.3f}) (end {end[0]:.3f} {end[1]:.3f}) '
                       f'(width 0.25) (layer "B.Cu") (net {net}))')
    return board.rstrip()[:-1] + "\n".join(records) + "\n)\n"


def add_guard_damper(board, half, by_ref):
    # Release the old top connection between F1 and the PACK_FUSED via.
    # The relocated circuit uses the same outgoing route to the switch.
    fuse_out, pack_fused = (by_ref[f"R_{half[0]}12"][pin][0] for pin in ("1", "2"))
    stubs = [block for kind, block in audit.split_top(board)
             if kind == "segment" and '(layer "F.Cu")' in block and f'(net {pack_fused})' in block]
    if len(stubs) != (5 if half == "Left" else 3):
        raise ValueError(f"{half}: old fuse connection does not match the routed session")
    for stub in stubs:
        board = board.replace(stub, "", 1)
    if half == "Left":
        fuse, switch = (129.8, -26.6), (129.1, -29.8)
        obsolete_via, = (block for kind, block in audit.split_top(board)
                         if kind == "via" and "(at 129.100000 -29.800000)" in block
                         and f"(net {pack_fused})" in block)
        board = board.replace(obsolete_via, "", 1)
    else:
        fuse, switch = (213.3, -27.8), (215.839, -27.589)
    x, y, angle = GUARD_DAMPER[half]
    records = [f'(via (at {fuse[0]} {fuse[1]}) (size 0.56) (drill 0.25) '
               f'(layers "F.Cu" "B.Cu") (net {fuse_out}))']
    for via, offset, net in ((fuse, -2.3125, fuse_out), (switch, 2.3125, pack_fused)):
        pad = translate(x, y, angle, offset, 0)
        records.append(f'(segment (start {via[0]:.6f} {via[1]:.6f}) (end {pad[0]:.6f} {pad[1]:.6f}) '
                       f'(width 0.45) (layer "B.Cu") (net {net}))')
    return board.rstrip()[:-1] + "\n".join(records) + "\n)\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, help="output directory, defaults to the repository KiCad project")
    routing = ap.add_mutually_exclusive_group()
    routing.add_argument("--sessions", type=Path, help="directory of routed Specctra sessions, defaults to checked-in routing")
    routing.add_argument("--unrouted", action="store_true",
                         help="export an unrouted intermediate instead of importing the routed sessions")
    ap.add_argument("--router-seed", type=Path, help="directory of Specctra sessions to continue routing")
    ap.add_argument("--reuse-trunks", action="store_true", help="reuse legacy matrix trunks outside the power bay")
    ap.add_argument("--half", choices=("Left", "Right"))
    args = ap.parse_args()
    args.output = args.output or HERE / "kicad"
    if args.unrouted and args.output.resolve() == HERE / "kicad":
        ap.error("unrouted intermediates need a separate --output directory")
    if not args.unrouted and args.sessions is None:
        args.sessions = HERE / "routing"
    args.output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(FOOTPRINT_LIBRARY, args.output / FOOTPRINT_LIBRARY.name, dirs_exist_ok=True)
    for folder, filenames in {
        "Hojicha44.pretty": ("SW_Hotswap_Kailh_Choc_V1_1.00u.kicad_mod", "RotaryEncoder_Elma_E33-VT6C2-M45T.kicad_mod"),
        "Hojicha44.3dshapes": ("SW_Hotswap_Kailh_Choc_V1.wrl", "ws-sltv-envelope.wrl"),
    }.items():
        (args.output / folder).mkdir(exist_ok=True)
        for filename in filenames:
            shutil.copyfile(SEED / folder / filename, args.output / folder / filename)
    (args.output / "Hojicha44.3dshapes" / "README.md").write_text(
        "# Integrated carrier models\n\n"
        "The two retained models are the Kailh Choc socket and the Würth power switch envelope.\n"
        "See [source and licensing notes](../../../kicad/Hojicha44.3dshapes/README.md).\n")
    for half in (args.half,) if args.half else ("Left", "Right"):
        ps = parts_for(half)
        name, netlist = schematic(half, args.output, ps)
        session = args.sessions / f"{name}.ses" if args.sessions else None
        router_seed = args.router_seed / f"{name}.ses" if args.router_seed else None
        board(half, args.output, name, netlist, ps, session, router_seed, args.reuse_trunks)


if __name__ == "__main__":
    main()
