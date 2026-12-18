"""Specctra interchange for the integrated KiCad generator."""
from collections import defaultdict
import math
import re

from audit_silk import split_top

LAYERS = ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
SCALE = 1000  # micrometres per mm


def xy(x, y):
    return f"{round(x * SCALE)} {round(-y * SCALE)}"


def translate(x, y, angle, dx, dy):
    radians = math.radians(angle)
    return (x + math.cos(radians) * dx + math.sin(radians) * dy,
            y - math.sin(radians) * dx + math.cos(radians) * dy)


def outline(items):
    edges = {}
    for kind, item in items:
        if kind != "gr_line" or '(layer "Edge.Cuts")' not in item:
            continue
        start, end = (tuple(map(float, re.search(rf"\({field} ([-.\d]+) ([-.\d]+)\)", item).groups()))
                      for field in ("start", "end"))
        edges.setdefault(start, []).append(end)
        edges.setdefault(end, []).append(start)
    start = min(edges)
    chain = [start]
    while True:
        previous = chain[-2] if len(chain) > 1 else None
        end = next(p for p in edges[chain[-1]] if p != previous)
        if end == start:
            break
        if not (len(chain) <= len(edges)):
            raise ValueError("open or branching Edge.Cuts")
        chain.append(end)
    if not (len(chain) == len(edges)):
        raise ValueError('Edge.Cuts has multiple disconnected loops')
    return chain


def pad_shape(layer, form, width, height, angle):
    if form == "circle":
        return f"(circle {layer} {round(width * SCALE)})"
    if angle % 90 == 0:
        if angle % 180 == 90:
            width, height = height, width
        return f"(rect {layer} {xy(-width/2, height/2)} {xy(width/2, -height/2)})"
    corners = [(a*width/2, b*height/2) for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]
    points = " ".join(xy(*translate(0, 0, angle, dx, dy)) for dx, dy in corners)
    return f"(polygon {layer} 0 {points})"


def export_dsn(path, text, fixed_count):
    items = split_top(text)
    boundary = " ".join(xy(*p) for p in outline(items))
    positions, images, stacks, keepouts = [], [], {}, []
    nets = defaultdict(list)
    wires = []
    codes = dict(re.findall(r'^\s*\(net (\d+) "([^"]+)"\)$', text, re.M))
    for kind, part in items:
        if kind in {"segment", "via"}:
            name = codes[re.search(r"\(net (\d+)\)", part)[1]]
            status = " (type fix)" if len(wires) < fixed_count else ""
            if kind == "via":
                x, y = map(float, re.search(r"\(at ([-.\d]+) ([-.\d]+)\)", part).groups())
                wires.append(f'(via pth {xy(x, y)} (net "{name}"){status})')
            else:
                layer = re.search(r'\(layer "([^"]+)"\)', part)[1]
                width = round(float(re.search(r"\(width ([-.\d]+)\)", part)[1]) * SCALE)
                ends = " ".join(xy(*map(float, re.search(rf"\({end} ([-.\d]+) ([-.\d]+)\)", part).groups()))
                                for end in ("start", "end"))
                wires.append(f'(wire (path "{layer}" {width} {ends}) (net "{name}"){status})')
        if kind == "zone" and "(keepout" in part:
            coords = " ".join(xy(float(x), float(y)) for x, y in
                              re.findall(r"\(xy ([-.\d]+) ([-.\d]+)\)", part))
            for layer in LAYERS:
                keepouts.append(f'(keepout (polygon "{layer}" 0 {coords}))')
        if kind != "footprint":
            continue
        name = re.search(r'\(property "Reference" "([^"]+)"', part)[1]
        at = re.search(r'\(at ([-.\d]+) ([-.\d]+)(?: ([-.\d]+))?\)', part)
        x, y, angle = map(float, (at[1], at[2], at[3] or 0))
        pins = []
        for pad_index, (field, pad) in enumerate(split_top(part)):
            if field == "zone" and "(keepout" in pad:
                region = re.search(r"\(pts(.*?)(?:\n\s*\)\s*\))", pad, re.S)
                if region:
                    coords = " ".join(xy(*translate(x, y, angle, float(dx), float(dy)))
                                      for dx, dy in re.findall(r"\(xy ([-.\d]+) ([-.\d]+)\)", region[1]))
                    keepouts.append(f'(keepout (polygon signal 0 {coords}))')
            if field != "pad":
                continue
            number, kind, form = re.match(r'\(pad "([^"]*)" (\S+) (\S+)', pad).groups()
            at_pad = re.search(r'\(at ([-.\d]+) ([-.\d]+)(?: ([-.\d]+))?\)', pad)
            dims = re.search(r'\(size ([-.\d]+) ([-.\d]+)\)', pad)
            dx, dy = translate(0, 0, angle, float(at_pad[1]), float(at_pad[2]))
            turn = float(at_pad[3] or 0)
            layer_spec = re.search(r'\(layers ([^)]+)\)', pad)[1]
            layers = LAYERS if "*.Cu" in layer_spec else [lay for lay in LAYERS if lay in layer_spec]
            if kind == "np_thru_hole":
                # Model a no-net through pad so all copper layers clear the drill.
                layers = LAYERS
            if not layers:
                continue
            # KiCad's drill-to-copper rule exceeds general copper clearance.
            # Inflate only the proxy for the non-plated drill in Specctra.
            grow = 0.08 if kind == "np_thru_hole" else 0
            shape = " ".join(f"(shape {pad_shape(lay, form, float(dims[1]) + grow, float(dims[2]) + grow, turn)})"
                             for lay in layers)
            stack = stacks.setdefault(shape, f"pad{len(stacks)}")
            pin = f"p{pad_index}"
            pins.append(f'(pin {stack} {pin} {xy(dx, dy)})')
            net = re.search(r'\(net \d+ "([^"]+)"\)', pad)
            if net:
                nets[net[1]].append(f"{name}-{pin}")
        images.append(f'(image {name} ' + " ".join(pins) + ")")
        positions.append(f'(component {name} (place {name} {xy(x, y)} front 0))')
    rules = "(rule (width 150) (clearance 125))"
    stacklist = [f"(padstack {name} {shapes} (attach off))" for shapes, name in stacks.items()]
    stacklist.append("(padstack pth " + " ".join(f"(shape (circle {lay} 560))" for lay in LAYERS) + " (attach off))")
    layerlist = " ".join(f'(layer "{name}" (type signal))' for name in LAYERS)
    network = [f'(net "{name}" (pins {" ".join(pads)}))' for name, pads in nets.items()]
    priority = {"/USB_DP", "/USB_DM", "/NTC", "/BUCK_SW"}
    active = " ".join(f'"{n}"' for n, pads in nets.items() if len(pads) > 1 and n not in priority)
    critical = " ".join(f'"{n}"' for n in sorted(priority))
    network.append(f'(class default {active} (circuit (use_via pth)) {rules})')
    network.append(f'(class critical {critical} (circuit (use_via pth)) {rules})')
    path.write_text(f'''(pcb "{path.stem}"
      (parser (string_quote ") (space_in_quoted_tokens on) (host_cad "KiCad")
        (host_version "10"))
      (resolution um 1)
      (unit um)
      (structure {layerlist} (boundary (path pcb 0 {boundary}))
        {" ".join(keepouts)} (via pth) {rules})
      (placement {" ".join(positions)})
      (library {" ".join(images + stacklist)})
      (network {" ".join(network)})
      (wiring {" ".join(wires)}))\n''')


def import_ses(path, board):
    objects = []
    nets = {name: code for code, name in re.findall(r'^\s*\(net (\d+) "([^"]+)"\)$', board, re.M)}
    # Use the session's explicit Specctra scale.
    routes = dict(split_top(path.read_text()))["routes"]
    res = re.search(r'\(resolution um (\d+)\)', routes)
    scale = SCALE * int(res[1])
    routed = dict(split_top(routes))["network_out"]
    for kind, block in split_top(routed):
        if kind != "net":
            continue
        name = re.match(r'\(net\s+(?:"([^"]+)"|([^\s()]+))', block)
        net_name = name[1] or name[2]
        if re.fullmatch(r"/KEY\d{2}", net_name):
            continue  # fixed switch-to-diode copper is already in the board
        code = nets[net_name]
        for item_type, item in split_top(block):
            if "(type fix)" in item:
                continue  # existing fixed matrix copper is already in the KiCad board
            if item_type == "wire":
                match = re.search(r'\(path\s+"?([\w.]+)"?\s+([\d.]+)\s+([\s\d.-]+)\)', item)
                if match is None:
                    raise ValueError(f"Unknown wire {item}")
                layer, width, coords = match.groups()
                values = [float(n)/scale for n in coords.split()]
                points = list(zip(values[::2], (-y for y in values[1::2])))
                trace_width = float(width) / scale
                objects.extend(f'(segment (start {ax:.6f} {ay:.6f}) (end {bx:.6f} {by:.6f}) '
                               f'(width {trace_width:.6f}) (layer "{layer}") (net {code}))'
                               for (ax, ay), (bx, by) in zip(points, points[1:])
                               if (ax, ay) != (bx, by))
            elif item_type == "via":
                via = re.match(r'\(via\s+"?(pth|via500)"?\s+(-?[\d.]+)\s+(-?[\d.]+)', item)
                if via is None:
                    raise ValueError(f"Unknown via {item}")
                objects.append(f'(via (at {float(via[2])/scale:.6f} {-float(via[3])/scale:.6f}) '
                               f'(size 0.56) (drill 0.25) (layers "F.Cu" "B.Cu") (net {code}))')
    if not objects:
        raise ValueError("Session has no copper")
    print(f"Imported {len(objects)} copper objects from {path.name}")
    return board.rstrip()[:-1] + "\n".join(objects) + "\n)\n"
