"""Render the Hojicha44 layout-to-copper reel from the repository's design files."""
import argparse
import json
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

from score import audio

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
FPS, BODY = 30, 20
TITLE, BLEND = 2.4, .6
SECONDS = BODY + TITLE - BLEND
REVISIONS = (1, 2, 4, 7)
PAPER, INK, MUTED, CLAY = "#eee4d7", "#292820", "#65584c", "#8a462f"
DARK, CREAM, COPPER = "#202e28", "#f3e7d3", "#edab76"
RENDER = ROOT / "marketing/renders/output/v0.5.4/pcb"
KICAD = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
FONTS = {
    "serif": "/System/Library/Fonts/NewYork.ttf",
    "mono": "/System/Library/Fonts/Menlo.ttc",
}
RESAMPLE = Image.Resampling.LANCZOS


def run(*args, **opts):
    subprocess.run(args, check=True, cwd=ROOT, **opts)


def clipped(x):
    return max(0, min(1, x))


def ease(x):
    x = clipped(x)
    return x * x * (3 - 2 * x)


def mix(color, other, amount):
    a = tuple(int(color[i:i+2], 16) for i in (1, 3, 5))
    b = tuple(int(other[i:i+2], 16) for i in (1, 3, 5))
    return tuple(round(x + (y-x)*clipped(amount)) for x, y in zip(a, b))


def parse_svg(path):
    tree = ET.parse(path).getroot()
    for tag in tree.iter():
        tag.tag = tag.tag.split("}")[-1]
    for parent in tree.iter():
        for item in list(parent):
            if item.tag in ("title", "desc", "text"):
                parent.remove(item)
    return tree


def props(tag):
    pairs = (pair.split(":", 1) for pair in tag.get("style", "").split(";") if ":" in pair)
    return {key.strip(): value.strip() for key, value in pairs}


def export_mask(path, root, size):
    width, height = map(float, root.get("viewBox").split()[2:])
    root.set("width", str(size))
    root.set("height", str(round(size * height / width)))
    root.set("xmlns", "http://www.w3.org/2000/svg")
    svg = path.with_suffix(".svg")
    ET.ElementTree(root).write(svg, encoding="unicode")
    run("magick", "-background", "none", str(svg), str(path))
    with Image.open(path) as im:
        return im.convert("RGBA").getchannel("A")


def filtered(root, keep):
    new = ET.Element("svg", dict(root.attrib))

    def walk(source, dest, inherited):
        for child in source:
            style = inherited | props(child)
            if child.get("class") == "stroked-text":
                if keep(child, style):
                    dest.append(deepcopy(child))
            elif child.tag in ("g", "svg"):
                branch = ET.SubElement(dest, child.tag, child.attrib)
                walk(child, branch, style)
            elif keep(child, style):
                ET.SubElement(dest, child.tag, child.attrib)

    walk(root, new, {})
    return new


def artwork_center(element):
    points = []
    for item in element.iter():
        if item.tag in ("circle", "ellipse"):
            points.append((float(item.get("cx", 0)), float(item.get("cy", 0))))
        elif item.tag in ("path", "polygon", "polyline"):
            data = item.get("d", item.get("points", ""))
            values = [float(v) for v in re.findall(r"[-+]?\d+(?:\.\d+)?", data)]
            points.extend(zip(values[::2], values[1::2]))
    return np.mean(points, axis=0) if points else (0, 0)


def staged_masks(temp, tree, key, count, size, name, bounds=None):
    cache = {}

    def index(element, style):
        if element not in cache:
            cache[element] = key(element, style)
        return cache[element]

    chunks = []
    for slot in range(count):
        mask = export_mask(temp / f"{name}-{slot}.png",
                           filtered(tree, lambda e, st: index(e, st) == slot), size)
        chunks.append(mask.crop(bounds) if bounds else mask)
    accumulated = [Image.new("L", chunks[0].size)]
    for mask in chunks:
        accumulated.append(ImageChops.lighter(accumulated[-1], mask))
    return accumulated, chunks


def key_shapes(svg, kle):
    root = ET.parse(svg).getroot()
    shapes = [node for node in root if node.tag.endswith("polygon")]
    rows = json.loads(kle.read_text())
    labels = [next((line.strip() for line in entry.splitlines() if line.strip()), "")
              for row in rows if isinstance(row, list)
              for entry in row if isinstance(entry, str)]
    assert len(shapes) == len(labels), (kle.name, len(shapes), len(labels))
    polygons = [np.array([tuple(map(float, pair.split(",")))
                          for pair in node.get("points").split()]) for node in shapes]
    y_min = min(q[:, 1].min() for q in polygons)
    y_max = max(q[:, 1].max() for q in polygons)
    return [(label, (poly - (800, (y_min+y_max)/2)) * .62,
             node.get("fill") == "#bcd6f5")
            for label, poly, node in zip(labels, polygons, shapes)]


def pair_keys(source, target, max_distance):
    available = set(range(len(target)))
    pairs = []
    for label, shape, accent in source:
        origin = shape.mean(axis=0)
        candidates = [i for i in available if label and target[i][0] == label
                      and (target[i][1].mean(axis=0)[0] >= 0) == (origin[0] >= 0)
                      and np.linalg.norm(target[i][1].mean(axis=0)-origin) <= max_distance]
        if not candidates:
            pairs.append((shape, None, accent, label == "Enc"))
            continue
        i = min(candidates, key=lambda j: np.linalg.norm(target[j][1].mean(axis=0)-origin))
        available.remove(i)
        _, final, flag = target[i]
        pairs.append((shape, final, accent or flag, label == "Enc"))
    for i in sorted(available):
        label, shape, accent = target[i]
        pairs.append((None, shape, accent, label == "Enc"))
    return pairs


def spaced_keys(pairs, phase):
    travel = ease((phase-.23)/.54)
    shapes, styles = [], []
    for first, last, accent, encoder in pairs:
        if last is None:
            amount = 1 - ease(phase/.21)
            shape = first
        elif first is None:
            amount = ease((phase-.79)/.21)
            shape = last
        else:
            amount, shape = 1, first+(last-first)*travel
        if amount <= .04:
            continue
        center = shape.mean(axis=0)
        offsets = (shape-center)*amount
        if encoder:
            # The displayed dot is an inscribed circle. Use its enclosing square.
            radius = min(np.ptp(offsets, axis=0))*.42
            offsets = np.array([[-radius,-radius], [radius,-radius],
                                [radius,radius], [-radius,radius]])
        shapes.append((center, offsets))
        styles.append((accent, encoder))

    # Solve pairwise separation on the quadrilaterals' edge normals.
    # Keep the key centres on their paths and reduce only caps in conflict.
    centers = np.array([center for center, _ in shapes])
    offsets = np.array([vertices for _, vertices in shapes])
    caps = np.ones(len(shapes))
    extent = np.max(np.abs(offsets), axis=1)
    for i in range(len(shapes)):
        delta = centers[i+1:]-centers[i]
        adjacent = np.flatnonzero(np.all(np.abs(delta)<extent[i+1:]+extent[i]+1.5, axis=1))
        for rel in adjacent:
            j = i+1+rel
            edges = np.concatenate((np.roll(offsets[i], -1, axis=0)-offsets[i],
                                    np.roll(offsets[j], -1, axis=0)-offsets[j]))
            axes = edges[:, ::-1] * (-1, 1)
            size = np.linalg.norm(axes, axis=1)
            axes = axes[size>1e-6]/size[size>1e-6, None]
            separation = axes @ delta[rel]
            axes = np.where(separation[:,None]<0, -axes, axes)
            extent_sum = (offsets[i] @ axes.T).max(0) + (-offsets[j] @ axes.T).max(0)
            ratio = max(0, np.max((np.abs(separation)-1.5)/np.maximum(extent_sum, 1e-6)))
            caps[i], caps[j] = min(caps[i], ratio), min(caps[j], ratio)
    return [(center+vertices*cap, *style) for (center, vertices), cap, style
            in zip(shapes, caps, styles) if cap>.04]


def footprint_masks(temp, board, kicad, scale, viewbox):
    content = (ROOT / board).read_text()
    tokens = re.compile(r'"(?:\\.|[^"\\])*"|[()]')
    top_level = re.compile(r"^[ \t]*\((footprint|segment|via|zone|arc)\b", re.M)
    common, groups = [], [[] for _ in range(8)]
    last = 0
    references = set()
    for match in top_level.finditer(content):
        if match.start() < last:
            continue
        common.append(content[last:match.start()])
        depth = 0
        for token in tokens.finditer(content, match.start()):
            if token.group() == "(":
                depth += 1
            elif token.group() == ")":
                depth -= 1
                if depth == 0:
                    last = token.end()
                    break
        if match[1] != "footprint":
            continue
        record = content[match.start():last]
        reference = re.search(r'\(property "Reference" "([^"]+)"', record)[1]
        at = re.search(r"\(at\s+([-.\d]+)\s+([-.\d]+)", record)
        x, y = map(float, at.groups())
        group = (6 if y > 15 else 7 if x > 103 else min(5, max(0, int((x+14)//19))))
        assert reference not in references
        references.add(reference)
        groups[group].append(record)
    assert sum(map(len, groups)) == len(references)
    assert sum(bool(re.fullmatch(r"SW_L\d\d", name)) for name in references) == 22
    common.append(content[last:])
    header, tail = "".join(common).rsplit(")", 1)
    collected = [[], []]
    for index, records in enumerate(groups):
        stage = temp / f"placement-{index}.kicad_pcb"
        stage.write_text(header + "\n".join(records) + ")" + tail)
        for position, layer in enumerate(("F.Cu", "F.Fab")):
            svg = temp / f"placement-{index}-{layer}.svg"
            options = ("--drill-shape-opt", "0") if layer == "F.Fab" else ()
            run(kicad, "pcb", "export", "svg", "--mode-single", "--fit-page-to-board",
                "--exclude-drawing-sheet", *options, "--layers", layer, "-o", str(svg), str(stage))
            plot = parse_svg(svg)
            assert plot.get("viewBox") == viewbox, (index, layer, plot.get("viewBox"), viewbox)
            if layer == "F.Fab":
                plot = filtered(plot, lambda element, _: element.get("class") != "stroked-text")
            mask = export_mask(temp / f"complete-{index}-{layer}.png", plot, 1080*scale)
            if layer == "F.Fab":
                mask = mask.filter(ImageFilter.MaxFilter(2*scale+1))
            collected[position].append(mask)
    print(f"Placed {len(references)} complete KiCad footprint records in eight groups", flush=True)
    result = []
    for chunks in collected:
        cumulative = [Image.new("L", chunks[0].size)]
        for mask in chunks:
            cumulative.append(ImageChops.lighter(cumulative[-1], mask))
        result.append((cumulative,chunks))
    return result


def prepare(temp, scale, kicad):
    board = "hardware/pcb/kicad/Hojicha44-Left.kicad_pcb"
    run(kicad, "sch", "export", "svg", "-e", "-n", "-o", str(temp),
        "hardware/pcb/kicad/Hojicha44-Left.kicad_sch")
    for layer in ("Edge.Cuts", "F.Cu", "B.Cu"):
        outline_options = ("--drill-shape-opt", "0") if layer in ("Edge.Cuts", "F.Fab") else ()
        run(kicad, "pcb", "export", "svg", "--mode-single", "--fit-page-to-board",
            "--exclude-drawing-sheet", *outline_options, "--layers", layer,
            "-o", str(temp / f"{layer}.svg"), board)

    schematic = parse_svg(temp / "Hojicha44-Left.svg")
    is_wire = lambda style: style.get("stroke", "").strip().upper() == "#009600"
    # KiCad includes pale filled symbol bodies. Keep their outlines and glyphs.
    visible = lambda style: style.get("fill", "").strip().upper() != "#FFFFC2"
    symbols = export_mask(temp / "symbols.png",
                          filtered(schematic, lambda _e, s: not is_wire(s) and visible(s)),
                          2100 * scale)
    bounds = symbols.getbbox()
    wires = staged_masks(temp, schematic,
                         lambda e, style: min(5, max(0, int((artwork_center(e)[0]-31)//19.05)))
                         if is_wire(style) else -1, 6, 2100*scale, "wire", bounds)

    def schematic_group(element, style):
        if is_wire(style) or not visible(style):
            return -1
        x, y = artwork_center(element)
        if 117 <= y <= 190 and x <= 151:
            return min(5, max(0, int((x-31) // 19.05)))
        if y < 108:
            return 6
        return 7

    symbols = staged_masks(temp, schematic, schematic_group, 8, 2100*scale, "symbol", bounds)

    outline = export_mask(temp / "outline.png", parse_svg(temp / "Edge.Cuts.svg"), 1080 * scale)
    outline = outline.filter(ImageFilter.MaxFilter(2 * scale + 1))
    front, back = (parse_svg(temp / f"{layer}.svg") for layer in ("F.Cu", "B.Cu"))

    def is_trace(element, style):
        return (element.tag == "path" and style.get("fill", "").strip() == "none"
                and 0 < float(style.get("stroke-width", "0")) <= 0.65)

    pads, footprints = footprint_masks(temp, board, kicad, scale, front.get("viewBox"))
    front_traces = export_mask(temp / "front-traces.png", filtered(front, is_trace), 1080 * scale)
    back_traces = export_mask(temp / "back-traces.png", filtered(back, is_trace), 1080 * scale)
    def trace_segments(root):
        dimensions = tuple(map(float, root.get("viewBox").split()[2:]))
        segments = []
        for group in root:
            style = props(group)
            for path in group:
                if not is_trace(path, style | props(path)):
                    continue
                data = path.get("d", "")
                coordinates = re.findall(r"-?\d+(?:\.\d+)?", data)
                if len(coordinates) == 4 and "L" in data and "A" not in data:
                    x0, y0, x1, y1 = map(float, coordinates)
                    segments.append((x0, y0, x1, y1))
        # Start routing at the controller and work out toward the switch field.
        segments.sort(key=lambda line: min((line[0]-123)**2+(line[1]-31)**2,
                                           (line[2]-123)**2+(line[3]-31)**2))
        return dimensions, segments

    routes = (trace_segments(front), trace_segments(back))
    layouts = []
    for number in REVISIONS:
        stem = temp / f"layout-v{number}"
        kle = ROOT / f"archive/Layout iterations/keyboard_layout_v{number}.json"
        run("node", "hardware/layout/generators/render_preview.mjs", str(kle), str(stem))
        layouts.append(key_shapes(stem.with_suffix(".svg"), kle))
    layouts = [pair_keys(a, b, limit) for a, b, limit in
               zip(layouts, layouts[1:], (88, 114, float("inf")))]
    photos = []
    for name in ("top", "populated-iso"):
        with Image.open(RENDER / f"Hojicha44-Left-{name}.png") as image:
            photo = image.convert("RGBA")
            photos.append(photo.crop(photo.getbbox()))
    return symbols, wires, outline, pads, front_traces, back_traces, layouts, photos, routes, footprints


class Reel:
    def __init__(self, assets, scale, board_frames):
        self.symbols, self.wires, self.outline, self.pads, self.front, self.back, self.layouts, self.photos, self.routes, self.footprints = assets
        self.board_frames = board_frames
        self.scale = scale
        self.size = (1080 * scale, 1920 * scale)

    @lru_cache(maxsize=32)
    def font(self, family, size):
        return ImageFont.truetype(FONTS[family], round(size * self.scale))

    def text(self, frame, point, value, size, color, family="mono", anchor="lt"):
        ImageDraw.Draw(frame).text(tuple(round(c * self.scale) for c in point),
                                   value, font=self.font(family, size), fill=color, anchor=anchor)

    def line(self, frame, points, color, width=2):
        ImageDraw.Draw(frame).line([(round(x*self.scale), round(y*self.scale)) for x, y in points],
                                   fill=color, width=width*self.scale)

    def placed(self, frame, asset, center, width, color=None, reveal=1, reverse=False, viewport=None):
        scale = self.scale
        w = max(1, round(width * scale))
        h = max(1, round(w * asset.height / asset.width))
        x, y = (round(center[0]*scale - w/2), round(center[1]*scale - h/2))
        # Clip the virtual camera to the canvas before scaling large artwork.
        l, t, r, b = max(x, 0), max(y, 0), min(x+w, self.size[0]), min(y+h, self.size[1])
        if viewport:
            t, b = max(t, viewport[0]*scale), min(b, viewport[1]*scale)
        edge = int(w * clipped(reveal))
        if reverse:
            l = max(l, x+w-edge)
        else:
            r = min(r, x+edge)
        if l >= r or t >= b:
            return
        crop = ((l-x)*asset.width/w, (t-y)*asset.height/h,
                (r-x)*asset.width/w, (b-y)*asset.height/h)
        tile = asset.resize((r-l, b-t), RESAMPLE, box=crop)
        if color:
            frame.paste(color, (l, t, r, b), tile)
        else:
            frame.paste(tile, (l, t), tile)

    def heading(self, frame, title, dark=False):
        self.text(frame, (75, 230), title, 83, CREAM if dark else INK, "serif")

    def group_placement(self, frame, assets, center, width, progress, color, viewport=None):
        cumulative, chunks = assets
        position = clipped(progress) * len(chunks)
        index = int(position)
        self.placed(frame, cumulative[index], center, width, color, viewport=viewport)
        if index < len(chunks):
            amount = ease((position-index)/.7)
            if amount:
                mask = chunks[index].point([round(value*amount) for value in range(256)])
                self.placed(frame, mask, center, width, color, viewport=viewport)

    @lru_cache(maxsize=4)
    def photo_print(self, name, filename, width, height, angle):
        k = self.scale
        with Image.open(HERE / filename) as source:
            photo = ImageOps.fit(ImageOps.exif_transpose(source).convert("RGB"),
                                 (width*k, height*k), RESAMPLE)
        print_image = Image.new("RGBA", ((width+24)*k, (height+63)*k), "#f7eee0")
        print_image.paste(photo, (12*k, 51*k))
        self.text(print_image, (13, 11), name, 29, INK)
        return print_image.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)

    def moodboard(self, frame, local):
        prints = (
            ("Lily58", "lily58_keyboard.jpg", 607, 322, 6, 402, 622),
            ("Sofle", "sofle_keyboard.jpg", 560, 324, -8, 713, 934),
            ("Corne", "corne_keyboard.jpg", 443, 325, 8, 297, 1222),
            ("Ferris", "ferris_keyboard.png", 506, 254, -5, 746, 1428),
        )
        draw = ImageDraw.Draw(frame)
        for x in range(82, 1010, 38):
            for y in range(417, 1580, 38):
                px, py = x*self.scale, y*self.scale
                draw.ellipse((px, py, px+2*self.scale, py+2*self.scale), fill="#c4ae98")
        for i, (name, filename, width, height, angle, cx, cy) in enumerate(prints):
            appear = ease((local-.12*i)/.22)
            if not appear:
                continue
            photo = self.photo_print(name, filename, width, height, angle)
            x = round((cx+30*(1-appear))*self.scale-photo.width/2)
            y = round((cy+14*(1-appear))*self.scale-photo.height/2)
            frame.paste(photo, (x,y), photo)

    def moving_layout(self, frame, local):
        index = min(len(self.layouts)-1, int(local/1.2))
        phase = clipped((local-index*1.2-.18)/.70)
        draw = ImageDraw.Draw(frame)
        for points, accent, encoder in spaced_keys(self.layouts[index], phase):
            screen = [((514+x)*self.scale, (940+y)*self.scale) for x,y in points]
            if encoder:
                xs, ys = zip(*screen)
                draw.ellipse((min(xs), min(ys), max(xs), max(ys)), fill=CLAY,
                             outline=PAPER, width=2*self.scale)
            else:
                draw.polygon(screen, fill=("#c07455" if accent else "#506658"),
                             outline=PAPER, width=3*self.scale)
        revision = REVISIONS[index + int(phase >= .55)]
        self.text(frame, (76, 420), f"ARCHIVE  /  V{revision:02d}", 26, CLAY)

    def draw_routes(self, frame, center, width, progress, layer, color, mask):
        if progress <= 0:
            return
        if progress >= 1:
            self.placed(frame, mask, center, width, color)
            return
        (vw, vh), segments = self.routes[layer]
        f = width / vw
        ox, oy = center[0]-width/2, center[1]-vh*f/2
        visible = progress * (len(segments) + 8)
        for i, (x0, y0, x1, y1) in enumerate(segments):
            fraction = clipped((visible-i)/8)
            if not fraction:
                break
            self.line(frame, [(ox+x0*f, oy+y0*f),
                              (ox+(x0+(x1-x0)*fraction)*f, oy+(y0+(y1-y0)*fraction)*f)],
                      color, 2)

    def board(self, frame, center, width, pad, front, back):
        self.placed(frame, self.outline, center, width, "#93a797")
        self.group_placement(frame, self.footprints, center, width, pad, "#768e7e")
        self.draw_routes(frame, center, width, back, 1, "#6e9c8f", self.back)
        self.draw_routes(frame, center, width, front, 0, COPPER, self.front)
        self.group_placement(frame, self.pads, center, width, pad, "#eed5aa")

    def intro(self, local):
        frame = Image.new("RGB", self.size, DARK)
        dots = ease(local/.4)
        if dots:
            draw = ImageDraw.Draw(frame)
            color = mix(DARK, "#26362f", dots)
            for x in range(82, 1010, 38):
                for y in range(417, 1580, 38):
                    draw.ellipse((x*self.scale, y*self.scale,
                                  (x+2)*self.scale, (y+2)*self.scale), fill=color)

        def appear(start, length, rise):
            amount = ease((local-start)/length)
            return amount, (1-amount)*rise

        exit = 1 - ease((local-(TITLE-BLEND-.25))/.35)
        for start, length, point, value, size, color, rise, family in (
            (.10, .40, (76, 640), "HOJICHA44  /  DESIGN LOG 01", 28, COPPER, 14, "mono"),
            (.20, .50, (70, 700), "Starting", 150, CREAM, 26, "serif"),
            (.30, .50, (70, 870), "development", 150, CREAM, 26, "serif"),
            (.80, .35, (76, 1148), "LAYOUT  /  SCHEMATIC  /  PCB", 27, "#a9b8ae", 12, "mono"),
            (.90, .35, (76, 1660), "BUILD LOG  /  2026", 24, "#a9b8ae", 12, "mono"),
        ):
            amount, offset = appear(start, length, rise)
            if amount and exit:
                self.text(frame, (point[0], point[1]+offset), value, size,
                          mix(DARK, color, amount*exit), family)
        rule = ease((local-.65)/.35)
        if rule and exit:
            self.line(frame, [(76, 1105), (76+(440-76)*rule, 1105)],
                      mix(DARK, COPPER, rule*exit), 3)
        return frame

    def frame(self, t):
        start = TITLE - BLEND
        if t < start:
            return self.intro(t)
        body = self.scene(t-start)
        if t < TITLE:
            return Image.blend(self.intro(t), body, ease((t-start)/BLEND))
        return body

    def scene(self, t):
        dark = t >= 10.55
        frame = Image.new("RGB", self.size, DARK if dark else PAPER)
        if t < 2.65:
            self.moodboard(frame, t)
            self.heading(frame, "Brainstorming")
        elif t < 7.0:
            self.moving_layout(frame, t-2.65)
            self.heading(frame, "Finding the layout")
        elif t < 10.55:
            local = t-7.0
            pull = ease((local-2.42)/.9)
            center = (676-136*pull, 770+165*pull)
            width = 1260-640*pull
            self.group_placement(frame, self.symbols, center, width,
                                 (local-.04)/2.55, INK, viewport=(465,1460))
            self.group_placement(frame, self.wires, center, width,
                                 (local-1.88)/1.1, "#316d5c", viewport=(465,1460))
            self.heading(frame, "Schematic")
        elif t < 16.0:
            local = t-10.55
            pad = (local-.4)/1.97
            front = ease((local-2.25)/1.86)
            back = ease((local-2.92)/1.95)
            self.board(frame, (540, 925), 1010, pad, front, back)
            self.heading(frame, "PCB design", True)
        else:
            local = t-16
            if local < 1.05:
                self.placed(frame, self.photos[0], (540, 925), 970+20*local)
            elif self.board_frames and local < 3.45:
                index = min(60, max(1, round((local-1.05)*25)+1))
                with Image.open(self.board_frames[index-1]) as image:
                    self.placed(frame, image.convert("RGBA"), (540, 948), 1110)
            else:
                settle = ease((local-3.45)/.55) if self.board_frames else ease((local-1.05)/2.9)
                self.placed(frame, self.photos[1], (540, 922), 982+26*settle)
            self.heading(frame, "Hojicha44", True)
        return frame


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--scale", type=int, choices=(1,2), default=2)
    args.add_argument("--output", type=Path, required=True)
    args.add_argument("--kicad", default=KICAD)
    args.add_argument("--preview", action="store_true")
    args.add_argument("--board-frames", type=Path)
    args = args.parse_args()
    with tempfile.TemporaryDirectory(prefix="hojicha-copper-") as name:
        temp = Path(name)
        board_frames = []
        if args.board_frames:
            board_frames = [args.board_frames / f"board-{index:04d}.png" for index in range(1,61)]
            if not all(frame.is_file() for frame in board_frames):
                raise ValueError("Expected all 60 Blender frames")
        reel = Reel(prepare(temp, args.scale, args.kicad), args.scale, board_frames)
        if args.preview:
            times = [.7,1.6,2.1,3.0,4.0,5.5,7.2,9.3,10.8,12.8,14.6,16.5,18.6,21.0]
            sheet = Image.new("RGB", (180*7, 320*2), PAPER)
            for i, t in enumerate(times):
                sheet.paste(reel.frame(t).resize((180,320),RESAMPLE), (180*(i%7),320*(i//7)))
            sheet.save(args.output)
            return
        audio(temp/"score.wav", SECONDS)
        w,h = reel.size
        with subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","warning","-y",
                               "-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(FPS),
                               "-i","pipe:0","-i",str(temp/"score.wav"),"-c:v","libx264","-vf","setsar=1",
                               "-preset","veryfast","-crf","17","-pix_fmt","yuv420p",
                               "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
                               "-c:a","aac","-b:a","192k","-movflags","+faststart",str(args.output)],
                              stdin=subprocess.PIPE) as ffmpeg:
            for index in range(round(SECONDS*FPS)):
                ffmpeg.stdin.write(reel.frame(index/FPS).tobytes())
                if index % (FPS*2) == 0:
                    print(f"Rendered {index/FPS:.0f} seconds", flush=True)
            ffmpeg.stdin.close()
            if ffmpeg.wait():
                raise RuntimeError("FFmpeg encoding failed")


if __name__ == "__main__":
    main()
