"""Rebuild the five 2160 × 3840 slides from the bundled production assets."""
from functools import lru_cache
from math import cos, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
import yaml

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
OUTPUT = HERE.parent
WIDTH, HEIGHT = 1080, 1350
VERTICAL_HEIGHT = 1920
DRAW_SCALE = 3
EXPORT_SCALE = 2
DARK, CLAY, BEIGE, CREAM = "#352D26", "#80583F", "#E8DFD1", "#F3E9DA"
MUTED, RULE = "#655245", "#BAA895"
FONTS = {
    "serif": "instrument-serif-400-normal.woff2",
    "sans": "instrument-sans-400-normal.woff2",
    "mono": "ibm-plex-mono-400-normal.woff2",
}
ICC = (ASSETS / "sRGB.icc").read_bytes()


@lru_cache
def font(face, size):
    return ImageFont.truetype(str(ASSETS / FONTS[face]), size)


class Slide:
    def __init__(self, background=BEIGE):
        self.background = background
        self.image = Image.new("RGB", (WIDTH * DRAW_SCALE, HEIGHT * DRAW_SCALE), background)
        self.draw = ImageDraw.Draw(self.image)

    def text(self, x, y, value, size=35, face="sans", fill=DARK, anchor="lt"):
        f = font(face, size * DRAW_SCALE)
        point = (x * DRAW_SCALE, y * DRAW_SCALE)
        bbox = tuple(coord / DRAW_SCALE for coord in
                     self.draw.textbbox(point, value, font=f, anchor=anchor))
        assert bbox[0] >= 72 and bbox[2] <= 1008, (value, bbox)
        assert bbox[1] >= 72 and bbox[3] <= 1278, (value, bbox)
        self.draw.text(point, value, font=f, fill=fill, anchor=anchor)

    def lines(self, x, y, values, size, leading, face="serif", fill=DARK):
        for index, value in enumerate(values):
            self.text(x, y + leading * index, value, size, face, fill)

    def shape(self, kind, coordinates, *, width=1, **style):
        if isinstance(coordinates[0], (tuple, list)):
            scaled = [(round(x * DRAW_SCALE), round(y * DRAW_SCALE)) for x, y in coordinates]
        else:
            scaled = tuple(round(value * DRAW_SCALE) for value in coordinates)
        getattr(self.draw, kind)(scaled, width=width * DRAW_SCALE, **style)

    def rule(self, x1, y, x2, color=RULE):
        self.shape("line", (x1, y, x2, y), fill=color, width=2)

    def asset(self, filename, box, trim=False, crop=False):
        with Image.open(ASSETS / filename) as asset:
            im = asset.convert("RGBA")
        if trim:
            im = im.crop(im.getbbox())
        x, y, w, h = (value * DRAW_SCALE for value in box)
        fitted = ImageOps.fit(im, (w, h), Image.Resampling.LANCZOS) if crop else (
            ImageOps.contain(im, (w, h), Image.Resampling.LANCZOS)
        )
        self.image.paste(fitted, (x + (w - fitted.width) // 2, y + (h - fitted.height) // 2),
                         fitted)

    def header(self, title, supporting):
        self.text(80, 119, title, 90, "serif")
        self.text(82, 249, supporting, 34, fill=MUTED)

    def save(self, number):
        final = self.image.resize((WIDTH * EXPORT_SCALE, HEIGHT * EXPORT_SCALE),
                                  Image.Resampling.LANCZOS)
        vertical = Image.new("RGB", (final.width, VERTICAL_HEIGHT * EXPORT_SCALE),
                             self.background)
        vertical.paste(final, (0, (vertical.height - final.height) // 2))
        final = vertical
        final.save(OUTPUT / f"slide-{number:02}.png", icc_profile=ICC)
        return final


def hero():
    s = Slide()
    s.lines(80, 154, ["The design doesn’t", "end with us."], 90, 90)
    s.text(83, 373, "Open by design.", 38, fill=CLAY)
    s.asset("hero.jpg", (80, 536, 920, 460), crop=True)
    s.asset("cypherico-symbol.png", (503, 1148, 74, 74))
    return s.save(1)


def layout_drawing(slide, x, y, w, h):
    points = yaml.safe_load((ASSETS / "layout-points.yaml").read_text())
    keys = []
    for point in points.values():
        meta = point["meta"]
        if meta.get("skip") or "key" not in meta.get("tags", []):
            continue
        px, py, a = point["x"], point["y"], radians(point["r"])
        is_encoder = "encoder" in meta["tags"]
        half_w, half_h = (meta["width"] / 2, meta["height"] / 2)
        corners = [(px + dx*cos(a) - dy*sin(a), py + dx*sin(a) + dy*cos(a))
                   for dx, dy in [(-half_w, -half_h), (half_w, -half_h),
                                  (half_w, half_h), (-half_w, half_h)]]
        keys.append((corners, (px, py), is_encoder))
    coords = [p for corners, _, _ in keys for p in corners]
    left, right = min(p[0] for p in coords), max(p[0] for p in coords)
    bottom, top = min(p[1] for p in coords), max(p[1] for p in coords)
    scale = min(w / (right - left), h / (top - bottom))

    def xy(point):
        return (x + w / 2 + (point[0] - (left + right) / 2) * scale,
                y + h / 2 - (point[1] - (top + bottom) / 2) * scale)

    for corners, center, encoder in keys:
        cx, cy = xy(center)
        if encoder:
            radius = 8 * scale
            slide.shape("ellipse", (cx-radius, cy-radius, cx+radius, cy+radius),
                               fill="#D1B59D", outline=CLAY, width=2)
        else:
            slide.shape("polygon", [xy(p) for p in corners], fill="#E2D1BF",
                               outline=CLAY, width=2)
            slide.shape("ellipse", (cx-1.5, cy-1.5, cx+1.5, cy+1.5), fill=CLAY)


def foundation():
    s = Slide(CREAM)
    s.header("Beyond the STL.", "Not just the finished model. The source behind it.")
    for x in (80, 558):
        for y in (364, 798):
            s.rule(x, y, x + 442)

    panels = [
        (80, 364, "Parametric layout", "Ergogen design points"),
        (558, 364, "Mechanical design", "CadQuery enclosure"),
        (80, 798, "Electronics", "KiCad routing"),
        (558, 798, "Firmware", "ZMK definitions"),
    ]
    for x, y, title, label in panels:
        s.text(x, y + 24, title, 35)
        s.text(x, y + 76, label, 27, fill=CLAY)

    layout_drawing(s, 91, 505, 420, 229)
    s.asset("cad-interior.png", (558, 484, 442, 274))
    s.asset("pcb.png", (115, 927, 372, 319), trim=True)
    keymap = (ASSETS / "hojicha44_mac_left.keymap").read_text()
    lines = ["conditional_layers {", "  adjust_cond {", "    if-layers = <1 2>;",
             "    then-layer = <3>;", "  };", "};"]
    assert all(line.strip() in keymap for line in lines)
    s.lines(558, 961, lines, 27, 36, "mono")
    return s.save(2)


def geometry():
    s = Slide()
    s.header("From language to geometry.", "Your ideas, developed with the help of coding agents.")
    s.shape("line", (82, 355, 82, 471), fill=CLAY, width=3)
    s.lines(105, 359, ["“Give the underside a subtle 2° taper.",
                       "Keep the gasket mounting geometry intact.”"],
            45, 54)
    s.text(82, 520, "generate_accessories.py", 29, "mono", CLAY)
    source = (HERE / "generate_accessories.py").read_text()
    setting = next(line for line in source.splitlines() if line.startswith("TENT_DEG = "))
    s.text(82, 567, "+" + setting, 34, "mono", "#395B46")
    s.rule(80, 660, 1000)
    for x, label, image in ((80, "Flat case", "cad-flat.png"),
                            (552, "Tented case", "cad-tent.png")):
        s.asset(image, (x, 688, 448, 320))
        s.text(x, 1023, label, 40)
    s.text(80, 1086, "Original enclosure", 29, fill=MUTED)
    s.text(552, 1086, "2° underside taper", 29, fill=CLAY)
    return s.save(3)


def possibilities():
    s = Slide(CREAM)
    s.header("One design. Many directions.", "Go beyond choosing options. Create your own.")
    s.rule(80, 363, 1000)
    s.lines(80, 439, ["A wrist rest", "that hugs the case"], 51, 54)
    s.asset("cad-wrist.png", (445, 385, 540, 345), trim=True)

    s.rule(80, 756, 1000)
    s.text(80, 800, "Personalised firmware behaviour", 53, "serif")
    s.text(82, 881, "Space on either thumb · macOS keymaps", 29, fill=CLAY)
    variants = ((82, "left", "Left thumb", ("Esc", "L1", "Tab", "Space")),
                (556, "right", "Right thumb", ("Space", "Bksp", "L2", "Del")))
    for x, slug, label, keys in variants:
        s.text(x, 984, label, 32)
        keymap = (ASSETS / f"hojicha44_mac_{slug}.keymap").read_text()
        before_space = " ".join(next(line for line in keymap.splitlines()
                                     if "&kp SPACE" in line).split()).split(" &kp SPACE")[0]
        excerpt = " ".join(before_space.split()[-2:]) + " &kp SPACE"
        for i, key in enumerate(keys):
            kx = x + i * 103
            special = key == "Space"
            s.shape("rectangle", (kx, 1044, kx + 95, 1113), outline=CLAY, width=2,
                             fill=CLAY if special else CREAM)
            s.text(kx + 48, 1078, key, 26, fill=CREAM if special else DARK, anchor="mm")
        s.text(x, 1144, excerpt, 26, "mono", fill=MUTED)
    return s.save(4)


def community():
    s = Slide(DARK)
    s.lines(80, 118, ["Your version could be", "someone else’s beginning."], 90, 95,
            fill=CREAM)
    s.text(83, 355, "Explore. Modify. Contribute.", 37, fill=CREAM)

    tone, line = "#DEBFA3", "#BA987A"
    s.text(80, 478, "Conceptual contribution flow", 29, fill=tone)
    s.text(82, 552, "Hojicha44 main", 35, fill=CREAM)
    s.text(995, 552, "Upstream review", 35, fill=CREAM, anchor="rt")

    s.shape("line", (83, 619, 995, 619), fill=line, width=3)
    s.shape("line", [(140, 619), (140, 676), (222, 759), (727, 759), (876, 619)],
            fill=tone, width=4, joint="curve")
    for cx, cy in ((140, 619), (222, 759), (515, 759), (876, 619)):
        s.shape("ellipse", (cx-7, cy-7, cx+7, cy+7), fill=CREAM)
    s.text(222, 801, "Fork the design", 31, fill=CREAM, anchor="mt")
    s.text(511, 801, "Build your version", 31, fill=CREAM, anchor="mt")
    s.text(995, 801, "Optional pull request", 31, fill=CREAM, anchor="rt")

    s.rule(80, 993, 1000, "#816A58")
    s.text(80, 1036, "github.com/cypherico/hojicha44", 42, fill=CREAM)
    s.asset("cypherico-logo-reversed.png", (81, 1150, 112, 98))
    return s.save(5)


def contact_sheet(slides):
    thumb = (540, 960)
    gap = 48
    sheet = Image.new("RGB", (len(slides) * (thumb[0] + gap) + gap, thumb[1] + 2 * gap),
                      "#CFC2B3")
    for i, slide in enumerate(slides):
        sheet.paste(slide.resize(thumb, Image.Resampling.LANCZOS),
                    (gap + i * (thumb[0] + gap), gap))
    sheet.save(OUTPUT / "contact-sheet.png", icc_profile=ICC)


if __name__ == "__main__":
    contact_sheet([hero(), foundation(), geometry(), possibilities(), community()])
