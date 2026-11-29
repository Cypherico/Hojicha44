"""Render the Hojicha44 layout-to-copper reel from the repository's design files."""
import argparse
import json
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import re
import subprocess
import tempfile
import wave
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FPS, SECONDS = 30, 20
REVISIONS = (1, 2, 3, 4, 7)
PAPER, INK, MUTED, CLAY = "#eee4d7", "#292820", "#65584c", "#8a462f"
DARK, CREAM, COPPER = "#202e28", "#f3e7d3", "#edab76"
RENDER = ROOT / "generated/renders/v0.5.4/pcb"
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


def pair_keys(source, target):
    # A key only travels when its archived legend, hand and proximity agree.
    # Different keys and newly introduced encoders appear at their own positions.
    available = set(range(len(target)))
    pairs = []
    for label, shape, accent in source:
        origin = shape.mean(axis=0)
        candidates = [i for i in available if label and target[i][0] == label
                      and (target[i][1].mean(axis=0)[0] >= 0) == (origin[0] >= 0)
                      and np.linalg.norm(target[i][1].mean(axis=0)-origin) <= 88]
        if not candidates:
            pairs.append((shape, origin+(shape-origin)*.02, accent, label == "Enc"))
            continue
        i = min(candidates, key=lambda j: np.linalg.norm(target[j][1].mean(axis=0)-origin))
        available.remove(i)
        _, final, flag = target[i]
        pairs.append((shape, final, accent or flag, label == "Enc"))
    for i in sorted(available):
        label, shape, accent = target[i]
        origin = shape.mean(axis=0)
        pairs.append((origin+(shape-origin)*.02, shape, accent, label == "Enc"))
    return pairs


def prepare(temp, scale, kicad):
    board = "pcb/kicad/Hojicha44-Left.kicad_pcb"
    run(kicad, "sch", "export", "svg", "-e", "-n", "-o", str(temp),
        "pcb/kicad/Hojicha44-Left.kicad_sch")
    for layer in ("Edge.Cuts", "F.Cu", "B.Cu", "F.Fab"):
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

    def placement_column(element):
        x, y = artwork_center(element)
        if y > 75:
            return 6
        if x > 117 and y < 66:
            return 7
        return min(5, max(0, int(x // 19)))

    pads = staged_masks(temp, front,
                        lambda e, s: -1 if is_trace(e, s) else placement_column(e),
                        8, 1080*scale, "pad")
    footprints = staged_masks(temp, parse_svg(temp / "F.Fab.svg"),
                              lambda e, _s: -1 if e.get("class") == "stroked-text"
                              else placement_column(e),
                              8, 1080*scale, "footprint")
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
        kle = ROOT / f"layout/- FINAL/keyboard_layout_v{number}.json"
        run("node", "layout/generators/render_preview.mjs", str(kle), str(stem))
        layouts.append(key_shapes(stem.with_suffix(".svg"), kle))
    layouts = [pair_keys(a, b) for a, b in zip(layouts, layouts[1:])]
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
        index = min(len(self.layouts)-1, int(local/.95))
        progress = ease((local-index*.95-.24)/.43)
        draw = ImageDraw.Draw(frame)
        for first, last, accent, encoder in self.layouts[index]:
            points = first+(last-first)*progress
            if np.ptp(points[:,0]) < 4 or np.ptp(points[:,1]) < 4:
                continue
            screen = [((514+x)*self.scale, (940+y)*self.scale) for x,y in points]
            if encoder:
                xs, ys = zip(*screen)
                draw.ellipse((min(xs), min(ys), max(xs), max(ys)), fill=CLAY,
                             outline=PAPER, width=2*self.scale)
            else:
                draw.polygon(screen, fill=("#c07455" if accent else "#506658"),
                             outline=PAPER, width=2*self.scale)
        revision = REVISIONS[index + int(progress >= .55)]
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

    def frame(self, t):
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


def audio(path):
    rate = 48000
    mix = np.zeros(rate * SECONDS, dtype=np.float64)
    rng = np.random.default_rng(44)

    def strike(at, hz, length, gain, noise=0):
        n = int(rate * length)
        t = np.arange(n) / rate
        voice = (np.sin(2*np.pi*hz*t) + .32*np.sin(2*np.pi*hz*2.013*t)) * np.exp(-t/(length*.20))
        voice += noise*rng.uniform(-1, 1, n)*np.exp(-t/.016)
        voice *= np.minimum(t/.002, 1)
        start = int(at*rate)
        mix[start:start+n] += gain*voice

    for at, hz in [(0,110), (2.65,165), (3.40,174), (4.33,196), (5.28,208), (6.18,220), (7.0,147),
                   (10.55,98), (12.80,147), (14.7,196), (16,110), (17.07,164.81), (18.0,220), (19.45,261.63)]:
        strike(at, hz, min(1.9, 19.99-at), .21 if at in (0,8.8,16) else .13, .32)
    for at in (5.03,5.19,5.43,5.67,5.97,6.3,7.05,9.46,9.65,9.83,10.04,10.27,
               10.55,10.89,11.25,11.8,12.1,12.35,12.54,12.74,12.95,13.12,13.32,13.51,
               13.7,13.94,14.14,14.39,14.66,15.03):
        strike(at, rng.uniform(340, 650), .16, .052, 1.5)
    delayed = np.concatenate((np.zeros(480), mix[:-480]))
    stereo = np.stack((mix*.88+delayed*.12,mix*.78+delayed*.22), axis=1)
    fade = rate // 5
    stereo[-fade:] *= np.linspace(1, 0, fade)[:, None]
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, rate, len(mix), "NONE", "not compressed"))
        out.writeframes((np.clip(stereo, -1, 1)*32767).astype("<i2").tobytes())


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
            times = [1.2,3.02,3.5,4.45,5.43,6.39,7.7,9.2,10.8,11.6,12.9,15.7,18.3,19.7]
            sheet = Image.new("RGB", (180*7, 320*2), PAPER)
            for i, t in enumerate(times):
                sheet.paste(reel.frame(t).resize((180,320),RESAMPLE), (180*(i%7),320*(i//7)))
            sheet.save(args.output)
            return
        audio(temp/"score.wav")
        w,h = reel.size
        with subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","warning","-y",
                               "-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(FPS),
                               "-i","pipe:0","-i",str(temp/"score.wav"),"-c:v","libx264",
                               "-preset","veryfast","-crf","17","-pix_fmt","yuv420p",
                               "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
                               "-c:a","aac","-b:a","192k","-movflags","+faststart",str(args.output)],
                              stdin=subprocess.PIPE) as ffmpeg:
            for index in range(SECONDS*FPS):
                ffmpeg.stdin.write(reel.frame(index/FPS).tobytes())
                if index % (FPS*2) == 0:
                    print(f"Rendered {index/FPS:.0f} seconds", flush=True)
            ffmpeg.stdin.close()
            if ffmpeg.wait():
                raise RuntimeError("FFmpeg encoding failed")


if __name__ == "__main__":
    main()
