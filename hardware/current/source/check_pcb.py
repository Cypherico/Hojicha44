import json
import re
import sys
from pathlib import Path

from shapely.geometry import LineString, Point
from shapely.ops import polygonize
from verify import check_hardware
from verify_cam import check_assembly, check_cam, usb_geometry

v = Path(sys.argv[1])
result = {}
for h in ["Left", "Right"]:
    name = "Hojicha44-Integrated-" + h
    pcb = v / "KiCad" / (name + ".kicad_pcb")
    cam = v / "Bare-PCB" / h
    d = result[h] = {}
    d["nets"] = check_hardware(v / "KiCad", h, "0.7.7-fit")
    d["usb"] = usb_geometry(pcb)
    d["CAM"] = check_cam(cam, name, h, "0.7.7-fit")
    d["assembly"] = check_assembly(v / "KiCad" / name, v / "PCBA" / h, h, cam)
    for t in ["DRC", "ERC"]:
        data = json.load(open(v / "Verification" / f"{h}-{t}.json"))
        assert not any(
            data.get(k) for k in ["violations", "schematic_parity", "unconnected_items"]
        )
        assert not any(s["violations"] for s in data.get("sheets", []))
    prev = None
    lines = []
    for a, b, op in re.findall(
        r"X([-\d]+)Y([-\d]+)D0([12])\*", next(cam.glob("*.gm1")).read_text()
    ):
        p = (int(a) / 1e6, int(b) / 1e6)
        if op == "1":
            assert prev is not None
            lines.append(LineString([prev, p]))
        prev = p
    outer, slot = sorted(polygonize(lines), key=lambda p: -p.area)
    assert len(outer.interiors) == 1 and abs(slot.area - 30.75) < 0.2
    d["passage_mm"] = slot.bounds
    dr = next(cam.glob("*NPTH.drl")).read_text()
    drills = {int(n): float(w) for n, w in re.findall(r"T(\d+)C([\d.]+)", dr)}
    holes = []
    for row in dr.splitlines():
        if re.fullmatch(r"T\d+", row):
            dia = drills[int(row[1:])]
        if row.startswith("X"):
            pos = Point(*map(float, row[1:].split("Y")))
            assert (
                outer.contains(pos) and outer.boundary.distance(pos) > dia / 2 + 0.15
            ), (pos, dia)
            if dia == 3.2:
                holes.append((pos.x, pos.y, outer.boundary.distance(pos)))
    assert len(holes) == 2 and min(a[2] for a in holes) >= 4
    d["tooling_xy_and_edge_mm"] = holes
    print(h, d["assembly"], d["usb"], holes)
(v / "Verification/board.json").write_text(json.dumps(result, indent=2) + "\n")
