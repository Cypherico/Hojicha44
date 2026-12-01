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
ROOT = HERE.parents[1]
SIZE, FPS = (1080, 1920), 24
PAPER, INK, CLAY = "#eee4d7", "#292820", "#9f503f"
DARK, CREAM, COPPER = "#202e28", "#f3e7d3", "#edab76"
MOSS, SILK = "#a9b8ae", "#638276"
FOLDERS = {"mirror": "02-the-mirror-error", "opening": "03-one-opening",
           "keypress": "05-one-keypress"}
DURATION = {"mirror": 14, "opening": 12, "keypress": 14}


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


@lru_cache(maxsize=1)
def board_art(left_bounds, right_bounds):
    """Register orthographic KiCad PNGs against the corrected CAD silhouette."""
    xy = project((145.75, 0), 2.9, (540, 400))
    images = []
    # Pixel bounds of the green substrate in the two 1960 × 1400 renders.
    substrate = (300, 182, 1659, 1217)
    for side, (x0, y0, x1, y1) in zip(("Left", "Right"), (left_bounds, right_bounds)):
        path = ROOT / "generated/renders/v0.5.4/pcb" / f"Hojicha44-{side}-top.png"
        with Image.open(path) as source:
            assert source.size == (1960, 1400)
            alpha_bounds = source.getbbox()
            art = source.convert("RGBA").crop(alpha_bounds)
        screen_left, screen_top = xy((x0, y1))
        scale_x = (x1 - x0) * 2.9 / (substrate[2] - substrate[0])
        scale_y = (y1 - y0) * 2.9 / (substrate[3] - substrate[1])
        art = art.resize((round(art.width * scale_x), round(art.height * scale_y)),
                         Image.Resampling.LANCZOS)
        position = (round(screen_left + (alpha_bounds[0] - substrate[0]) * scale_x),
                    round(screen_top + (alpha_bounds[1] - substrate[1]) * scale_y))
        images.append((art, position))
    return images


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
    fold = ramp(t, .95, 2.85) * (1 - ramp(t, 9.5, 11.05))
    repair = ramp(t, 6.15, 7.55)
    zoom = ramp(t, 3.1, 4.85) * (1 - ramp(t, 8.05, 9.5))
    reveal = ramp(t, 11.12, 11.42)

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

    if t < 3.1:
        field_note(draw, "LEFT BOARD  /  RIGHT BOARD", "These were supposed to match.", True)
    elif t < 7.55:
        field_note(draw, "MIRROR CHECK", "But one edge sat 0.41 mm off.", True)
    elif t < 11.05:
        field_note(draw, "FINAL OUTLINE", "Fixed it!", True)
    else:
        field_note(draw, "FINAL OUTLINE", "Outlines now match up.", True)
    return frame


class Product:
    def __init__(self, directory):
        self.images = {name: Image.open(directory / f"{name}.png").convert("RGBA")
                       for name in ("cover", "caps", "left", "pair")}
        self.centers = json.loads((directory / "projection.json").read_text())

    def art(self, frame, name, width, center, opacity=1):
        image = self.images[name]
        size = (round(width), round(width * image.height / image.width))
        art = image.resize(size, Image.Resampling.LANCZOS)
        if opacity < 1:
            art.putalpha(art.getchannel("A").point([round(i * opacity) for i in range(256)]))
        frame.paste(art, (round(center[0] - size[0] / 2), round(center[1] - size[1] / 2)), art)


def opening_frame(t, data, product):
    frame, draw = page("HOJICHA44  /  DESIGN LOG", "Cutting the cover")
    center = (540, 975)
    xy = project(product.centers["left_center"], 982 / 191, center)
    growth = ramp(t, 1.6, 3.25)
    merge = ramp(t, 4.0, 5.4)
    solid = ramp(t, 6.25, 7.3)
    caps = ramp(t, 9.3, 10.8)

    if solid < 1:
        for path in data["cap_footprints"]:
            draw.polygon([xy(p) for p in path], fill=mix("#d1c2ad", PAPER, max(growth, solid)))
        color = mix(PAPER, CLAY, growth * (1 - merge) * (1 - solid))
        for path in data["cutters"]:
            points = [xy(p) for p in path]
            draw.line(points + points[:1], fill=color, width=3, joint="curve")
        if merge:
            merged = frame.copy()
            silhouette = ImageDraw.Draw(merged)
            for index, loops in enumerate(data["merged"]):
                tone = ("#a76a53", "#657e71", "#857451")[index]
                for points in loops:
                    silhouette.polygon([xy(p) for p in points], fill=mix(PAPER, tone, 1 - solid))
            frame = Image.blend(frame, merged, merge)
            draw = ImageDraw.Draw(frame)
    if solid:
        product.art(frame, "cover", 982, center, solid)
    if caps:
        product.art(frame, "caps", 982, (540, center[1] - 29 * (1 - caps)), caps)

    if t < 1.75:
        field_note(draw, "22 KEY POSITIONS", "Every cap needs clearance.")
    elif t < 4.0:
        field_note(draw, "1.5 MM PER SIDE", "Leave room for the caps to move.")
    elif t < 6.3:
        field_note(draw, "18  /  3  /  1", "The clearance shapes merge.")
        for point, count in zip(((47, 20), (79, -22), (119.2, -40.1)), data["counts"]):
            text(draw, xy(point), str(count), 40, CREAM, anchor="mm")
    elif t < 9.25:
        field_note(draw, "THREE KEY OPENINGS", "One main field, two thumb cuts.")
    else:
        field_note(draw, "HOJICHA44  /  TOP COVER", "The caps settle into place.")
    return frame


def map_notes():
    keymap = (ROOT / "config/variants/hojicha44_mac_left.keymap").read_text()
    positions = {}
    for layer in ("default", "lower"):
        block = re.search(rf"{layer}_layer\s*\{{\s*bindings\s*=\s*<(.*?)>;", keymap, re.S)[1]
        atoms = re.findall(r"&[a-z]+(?:\s+[A-Z0-9_]+)*", block)
        for ref, atom in zip([f"SW_{side}{row*6 + col:02}"
                              for row in range(3) for side in "LR" for col in range(6)], atoms):
            positions[layer, atom.split()[-1]] = ref
        if layer == "default":
            assert atoms[15].split() == ["&hml", "LSHIFT", "F"]
            assert atoms[37].split() == ["&mo", "1"]
    refs = [positions["default", letter.upper()] if letter.isalpha() else
            positions["lower", f"N{letter}"] for letter in "Hojicha44"]
    assert refs[0].startswith("SW_R") and refs[-1] == "SW_L03"
    return refs


def ring(draw, position, color, radius=25):
    x, y = position
    draw.rounded_rectangle((x-radius, y-radius, x+radius, y+radius), radius=10,
                           outline=color, width=5)


def keypress_frame(t, data, product, positions, refs):
    frame, draw = page("HOJICHA44  /  FIRMWARE", "One keypress", dark=True)
    # Overhead products and the copper drawing share design coordinates.
    pair_center = (540, 1080)
    left_center = (540, 995)
    world_pair = project(product.centers["pair_center"], 1010 / 355, pair_center)
    world_left = project(product.centers["left_center"], 1000 / 191, left_center)
    circuit = ramp(t, 1.7, 2.75) * (1 - ramp(t, 5.08, 5.86))
    focus = ramp(t, .93, 1.66) * (1 - ramp(t, 5.08, 5.86))

    if focus < 1:
        product.art(frame, "pair", 1010, pair_center, 1 - focus)
    if focus:
        product.art(frame, "left", 1000, left_center, focus * (1 - circuit))
    if .64 < t < 2.57:
        if focus < .45:
            ring(draw, world_pair(positions["SW_L09"]), COPPER)
        if focus > .55:
            ring(draw, world_left(positions["SW_L09"]), COPPER, 46)
    if circuit:
        colors = {net: (COPPER if "COL" in net else "#9dd9be" if "ROW" in net else "#d99485")
                  for net in data["nets"]}
        for ax, ay, bx, by, layer, net in data["tracks"]:
            ink = mix(DARK, "#667b72", circuit * (.49 if layer == "F" else .31))
            draw.line([world_left((ax, ay)), world_left((bx, by))], fill=ink, width=2)
        glow = ramp(t, 2.57, 3.52) * circuit
        for ax, ay, bx, by, _, net in data["tracks"]:
            if net in colors:
                ink = mix(DARK, colors[net], glow)
                draw.line([world_left((ax, ay)), world_left((bx, by))], fill=ink, width=5)
        for _, _, x, y, net in data["pads"]:
            px, py = world_left((x, y))
            draw.ellipse((px-8, py-8, px+8, py+8), fill=mix(DARK, colors[net], glow))
        text(draw, (76, 650), "COL3", 28, mix(DARK, COPPER, glow))
        text(draw, (212, 650), "ROW1", 28, mix(DARK, "#9dd9be", glow))
        text(draw, (348, 650), "SWITCH + DIODE", 28, mix(DARK, "#d99485", glow))

    if t < 2.4:
        field_note(draw, "SWITCH SW_L09", "Tap F.", True)
    elif t < 5.52:
        field_note(draw, "LEFT PCB  /  MATRIX", "Column 3 meets row 1.", True)
        if t > 4.0:
            text(draw, (76, 554), "f", 72, CREAM, True)
    else:
        events = (6.30, 6.88, 7.40, 7.95, 8.47, 9.02, 9.58, 10.22, 10.83)
        typed = sum(t >= event for event in events)
        if 6.00 <= t < 6.48:
            ring(draw, world_pair(positions["SW_L09"]), "#a8ceb7")
        if 10.00 <= t < 11.03:
            ring(draw, world_pair(positions["SW_L19"]), "#a8ceb7")
        for index, event in enumerate(events):
            if event - .10 <= t < event + .21:
                ring(draw, world_pair(positions[refs[index]]), COPPER)
        text(draw, (76, 700), "Hojicha44"[:typed], 96, CREAM, True)
        width = draw.textlength("Hojicha44"[:typed], font=font(96, True))
        if int(t * 3) % 2 == 0 or typed == 9:
            draw.line((83+width, 693, 83+width, 794), fill=COPPER, width=3)
        label, line = ("ZMK  /  MAC_LEFT", "Hold F for Shift.") if t < 6.60 else (
            ("ZMK  /  NUMBER LAYER", "Hold the layer key for 44.") if 9.9 < t < 11.35 else
            ("ZMK  /  MAC_LEFT", "The keyboard types its name."))
        field_note(draw, label, line, True)
    return frame


def main(args):
    data = json.loads((args.assets / "design.json").read_text())
    product = Product(args.assets / "top")
    placements = json.loads((ROOT / "generated/renders/assets/placements.json").read_text())
    positions = {p["ref"]: (p["x"], p["y"]) for side in placements.values() for p in side}
    refs = map_notes()
    mirror = data["mirror"]
    repair_paths = corrected_edge(mirror["old"][1], mirror["new"][1])
    scenes = {
        "mirror": lambda t: mirror_frame(t, mirror, repair_paths),
        "opening": lambda t: opening_frame(t, data["opening"], product),
        "keypress": lambda t: keypress_frame(t, data["key"], product, positions, refs),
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
