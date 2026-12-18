"""Inspect actual KiCad flash-only solder mask/paste plots with Excellon drills."""
import csv
import math
import re
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

from shapely.geometry import LineString, Point, Polygon, box
from shapely.affinity import rotate, translate


def flashes(path):
    text = path.read_text()
    if "%FSLAX46Y46" not in text or "%MOMM" not in text or re.search(r"G36|%LPC|D01\*", text):
        raise ValueError(f"{path}: expected absolute metric positive flashes")
    apertures = {}
    for tool, shape, values in re.findall(r"%ADD(\d+)(\w+),([^*]+)\*%", text):
        p = [float(value) for value in values.split("X")]
        if shape == "C":
            instance = Point(0, 0).buffer(p[0] / 2)
        elif shape == "R":
            x, y = p
            instance = box(-x / 2, -y / 2, x / 2, y / 2)
        elif shape == "O":
            x, y = p
            radius = min(x, y) / 2
            instance = LineString([(radius - x/2, radius - y/2), (x/2 - radius, y/2 - radius)]).buffer(radius)
        elif shape == "RoundRect" and len(p) == 10 and p[-1] == 0:
            instance = Polygon(list(zip(p[1:9:2], p[2:9:2]))).buffer(p[0])
        else:
            raise ValueError(f"{path}: unsupported aperture {shape}")
        apertures[tool] = instance

    result = []
    ref = ""
    for line in text.splitlines():
        if line.startswith("%TD"):
            ref = ""
        elif match := re.fullmatch(r"%TO.C,([^*]+)\*%", line):
            ref = match[1]
        elif match := re.fullmatch(r"D(\d+)\*", line):
            instance = apertures[match[1]]
        elif match := re.fullmatch(r"X(-?\d+)Y(-?\d+)D03\*", line):
            result.append((ref, translate(instance, int(match[1]) / 1e6, int(match[2]) / 1e6)))
    if not result or len(result) != text.count("D03*"):
        raise ValueError(f"{path}: missed solder mask or paste flashes")
    return result


def plots(directory, suffix):
    (path,) = directory.glob(f"*.{suffix}")
    return flashes(path)


def by_component(apertures):
    refs = defaultdict(list)
    for ref, shape in apertures:
        refs[ref].append(shape)
    return refs


def via_map(cam_dir):
    (path,) = cam_dir.glob("*-PTH.drl")
    data = path.read_text()
    tools = {key for key, size in re.findall(r"(?m)^(T\d+)C([.\d]+)$", data) if float(size) == .25}
    holes = []
    for tool, lines in re.findall(r"(?m)^(T\d+)\n((?:[XY].*\n)+)", data):
        if tool in tools:
            holes.extend((float(x), float(y)) for x, y in
                         re.findall(r"(?m)^X(-?[.\d]+)Y(-?[.\d]+)$", lines))
    if not holes or len(holes) != len(set(holes)):
        raise ValueError(f"{path}: missing or duplicated via sites")

    mask = {face: plots(cam_dir, f"g{letter}s") for face, letter in (("top", "t"), ("bottom", "b"))}
    paste = {face: plots(cam_dir, f"g{letter}p") for face, letter in (("top", "t"), ("bottom", "b"))}
    (ipc,) = cam_dir.glob("*.d356")
    vias = []
    lands = []
    for line in ipc.read_text().splitlines():
        ref = line[20:26].strip()
        if ref == "VIA" and "D0098P" in line:
            loc = re.search(r"X([+-]\d+)Y([+-]\d+)", line)
            vias.append(((int(loc[1]) * .00254, int(loc[2]) * .00254), line[3:17].strip()))
        elif line.startswith("327"):
            match = re.search(r"X([+-]\d+)Y([+-]\d+)X(\d+)Y(\d+)R(\d+)", line)
            if not match:
                raise ValueError(f"{ipc}: unsupported surface land: {line}")
            x, y, width, height = (int(value) * .00254 for value in match.groups()[:4])
            angle = int(match[5])
            if height:
                shape = rotate(box(-width/2, -height/2, width/2, height/2), -angle)
            else:
                shape = Point(0, 0).buffer(width/2)
            lands.append((ref, line[27:31].strip(), line[3:17].strip(), translate(shape, x, y)))
    if len(vias) != len(holes):
        raise ValueError(f"{path}: via count differs from IPC-D-356")
    for x, y in sorted(holes):
        point = Point(x, y)
        (net,) = [net for loc, net in vias if math.dist(loc, (x, y)) <= .0025]
        faces = [face for face, shapes in mask.items() if any(shape.distance(point) < .125 for _, shape in shapes)]
        exposed_refs = sorted({ref for shapes in paste.values() for ref, shape in shapes
                               if shape.distance(point) < .125})
        # IPC rectangular land envelopes are conservative near rounded
        # corners. The separate mask/paste classification uses exact flashes.
        land_ids = sorted({f"{ref}.{pad}" for ref, pad, land_net, land in lands
                           if land_net == net and land.distance(point) < .127})
        purpose = ("solder_land" if exposed_refs else "opened_land" if faces else "covered_interconnect")
        yield {
            "x_mm": x, "y_mm": y, "finished_drill_mm": .25, "net": net,
            "ipc_land_candidates": " ".join(land_ids), "purpose": purpose,
            "mask_openings": " ".join(faces), "paste_components": " ".join(exposed_refs),
            "process": "resin fill, planarize, copper cap both sides",
        }


def socket_registration(raw_positions, top, bottom):
    top_refs = by_component(top)
    bottom_refs = by_component(bottom)
    with raw_positions.open(newline="") as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
    machine = []
    sockets = []
    for row in rows:
        ref = row["Ref"]
        is_socket = re.fullmatch(r"SW_[LR]\d\d", ref)
        if not is_socket:
            machine.append(row)
            continue
        if ref in top_refs or len(bottom_refs.get(ref, ())) != 2:
            raise ValueError(f"{ref}: expected two bottom-only socket apertures")
        a, b = [shape.centroid for shape in bottom_refs[ref]]
        sockets.append({
            "ref": ref, "side": "bottom", "aperture1_x_mm": round(a.x, 6),
            "aperture1_y_mm": round(a.y, 6), "aperture2_x_mm": round(b.x, 6),
            "aperture2_y_mm": round(b.y, 6),
        })
    if len(sockets) != 21:
        raise ValueError("Expected 21 bottom hotswap sockets on each half")
    return reader.fieldnames, machine, sockets


def csv_file(path, fields, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def export(cam_dir, assembly_dir, half):
    raw = assembly_dir / f"{half}-positions.raw.csv"
    top, bottom = plots(cam_dir, "gtp"), plots(cam_dir, "gbp")
    fields, rows, sockets = socket_registration(raw, top, bottom)
    csv_file(assembly_dir / f"{half}-positions.csv", fields, rows)
    csv_file(assembly_dir / f"{half}-manual-sockets.csv", sockets[0].keys(), sockets)
    raw.unlink()

    mapping = list(via_map(cam_dir))
    csv_file(cam_dir / "Via-Treatment.csv", mapping[0].keys(), mapping)
    # Absolute Gerber coordinates. The bottom view is mirrored for inspection.
    shapes = top + bottom
    x0, y0 = (min(shape.bounds[i] for _, shape in shapes) - 5 for i in (0, 1))
    x1, y1 = (max(shape.bounds[i] for _, shape in shapes) + 5 for i in (2, 3))
    for face, apertures in (("top", top), ("bottom", bottom)):
        def display(x, y):
            return (x - x0 if face == "top" else x1 - x), y1 - y

        elements = []
        for ref, shape in apertures:
            coords = " ".join(f"{x:.3f},{y:.3f}" for x, y in
                              (display(*coord) for coord in shape.exterior.coords))
            elements.append(f'<polygon points="{coords}" fill="{("#cf864e" if ref.startswith("SW_") else "#a6bce0")}"/>')
        for row in rows:
            if row["Side"] != face:
                continue
            x, y = display(float(row["PosX"]), float(row["PosY"]))
            elements.append(f'<circle cx="{x}" cy="{y}" r="0.65" fill="#153562"/>')
            elements.append(f'<text x="{x+0.8}" y="{y}" font-size="1.7">{escape(row["Ref"])}</text>')
        for socket in sockets if face == "bottom" else []:
            x, y = display(socket["aperture1_x_mm"], socket["aperture1_y_mm"])
            elements.append(f'<text x="{x}" y="{y-1.8}" font-size="1.7">{socket["ref"]} manual</text>')
        (assembly_dir / f"{half}-{face}-placement-review.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x1-x0:.3f} {y1-y0:.3f}">'
            + "".join(elements) + "</svg>\n")
