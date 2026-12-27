"""Derive the fit candidate from the routed 0.7.6 sources without touching issued files."""

import math
import re
import shutil
import sys
from pathlib import Path

from audit_silk import split_top
from shapely.geometry import Polygon, box
from specctra import outline


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def edge_update(data, half):
    x = 118 if half == "Left" else 201.5
    items = split_top(data)
    old = Polygon(outline(items))
    # 0.475 mm per side, 0.275 mm at the shell face. Small radiused router corners.
    cut = box(x - 6.2, -64, x + 6.2, -46.85).buffer(0.45, quad_segs=5)
    new = old.difference(cut)
    require(
        new.is_valid
        and new.geom_type == "Polygon"
        and new.distance(box(x - 6.175, -65, x + 6.175, -46.675)) > 0.25,
        half,
    )
    pts = [(round(a, 4), round(b, 4)) for a, b in new.exterior.coords]
    require(min(math.dist(a, b) for a, b in zip(pts, pts[1:])) > 0.0005, "short edge")
    for k, s in items:
        if k == "gr_line" and '"Edge.Cuts"' in s:
            data = data.replace(s, "", 1)
        if k == "zone" and "(keepout" not in s:
            # The plane outline must follow the new notch too.
            shape = (
                "(polygon (pts " + " ".join(f"(xy {a} {b})" for a, b in pts[:-1]) + "))"
            )
            for kind, block in split_top(s):
                if kind == "polygon":
                    s2 = s.replace(block, shape)
            for kind, block in split_top(s):
                if kind == "filled_polygon":
                    s2 = s2.replace(block, "")
            data = data.replace(s, s2)
    lines = [
        f'(gr_line (start {a} {b})(end {c} {d})(stroke (width 0.05)(type default))(layer "Edge.Cuts"))'
        for (a, b), (c, d) in zip(pts, pts[1:])
    ]
    return data.rstrip()[:-1] + "\n".join(lines) + "\n)\n"


def detour(data, half):
    # Preserve inner reference at USB. Divert only the three traces at the widened slot.
    if half == "Left":
        return (
            data.replace("110.8 -47.2)", "110.2 -47.2)")
            .replace("110.65 -47.2)", "110.05 -47.2)")
            .replace("112.75 -45.25)", "112.15 -45.25)")
        )
    data = data.replace("207.146 -45.486)", "207.146 -45.35)")
    data = data.replace("(end 207.146 -45.35)", "(end 208.84 -46.15)", 1)
    data = (
        data.rstrip()[:-1]
        + """(segment (start 207.146 -45.35)(end 208.04 -45.35)(width 0.15)(layer "In1.Cu")(net "/BAT_ON"))
(segment (start 208.04 -45.35)(end 208.84 -46.15)(width 0.15)(layer "In1.Cu")(net "/BAT_ON")))"""
    )
    path = [
        (205.101, -45.178),
        (205.78, -45.857),
        (208.10, -45.857),
        (208.58, -46.337),
        (208.58, -47.991),
        (210.088, -49.499),
    ]
    for kind, s in split_top(data):
        if kind == "segment" and '(net "/DIRECT02")' in s and " -46.055)" in s:
            data = data.replace(s, "", 1)
    replacement = [
        f'(segment (start {x} {y})(end {u} {v})(width 0.15)(layer "In1.Cu")(net "/DIRECT02"))'
        for (x, y), (u, v) in zip(path, path[1:])
    ]
    return data.rstrip()[:-1] + "\n".join(replacement) + "\n)\n"


def move_header(data):
    # Move the right mate clear of the encoder. Retain the inner-layer fanout.
    for kind, s in split_top(data):
        t = s
        if kind == "footprint" and '"Reference" "J_R2"' in s:
            t = s.replace("(at 201.5 -7)", "(at 201.5 -10.2)")
        if kind == "segment" and '(layer "F.Cu")' in s:
            if "J_R2-PadMP" in s:
                t = s.replace(" -5.125)", " -8.325)").replace(" -6.243)", " -7.1)")
            if '(net "/PACK_POS")' in s and "(start 200 -9)" in s:
                t = s.replace("200 -9)", "200 -12.2)")
            if '(net "/GND")' in s and any(
                p in s for p in ["201 -9)", "203 -9)", "203 -9.993)", "201 -9.993)"]
            ):
                t = s.replace(" -9)", " -12.2)").replace(" -9.993)", " -13.193)")
        if s != t:
            data = data.replace(s, t, 1)
    return (
        data.rstrip()[:-1]
        + '(segment (start 202 -9)(end 202 -12.2)(width 0.15)(layer "F.Cu")(net "/NTC"))\n)\n'
    )


def passage(data, half):
    if half == "Left":
        # Retain two independent tooling holes. The old MT2 drill overlaps the routed slot.
        (tool,) = [
            s
            for k, s in split_top(data)
            if k == "footprint" and '"Reference" "MT_L2"' in s
        ]
        require("(at 131 1)" in tool, "tool datum")
        data = data.replace(tool, tool.replace("(at 131 1)", "(at 132 7)"), 1)
    # Internal routed slot. Board frame has negative Y at USB.
    x, y = (128.55, 0) if half == "Left" else (201.5, -1.9)
    p = box(x - 2.8, y - 1.3, x + 2.8, y + 1.3).buffer(0.85, quad_segs=6)
    vertices = " ".join(
        f"(xy {a:.4f} {b:.4f})" for a, b in list(p.exterior.coords)[:-1]
    )
    extra = [
        f'(gr_poly (pts {vertices})(stroke(width 0.05)(type default))(fill no)(layer "Edge.Cuts"))'
    ]
    paths = {
        "Left": {
            "DIRECT20": [
                (128, 24.376),
                (128, 6.75),
                (124.35, 3.10),
                (124.35, -2.95),
                (128, -6.60),
                (128, -9.461),
            ],
            "GND": [
                (127.5, 12.069),
                (127.5, 6.95),
                (123.85, 3.3),
                (123.85, -3.2),
                (127.5, -6.85),
                (127.5, -9),
            ],
        },
        "Right": {
            "GND": [
                (201, 6.456),
                (201, 4.55),
                (196.95, 0.5),
                (196.95, -4.25),
                (201, -8.30),
                (201, -8.714),
            ]
        },
    }
    for net, path in paths[half].items():
        (s,) = [
            s
            for k, s in split_top(data)
            if k == "segment"
            and f'(net "/{net}")' in s
            and '(layer "In1.Cu")' in s
            and "(start %s %s)" % path[0] in s
            and "(end %s %s)" % path[-1] in s
        ]
        data = data.replace(s, "", 1)
        width = re.search(r"\(width ([.\d]+)", s)[1]
        extra.extend(
            f'(segment(start {a} {b})(end {c} {d})(width {width})(layer "In1.Cu")(net "/{net}"))'
            for (a, b), (c, d) in zip(path, path[1:])
        )
    return data.rstrip()[:-1] + "\n".join(extra) + "\n)\n"


def move_left(data):
    for kind, s in split_top(data):
        t = s
        if kind == "footprint" and '"Reference" "J_L2"' in s:
            t = s.replace("(at 128 -7)", "(at 128 -7.8)")
        if kind == "segment" and '(layer "F.Cu")' in s:
            if "J_L2-PadMP" in s:
                t = s.replace(" -5.125)", " -5.925)").replace(" -6.243)", " -7.043)")
            if "/GND" in s and " -9.993)" in s:
                t = s.replace(" -9.993)", " -10.82)").replace(
                    "127.5 -10.312)", "127.5 -11.23)"
                )
                t = t.replace("129.5 -9)", "129.5 -9.8)")
            t = t.replace("127.5 -10.312)", "127.5 -11.23)").replace(
                "125.8 -12.012)", "125.8 -12.93)"
            )
        if "/VBAT" in s:
            t = s.replace("126.692 -10.416)", "126.692 -11.2)").replace(
                "126.396 -10.416)", "126.396 -11.2)"
            )
        if s != t:
            data = data.replace(s, t, 1)
    return (
        data.rstrip()[:-1]
        + """(segment (start 126.5 -9)(end 126.5 -9.8)(width 0.15)(layer "F.Cu")(net "/PACK_POS"))
(segment (start 128.5 -9)(end 128.5 -9.8)(width 0.15)(layer "F.Cu")(net "/NTC")))"""
    )


def run(source, dest):
    require(
        not dest.resolve().is_relative_to(source.resolve()),
        "select a separate output path",
    )
    dest.mkdir(exist_ok=True, parents=True)
    for folder in ("Integrated.pretty", "Hojicha44.pretty", "Hojicha44.3dshapes"):
        shutil.copytree(source / folder, dest / folder, dirs_exist_ok=True)
    for f in ("fp-lib-table", "sym-lib-table", "Integrated.kicad_sym"):
        shutil.copy(source / f, dest / f)
    for h in ("Left", "Right"):
        stem = "Hojicha44-Integrated-" + h
        for suffix in [".kicad_pro", ".kicad_sch", ".kicad_pcb"]:
            name = stem + suffix
            data = (source / name).read_text()
            if suffix == ".kicad_pcb":
                data = detour(edge_update(data, h), h)
                if h == "Right":
                    data = move_header(data)
                else:
                    data = move_left(data)
                data = passage(data, h)
            if suffix != ".kicad_pro":
                require('(rev "0.7.6")' in data, name)
                data = data.replace('(rev "0.7.6")', '(rev "0.7.7-fit")')
            (dest / name).write_text(data)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
