#!/usr/bin/env python3
"""Compare three LiPol case solids and their dimensioned battery sections."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import cadquery as cq

from battery_clearance import LEFT_ANGLE, LEFT_CENTER
import params as P

SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)
VERSIONS = ("Accepted shallow", "v0.6.8", "Integrated shallow")


def measurements(tub, cover, hand):
    cx, cy = LEFT_CENTER
    angle = -LEFT_ANGLE
    if hand == "Right":
        cx = 2 * P.MIRROR_AX - cx
        angle = -angle
    skin = P.FLOOR_Z - P.FLOOR_T
    # Isolate the protrusion under the common outer floor plane. A vertical
    # core through the middle of the cavity measures the solid floor itself.
    clip = cq.Solid.makeBox(500, 500, 20, (-50, -200, skin - 20 - 0.01))
    rise = tub.intersect(clip).rotate((cx, cy, 0), (cx, cy, 1), angle).BoundingBox()
    core = tub.intersect(cq.Solid.makeCylinder(0.25, 9, (cx, cy, -10))).BoundingBox()
    top = cover.BoundingBox().zmax
    pad = skin - rise.zmin + 0.40
    desk_z = skin - pad
    return {name: round(value, 3) for name, value in {
        "largest local length mm": rise.xlen, "largest local width mm": rise.ylen,
        "protrusion below common skin mm": skin - rise.zmin,
        "internal pocket relief mm": P.FLOOR_Z - core.zmax,
        "floor thickness mm": core.zlen, "max combined shell thickness mm": top - rise.zmin,
        "front lower thumb lip from desk mm": P.THUMB_APRON_Z - desk_z,
        "rear cover from desk mm": top - desk_z,
    }.items()}


def stack_images(path, sources, records, width, panel_height):
    height = len(sources) * panel_height
    canvas = ET.Element(f"{{{SVG}}}svg", {"viewBox": f"0 0 {width} {height}",
                                          "width": str(width), "height": str(height),
                                          "font-family": "Arial, sans-serif"})
    for idx, (title, source) in enumerate(zip(VERSIONS, sources, strict=True)):
        y = idx * panel_height
        label = ET.SubElement(canvas, f"{{{SVG}}}text", {"x": "16", "y": str(y + 24), "font-size": "19"})
        label.text = title
        values = records[title]
        metrics = ET.SubElement(canvas, f"{{{SVG}}}text", {
            "x": str(width - 16), "y": str(y + 24), "font-size": "14", "text-anchor": "end",
        })
        metrics.text = (f"Hump {values['protrusion below common skin mm']:.2f} mm   ·   "
                        f"Floor {values['floor thickness mm']:.2f} mm   ·   "
                        f"Full-travel air {values['full travel battery air mm']:.2f} mm")
        dims = source.get("viewBox")
        left, top, inner_w, inner_h = (map(float, dims.split()) if dims else
                                       (0, 0, float(source.get("width")), float(source.get("height"))))
        scale = min((width - 32) / inner_w, (panel_height - 42) / inner_h)
        tx = (width - inner_w * scale) / 2 - left * scale
        ty = y + 32 - top * scale
        clip = ET.SubElement(canvas, f"{{{SVG}}}clipPath", {"id": f"panel-{idx}"})
        ET.SubElement(clip, f"{{{SVG}}}rect", {
            "x": "16", "y": str(y + 32), "width": str(width - 32), "height": str(panel_height - 42),
        })
        region = ET.SubElement(canvas, f"{{{SVG}}}g", {"clip-path": f"url(#panel-{idx})"})
        panel = ET.SubElement(region, f"{{{SVG}}}g", {"transform": f"translate({tx} {ty}) scale({scale})"})
        for element in source:
            if element.tag == f"{{{SVG}}}text":
                element.set("x", str(tx + scale * float(element.get("x", 0))))
                element.set("y", str(ty + scale * float(element.get("y", 0))))
                element.set("font-size", str(scale * float(element.get("font-size", 1.2))))
                canvas.append(element)
            else:
                panel.append(element)
    ET.ElementTree(canvas).write(path, encoding="unicode")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accepted", type=Path)
    parser.add_argument("v068", type=Path)
    parser.add_argument("integrated", type=Path)
    parser.add_argument("covers", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    dimensions = {}
    for hand in ("Left", "Right"):
        cover = cq.importers.importStep(str(args.covers / f"Hojicha44-{hand}-cover.step")).val()
        sections, views, records = [], [], {}
        for title, src in zip(VERSIONS, (args.accepted, args.v068, args.integrated)):
            tub = cq.importers.importStep(str(src / f"{hand}-LiPol.step")).val()
            sections.append(ET.parse(src / f"{hand}-LiPol-section.svg").getroot())
            render = args.output / f"{hand}-{title.replace(' ', '-')}.svg"
            cq.exporters.export(tub, str(render), opt={"width": 900, "height": 450,
                    "projectionDir": (1, -1, -1), "showAxes": False, "showHidden": False})
            projection = ET.parse(render).getroot()
            if views:
                # CadQuery scales each export to fit its own bounds. Reuse
                # the accepted shell's camera transform to compare sizes.
                projection[0].attrib["transform"] = views[0][0].attrib["transform"]
            views.append(projection)
            record = measurements(tub, cover, hand)
            data = json.loads((src / "clearance.json").read_text())[hand]
            case = data.get("mockups", data)["LiPol"]
            records[title] = record | {"full travel battery air mm": case["min_air_after_stack_tolerance_mm"]}
        dimensions[hand] = records
        stack_images(args.output / f"{hand}-sections.svg", sections, records, 960, 350)
        stack_images(args.output / f"{hand}-underside.svg", views, records, 920, 486)
    (args.output / "dimensions.json").write_text(json.dumps(dimensions, indent=2) + "\n")


if __name__ == "__main__":
    main()
