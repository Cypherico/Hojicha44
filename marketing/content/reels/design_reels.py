"""Compose the three Hojicha44 design reels from extracted project geometry."""

import argparse
from functools import lru_cache
import json
import math
from bisect import bisect_right
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageColor, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SIZE, FPS = (1080, 1920), 24
PAPER, INK, CLAY = "#eee4d7", "#292820", "#9f503f"
DARK, CREAM, COPPER = "#202e28", "#f3e7d3", "#edab76"
MOSS, SILK = "#a9b8ae", "#638276"
FOLDERS = {"mirror": "02-the-mirror-error", "opening": "03-one-opening",
           "keypress": "05-one-keypress"}
DURATION = {"mirror": 17, "opening": 12, "keypress": 14}


def ease(t):
    t = max(0, min(1, t))
    return t * t * (3 - 2 * t)


def ramp(t, start, end):
    return ease((t - start) / (end - start))


def lerp(a, b, t):
    return a + (b - a) * t


def mix(a, b, t):
    rgb_a = ImageColor.getrgb(a) if isinstance(a, str) else a
    rgb_b = ImageColor.getrgb(b) if isinstance(b, str) else b
    return tuple(round(lerp(x, y, t)) for x, y in zip(rgb_a, rgb_b))


@lru_cache
def font(size, serif=False):
    name = "NewYork.ttf" if serif else "Menlo.ttc"
    return ImageFont.truetype(f"/System/Library/Fonts/{name}", size)


def text(draw, xy, value, size, color, serif=False, anchor="lt"):
    draw.text(xy, value, fill=color, font=font(size, serif), anchor=anchor)


def page(kicker, title, *, dark=False):
    bg, ink, accent = (DARK, CREAM, COPPER) if dark else (PAPER, INK, CLAY)
    frame = Image.new("RGB", SIZE, bg)
    draw = ImageDraw.Draw(frame)
    text(draw, (77, 258), kicker, 26, accent)
    text(draw, (70, 325), title, 104, ink, True)
    draw.line((76, 465, 318, 465), fill=accent, width=3)
    return frame, draw


def field_note(draw, label, line, dark=False):
    text(draw, (76, 1435), label, 27, COPPER if dark else CLAY)
    text(draw, (71, 1497), line, 55, CREAM if dark else INK, True)


def project(center, scale, screen=(540, 975)):
    return lambda point: (screen[0] + (point[0] - center[0]) * scale,
                          screen[1] - (point[1] - center[1]) * scale)


def edges(draw, paths, transform, color, width):
    for path in paths:
        draw.line([transform(point) for point in path], fill=color, width=width, joint="curve")


def corrected_edge(old_right, new_right):
    """Pair the changed upper-edge profiles by their horizontal coordinate."""
    start, end = 181.0, 224.2981684

    def changed(path):
        return all(start - .0001 <= x <= end + .0001 and y >= 57 for x, y in path)

    def profile(paths):
        points = sorted({tuple(p) for path in paths if changed(path) for p in path})
        assert abs(points[0][0] - start) < .0001 and abs(points[-1][0] - end) < .0001
        return [p[0] for p in points], [p[1] for p in points]

    x_old, y_old = profile(old_right)
    x_new, y_new = profile(new_right)

    def height(xs, ys, x):
        right = min(len(xs) - 1, max(1, bisect_right(xs, x)))
        left = right - 1
        return lerp(ys[left], ys[right], (x - xs[left]) / (xs[right] - xs[left]))

    xs = sorted(set(x_old + x_new))
    return ([path for path in new_right if not changed(path)],
            [(x, height(x_old, y_old, x), height(x_new, y_new, x)) for x in xs])


@lru_cache(maxsize=2)
def pcb_source(side):
    path = ROOT / "marketing/renders/output/v0.5.4/pcb" / f"Hojicha44-{side}-top.png"
    with Image.open(path) as source:
        assert source.size == (1960, 1400)
        alpha_bounds = source.getbbox()
        return source.convert("RGBA").crop(alpha_bounds), alpha_bounds


def registered_pcb(side, bounds, xy, scale):
    """Place an orthographic KiCad PNG against the CAD silhouette."""
    x0, y0, x1, y1 = bounds
    # Pixel bounds of the green substrate in the two 1960 × 1400 renders.
    substrate = (300, 182, 1659, 1217)
    art, alpha_bounds = pcb_source(side)
    screen_left, screen_top = xy((x0, y1))
    scale_x = (x1 - x0) * scale / (substrate[2] - substrate[0])
    scale_y = (y1 - y0) * scale / (substrate[3] - substrate[1])
    art = art.resize((round(art.width * scale_x), round(art.height * scale_y)),
                     Image.Resampling.LANCZOS)
    position = (round(screen_left + (alpha_bounds[0] - substrate[0]) * scale_x),
                round(screen_top + (alpha_bounds[1] - substrate[1]) * scale_y))
    return art, position


@lru_cache(maxsize=1)
def board_art(left_bounds, right_bounds):
    xy = project((145.75, 0), 2.9, (540, 400))
    return [registered_pcb(side, bounds, xy, 2.9)
            for side, bounds in zip(("Left", "Right"), (left_bounds, right_bounds))]


def outline_bounds(paths):
    points = [p for path in paths for p in path]
    xs, ys = zip(*points)
    return min(xs), min(ys), max(xs), max(ys)


def mirror_frame(t, geo, repair_paths):
    frame, draw = page("HOJICHA44  /  DESIGN LOG", "The 0.41 mm mistake", dark=True)
    axis = geo["axis"]
    x, old_y, new_y = geo["bump"]
    left, old_right = geo["old"]
    final_left, final_right = geo["new"]
    unchanged, morph = repair_paths
    fold = ramp(t, .95, 2.85) * (1 - ramp(t, 12.5, 14.05))
    repair = ramp(t, 8.75, 10.15)
    zoom = ramp(t, 3.1, 4.85) * (1 - ramp(t, 11.05, 12.5))
    reveal = ramp(t, 14.12, 14.42)

    right_folded = lambda p: (axis + (p[0] - axis) * math.cos(math.pi * fold), p[1])
    target = (2 * axis - x, (old_y + new_y) / 2)
    wide = project((axis, 0), 2.9, (540, 400))
    anchor = tuple(lerp(a, b, zoom) for a, b in zip(wide(target), (540, 380)))
    xy = project(target, 2.9 * (81 / 2.9)**zoom, anchor)
    diagram = Image.new("RGB", (1080, 828), DARK)
    plot = ImageDraw.Draw(diagram)

    if zoom < .97:
        center_x = xy((axis, 0))[0]
        plot.line((center_x, 83, center_x, 674),
                  fill=mix("#42534a", DARK, zoom), width=2)
    edges(plot, left, xy, CREAM, 3 if zoom < .4 else 4)
    right = old_right if not repair else final_right if repair == 1 else [
        *unchanged, [(px, lerp(before, after, repair)) for px, before, after in morph]
    ]
    edges(plot, right, lambda p: xy(right_folded(p)), mix(COPPER, MOSS, repair),
          3 if zoom < .4 else 4)

    if zoom < .18 and fold < .07:
        text(plot, (310, 654), "LEFT", 25, CREAM, anchor="mt")
        text(plot, (770, 654), "RIGHT", 25, COPPER if not repair else MOSS, anchor="mt")
    if zoom > .73:
        text(plot, (77, 72), "UPPER PCB EDGE", 27, MOSS)
        if repair < .98:
            a = xy((target[0], lerp(old_y, new_y, repair)))
            b = xy((target[0], new_y))
            plot.line((a, b), fill=COPPER, width=3)
            for px, py in (a, b):
                plot.line((px - 13, py, px + 13, py), fill=COPPER, width=3)
            if repair < .08:
                text(plot, (a[0] + 25, a[1] + 38), "≈ 0.41 mm", 32, COPPER)
    elif fold > .98 and not repair and zoom < .25:
        mx, my = xy((target[0], old_y))
        plot.ellipse((mx - 16, my - 16, mx + 16, my + 16), outline=COPPER, width=3)
    if reveal:
        rendered = Image.new("RGB", diagram.size, DARK)
        for art, position in board_art(outline_bounds(final_left), outline_bounds(final_right)):
            rendered.paste(art, position, art)
        diagram = Image.blend(diagram, rendered, reveal)
    frame.paste(diagram, (0, 575))

    code_visible = ramp(t, 5.65, 6.0) * (1 - ramp(t, 10.48, 10.84))
    if code_visible:
        panel = mix(DARK, "#293a31", code_visible)
        draw.rounded_rectangle((76, 1075, 1004, 1365), radius=16, fill=panel)
        muted = mix("#293a31", MOSS, code_visible)
        text(draw, (103, 1101), "Ergogen YAML  /  mirror_matrix_inner_top", 27, muted)
        for x, label, color, values in (
            (103, "BEFORE", COPPER, ("[15.5, 16.5]", "[2.5, 16.5]")),
            (567, "AFTER", "#b4d0bb", ("[2.5, 16.5]", "[15.5, 16.5]")),
        ):
            ink = mix("#293a31", color, code_visible)
            text(draw, (x, 1165), label, 24, ink)
            for index, value in enumerate(values):
                text(draw, (x, 1216 + 52 * index), f"shift: {value}", 31, ink)

    if t < 3.1:
        field_note(draw, "LEFT BOARD  /  RIGHT BOARD", "These were supposed to match.", True)
    elif t < 5.85:
        field_note(draw, "MIRROR CHECK", "But one edge sat 0.41 mm off.", True)
    elif t < 10.15:
        field_note(draw, "RIGHT PCB OUTLINE", "Two mirrored points were in left-side order.", True)
    elif t < 14.05:
        field_note(draw, "FINAL OUTLINE", "Fixed it!", True)
    else:
        field_note(draw, "FINAL OUTLINE", "Outlines now match up.", True)
    return frame


class Product:
    def __init__(self, directory, *, include_nano=False):
        self.images = {name: Image.open(directory / f"{name}.png").convert("RGBA")
                       for name in ("cover", "caps", "left", "pair")}
        if include_nano:
            self.images["nano"] = Image.open(directory / "nano.png").convert("RGBA")
        pair = self.images["pair"]
        right = pair.copy()
        right.paste((0, 0, 0, 0), (0, 0, pair.width // 2, pair.height))
        self.images["right"] = right
        self.centers = json.loads((directory / "projection.json").read_text())

    def art(self, frame, name, width, center, opacity=1):
        image = self.images[name]
        size = (round(width), round(width * image.height / image.width))
        art = image.resize(size, Image.Resampling.LANCZOS)
        if opacity < 1:
            art.putalpha(art.getchannel("A").point([round(i * opacity) for i in range(256)]))
        frame.paste(art, (round(center[0] - size[0] / 2), round(center[1] - size[1] / 2)), art)


def rounded_key(x, y, angle, width, height, radius):
    path = []
    turn = math.radians(angle)
    for sx, sy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for offset in range(0, 91, 10):
            theta = math.radians(start + offset)
            u = sx * (width / 2 - radius) + radius * math.cos(theta)
            v = sy * (height / 2 - radius) + radius * math.sin(theta)
            path.append((x + u * math.cos(turn) - v * math.sin(turn),
                         y + u * math.sin(turn) + v * math.cos(turn)))
    return path


OUTLINE_SCALE = 2
OUTLINE_SIZE = (1000, 690)


def clearance_mask(data, growth, project_local):
    mask = Image.new("L", tuple(value * OUTLINE_SCALE for value in OUTLINE_SIZE))
    draw = ImageDraw.Draw(mask)
    gap = growth * data["clearance"]
    width, height = (dimension + 2 * gap for dimension in data["cap_size"])
    for x, y, angle in data["centers"]:
        path = rounded_key(x, y, angle, width, height, data["radius"])
        draw.polygon([project_local(p) for p in path], fill=255)
    return mask


def signed_depth(mask):
    import numpy as np
    from scipy.ndimage import distance_transform_edt

    inside = np.asarray(mask) != 0
    return distance_transform_edt(inside) - distance_transform_edt(~inside)


def stroke_mask(mask, seam_visibility=0):
    import numpy as np
    from scipy.ndimage import binary_fill_holes, distance_transform_edt

    raw = np.asarray(mask) != 0
    filled = binary_fill_holes(raw)

    def stroke(silhouette):
        depth = distance_transform_edt(silhouette)
        return np.clip(3.65 * OUTLINE_SCALE + .5 - depth, 0, 1) * silhouette

    exterior = stroke(filled)
    if seam_visibility and np.any(raw != filled):
        # Enclosed seams can taper once the surrounding edges join.
        # The exterior is drawn independently at full opacity.
        exterior = np.maximum(exterior, seam_visibility * stroke(raw))
    pixels = np.asarray(exterior * 255, dtype=np.uint8)
    return Image.fromarray(pixels).resize(OUTLINE_SIZE, Image.Resampling.LANCZOS)


def opening_spec(data, product):
    xy = project(product.centers["left_center"], 982 / 191, (540, 975))
    origin = (40, 630)

    def local(point):
        x, y = xy(point)
        return ((x - origin[0]) * OUTLINE_SCALE, (y - origin[1]) * OUTLINE_SCALE)

    final = Image.new("L", tuple(value * OUTLINE_SCALE for value in OUTLINE_SIZE))
    draw = ImageDraw.Draw(final)
    for rings in data["merged"]:
        draw.polygon([local(p) for p in rings[0]], fill=255)
    return xy, local, origin, signed_depth(final), stroke_mask(final)


def opening_frame(t, data, product, spec):
    frame, draw = page("HOJICHA44  /  DESIGN LOG", "Cutting the cover")
    center = (540, 975)
    xy, local, origin, finished_depth, settled = spec
    growth = ramp(t, 1.4, 3.83)
    finish = ramp(t, 3.15, 4.2)
    fill = ramp(t, 4.4, 5.2) * (1 - ramp(t, 6.88, 7.58))
    count_alpha = ramp(t, 5.24, 5.58) * (1 - ramp(t, 6.48, 6.82))
    solid = ramp(t, 7.72, 8.6)
    caps = ramp(t, 9.3, 10.8)
    tones = ("#a76a53", "#657e71", "#857451")

    if t < 2.5:
        for path in data["cap_footprints"]:
            draw.polygon([xy(p) for p in path], fill=mix("#d1c2ad", PAPER, ramp(t, 1.4, 2.5)))
    if fill:
        for rings, tone in zip(data["merged"], tones):
            draw.polygon([xy(p) for p in rings[0]], fill=mix(PAPER, tone, fill))
    if count_alpha:
        for point, count, tone in zip(((47, 20), (79, -22), (119.2, -40.1)), data["counts"], tones):
            text(draw, xy(point), str(count), 40, mix(tone, CREAM, count_alpha), anchor="mm")

    if solid:
        product.art(frame, "cover", 982, center, solid)
    if caps:
        product.art(frame, "caps", 982, (540, center[1] - 29 * (1 - caps)), caps)

    strength = (1 - fill) * (1 - ramp(t, 8.43, 8.96))
    if strength:
        contour = settled
        if finish < 1:
            mask = clearance_mask(data, growth, local)
            if finish:
                import numpy as np

                depth = lerp(signed_depth(mask), finished_depth, finish)
                mask = Image.fromarray(np.asarray((depth > 0) * 255, dtype=np.uint8))
            contour = stroke_mask(mask, 1 - ramp(t, 2.5, 3.86))
        opacity = round(255 * strength * (1 - .45 * solid))
        contour = contour.point([round(i * opacity / 255) for i in range(256)])
        frame.paste(CLAY, (*origin, origin[0] + contour.width,
                           origin[1] + contour.height), contour)

    if t < 1.4:
        field_note(draw, "22 KEY POSITIONS", "Every cap needs clearance.")
    elif t < 4.42:
        field_note(draw, "1.5 MM PER SIDE", "Leave room for the caps to move.")
    elif t < 7.65:
        field_note(draw, "KEY OPENINGS", "The cutouts emerge.")
    elif t < 9.25:
        field_note(draw, "THREE KEY OPENINGS", "One main field, two thumb cuts.")
    else:
        field_note(draw, "HOJICHA44  /  TOP COVER", "The caps settle into place.")
    return frame


def keymap_bindings():
    keymap = (ROOT / "software/config/variants/hojicha44_mac_left.keymap").read_text()
    matrix = [f"SW_{side}{row * 6 + col:02}"
              for row in range(3) for side in "LR" for col in range(6)]
    thumbs = [f"SW_{side}{col:02}" for side in "LR" for col in range(18, 22)]
    layers = {}
    for layer in ("default", "lower"):
        block = re.search(rf"{layer}_layer\s*\{{\s*bindings\s*=\s*<(.*?)>;", keymap, re.S)[1]
        atoms = re.findall(r"&[a-z]+(?:\s+[A-Z0-9_]+)*", block)
        layers[layer] = dict(zip(matrix + thumbs, atoms[:40] + atoms[42:46]))
    assert layers["default"]["SW_L09"].split()[-1] == "F"
    assert layers["default"]["SW_L19"] == "&mo 1"
    return layers


def binding_legend(binding):
    names = {
        "GRAVE": "`", "BSLH": "\\", "SCLN": ";", "LBKT": "[", "RBKT": "]",
        "MINUS": "-", "SLASH": "/", "DOT": ".", "COMMA": ",", "SQT": "'",
        "EQUAL": "=", "EXCL": "!", "AT": "@", "HASH": "#", "DLLR": "$",
        "PRCNT": "%", "CARET": "^", "PLUS": "+", "UNDERSCORE": "_",
        "RPAR": ")", "LPAR": "(", "ASTRK": "*", "AMPS": "&", "ESC": "Esc",
        "TAB": "Tab", "SPACE": "Space", "DEL": "Del", "BSPC": "Bksp", "RET": "Enter",
    }
    code = binding.split()[-1]
    if binding == "&mo 1":
        return "123"
    if binding == "&mo 2":
        return "Nav"
    if re.fullmatch(r"N[0-9]", code):
        return code[1:]
    return names.get(code, code)


@lru_cache
def key_legend_font(size):
    return ImageFont.truetype("/System/Library/Fonts/Avenir Next.ttc", size, index=7)


def typing_maps(positions, world):
    layers = keymap_bindings()
    chars = [{atom.split()[-1]: ref for ref, atom in layer.items()}
             for layer in layers.values()]
    refs = [chars[0][letter.upper()] if letter.isalpha() else
            chars[1][f"N{letter}"] for letter in "Hojicha44"]
    assert refs[0].startswith("SW_R") and refs[-1] == "SW_L03"
    maps = []
    for bindings in layers.values():
        mask = Image.new("L", SIZE)
        draw = ImageDraw.Draw(mask)
        for ref, binding in bindings.items():
            if binding == "&trans":
                binding = layers["default"][ref]
            value = binding_legend(binding)
            size = {1: 28, 2: 21, 3: 17, 4: 15, 5: 13}[len(value)]
            draw.text(world(positions[ref]), value, fill=255,
                      font=key_legend_font(size), anchor="mm")
        maps.append(mask)
    return refs, maps


def ring(draw, position, color, radius=25, angle=0):
    x, y = position
    # PCB rotations are y-up. The highlight is drawn in screen coordinates.
    path = rounded_key(x, y, -angle, 2 * radius, 2 * radius, 10)
    draw.line(path + path[:1], fill=color, width=5, joint="curve")


def keypress_frame(t, data, product, positions, refs, maps, pcb_bounds):
    frame, draw = page("HOJICHA44  /  LAYOUT", "One keypress", dark=True)
    focus = ramp(t, .98, 1.91) * (1 - ramp(t, 5.06, 5.88))
    circuit = ramp(t, 1.92, 2.62) * (1 - ramp(t, 4.55, 5.06))
    view = tuple(lerp(a, b, focus) for a, b in
                 zip(product.centers["pair_center"], product.centers["left_center"]))
    screen = (540, lerp(1080, 995, focus))
    scale = lerp(1010 / 355, 1000 / 191, focus)
    world = project(view, scale, screen)
    world_pair = project(product.centers["pair_center"], 1010 / 355, (540, 1080))

    right_opacity = 1 - ramp(t, .98, 1.84) + ramp(t, 5.06, 5.88)
    if circuit < 1:
        product.art(frame, "left", 191 * scale, world(product.centers["left_center"]))
        if right_opacity:
            product.art(frame, "right", 355 * scale, world(product.centers["pair_center"]),
                        right_opacity)
    if circuit:
        pcb, position = registered_pcb("Left", pcb_bounds, world, scale)
        electronics = Image.new("RGB", SIZE, DARK)
        electronics.paste(pcb, position, pcb)
        product.art(electronics, "nano", 191 * scale, world(product.centers["left_center"]))
        # Register only the three F-switch nets over the real board.
        trace_layer = Image.new("RGBA", SIZE)
        trace = ImageDraw.Draw(trace_layer)
        glow = ramp(t, 2.65, 3.42) * (1 - ramp(t, 4.27, 4.54))
        colors = {net: (COPPER if "COL" in net else "#9dd9be" if "ROW" in net else "#d99485")
                  for net in data["nets"]}
        # One opacity for both copper faces. Dots mark actual endpoints,
        # pads, vias and branches on the three displayed nets.
        alpha = round(glow * 255)
        link_net = next(net for net in data["nets"] if "COL" not in net and "ROW" not in net)
        for ax, ay, bx, by, _, net in data["tracks"]:
            if net != link_net:
                trace.line([world((ax, ay)), world((bx, by))],
                           fill=(*ImageColor.getrgb(colors[net]), alpha), width=4)
        diode_path = [[world((ax, ay)), world((bx, by))]
                      for ax, ay, bx, by, _, net in data["tracks"] if net == link_net]
        # Give the short link a gap at the projected crossing so the
        # row does not visually sever the link or appear joined to it.
        for segment in diode_path:
            trace.line(segment, fill=(*ImageColor.getrgb(DARK), alpha), width=9)
        for segment in diode_path:
            trace.line(segment, fill=(*ImageColor.getrgb(colors[link_net]), alpha), width=4)
        for x, y, net in data["nodes"]:
            px, py = world((x, y))
            trace.ellipse((px - 4.5, py - 4.5, px + 4.5, py + 4.5),
                          fill=(*ImageColor.getrgb(colors[net]), alpha))
        if glow:
            column = max((point for point in data["nodes"] if "COL" in point[2]),
                         key=lambda point: point[1])
            row = min((point for point in data["nodes"] if "ROW" in point[2]),
                      key=lambda point: point[0])
            col_x, col_y = world(column)
            _, row_y = world(row)
            text(trace, (col_x, col_y - 54), "COL3", 27,
                 (*ImageColor.getrgb(COPPER), alpha), anchor="mt")
            text(trace, (72, row_y), "ROW1", 27,
                 (*ImageColor.getrgb("#9dd9be"), alpha), anchor="lm")
        electronics.paste(trace_layer, (0, 0), trace_layer)
        frame.paste(Image.blend(frame, electronics, circuit).crop((0, 610, 1080, 1400)),
                    (0, 610))

    if .64 < t < 2.62:
        ring(draw, world(positions["SW_L09"]), mix(COPPER, DARK, circuit), round(8.7 * scale))

    if t < 2.4:
        field_note(draw, "LAYOUT", "Zooming into a single key", True)
    elif t < 5.52:
        field_note(draw, "LEFT PCB", "Column 3, row 1", True)
    else:
        events = (6.55, 7.05, 7.52, 8.05, 8.55, 9.05, 9.60, 11.04, 11.64)
        typed = sum(t >= event for event in events)
        visible = ramp(t, 5.88, 6.14)
        number = ramp(t, 10.00, 10.68) * (1 - ramp(t, 12.10, 12.62))
        if visible:
            legends = Image.blend(*maps, number)
            if visible < 1:
                legends = legends.point([round(value * visible) for value in range(256)])
            frame.paste("#252822", (0, 0, *SIZE), legends)
        if 10.00 <= t < 12.10:
            thumb = positions["SW_L19"]
            ring(draw, world_pair(thumb), "#a8ceb7", angle=thumb[2])
        for index, event in enumerate(events):
            if event - .10 <= t < event + .21:
                key = positions[refs[index]]
                ring(draw, world_pair(key), COPPER, angle=key[2])
        text(draw, (76, 700), "Hojicha44"[:typed], 88, CREAM)
        width = draw.textlength("Hojicha44"[:typed], font=font(88))
        if int(t * 3) % 2 == 0 or typed == 9:
            draw.line((83+width, 693, 83+width, 794), fill=COPPER, width=3)
        field_note(draw, "TYPING", "Typing its own name!", True)
        hint = ramp(t, 9.73, 10.21) * (1 - ramp(t, 12.08, 12.68))
        if hint:
            text(draw, (77, 1592), "Hold the thumb key for numbers", 30, mix(DARK, MOSS, hint))
    return frame


def main(args):
    data = json.loads((args.assets / "design.json").read_text())
    product = Product(args.assets / "top", include_nano=args.reel == "keypress")
    placements = json.loads((ROOT / "marketing/renders/output/assets/placements.json").read_text())
    positions = {p["ref"]: (p["x"], p["y"], p["rot"]) for side in placements.values() for p in side}
    refs, maps = typing_maps(
        positions, project(product.centers["pair_center"], 1010 / 355, (540, 1080))
    ) if args.reel == "keypress" else (None, None)
    mirror = data["mirror"]
    repair_paths = corrected_edge(mirror["old"][1], mirror["new"][1])
    opening = opening_spec(data["opening"], product) if args.reel == "opening" else None
    scenes = {
        "mirror": lambda t: mirror_frame(t, mirror, repair_paths),
        "opening": lambda t: opening_frame(t, data["opening"], product, opening),
        "keypress": lambda t: keypress_frame(t, data["key"], product, positions, refs, maps,
                                           outline_bounds(mirror["new"][0])),
    }
    frame = scenes[args.reel]
    if args.preview is not None:
        frame(args.preview).resize((540, 960), Image.Resampling.LANCZOS).save(args.output)
        return

    sys.path.insert(0, str(HERE / "01-layout-to-copper"))
    from score import audio
    duration = DURATION[args.reel]
    phrases = ((.35, (50, 57, 66), .45), (3.65, (47, 57), .30),
               (6.0, (43, 62), .32), (duration - 3.15, (50, 57, 66), .39))
    with tempfile.TemporaryDirectory(prefix="h44-design-score-") as folder:
        soundtrack = Path(folder) / "piano.wav"
        audio(soundtrack, duration, phrases, softness=1.4, room=.04, peak=.18)
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
               "-video_size", "1080x1920", "-framerate", str(FPS), "-i", "-", "-i", str(soundtrack),
               "-vf", "scale=out_color_matrix=bt709,setsar=1", "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "17", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
               "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
               str(args.output)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            for index in range(duration * FPS):
                proc.stdin.write(frame(index / FPS).tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg could not encode the reel")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reel", choices=FOLDERS)
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--preview", type=float)
    main(parser.parse_args())
