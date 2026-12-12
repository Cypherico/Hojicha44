#!/usr/bin/env python3
"""Check both integrated carrier assemblies against the LP272247 case solids."""
import argparse
from pathlib import Path
import re
import sys

import cadquery as cq
import numpy as np

from battery_clearance import wire_route
from check_component_fit import plate_overlap, REPO
import params as P

sys.path.insert(0, str(REPO / "pcb/generators"))
from audit_silk import footprints


# Maximum installed envelopes in millimetres, including assembly allowance.
# Existing key sockets, encoder, and TRRS retain their baseline positions.
COMPONENTS = {
    "U101": (10.60, 15.60, 2.20), "U102": (5.15, 5.15, .95),
    "U103": (2.65, 1.15, .65), "U104": (6.25, 5.05, 1.90),
    "L101": (2.20, 1.80, 1.10), "Y101": (3.40, 1.65, .95),
    "SW102": (6.20, 6.20, 2.85), "SW103": (6.20, 6.20, 2.85),
    "J102": (7.00, 4.60, 4.35),
    "J103": (7.70, 4.00, 7.00),  # engaged pogo cable head
    "D123": (1.10, .70, .55), "U1": (3.05, 3.05, 1.30),
    "D1": (4.00, 1.85, 1.45), "D2": (4.00, 1.85, 1.45),
    "C101": (1.10, .60, .58), "C102": (1.10, .60, .58),
    "C110": (1.80, 1.00, .95), "C111": (1.80, 1.00, .95),
    "C112": (1.80, 1.00, .95), "C113": (1.80, 1.00, .95),
    "R6": (3.40, 1.80, .90), "NT101": (1.15, .65, .05),
}

MAX_CARRIER = 1.20
EPSILON = 1e-6


def box(x, y, z, width, depth, height, rotation=0):
    solid = cq.Solid.makeBox(width, depth, height, (-width / 2, -depth / 2, z))
    return solid.rotate((0, 0, 0), (0, 0, 1), rotation).translate((x, y, 0))


def sweep(x, y, z, width, depth, height, rotation=0):
    return box(x, y, z - P.POWER_Z_TRAVEL,
               width, depth, height + P.POWER_Z_TRAVEL, rotation)


def component_gauges(board):
    for ref, x, stored_y, rotation, block in footprints(board):
        if ref in ("ENC101", "J104") or re.fullmatch(r"SW\d{1,2}|D10\d|D11\d|D12[01]", ref):
            continue
        y = -stored_y
        if ref == "J101":
            # GCT USB4805 body and installed shell stakes. The mating gauge
            # includes the full standard 12.35 x 6.50 mm overmold.
            yield "USB shield", sweep(x, y - 4.2, 3.90, 9.67, 8.60, 4.00)
            yield "USB support", sweep(x, y - 6.1, 0, 9.57, 4.05, 5.65)
            yield "USB plug", sweep(x, y + 14.35, 2.55, 12.35, 25.0, 6.70)
            yield "USB stakes", sweep(x, y - 4.35, -1.50, 9.85, 6.10, 1.50)
            continue
        if ref == "SW101":
            yield "slide switch", sweep(x, y, 0, 8.80, 3.80, 3.90)
            yield "slide actuator", sweep(x, y, 3.20, 4.10, 1.90, 3.00)
            continue
        if ref in COMPONENTS:
            width, depth, height = COMPONENTS[ref]
        elif ref.startswith("RN"):
            width, depth, height = 1.10, 1.10, .52
        elif ref.startswith("R"):
            width, depth, height = 1.80, 1.00, .65
        elif ref.startswith("C"):
            width, depth, height = 1.80, 1.00, 1.02
        elif ref.startswith("Q"):
            width, depth, height = 3.05, 3.05, 1.30
        else:
            raise ValueError(f"No mechanical envelope for {ref}")
        back = re.search(r'\(layer "([FB])\.Cu"\)', block)[1] == "B"
        yield ref, sweep(x, y, -MAX_CARRIER - height if back else 0,
                         width, depth, height, rotation)


def file_solid(path):
    return cq.importers.importStep(str(path)).val()


def check_half(half, carrier, cover, battery_dir):
    tub = file_solid(battery_dir / f"{half}-LiPol.step")
    adapter_x, adapter_y = (123.0 if half == "Left" else 2 * P.MIRROR_AX - 123.0), 7.0
    # Fixed to the tub. Includes ACH pair, insulated solder joints and tape.
    adapter = box(adapter_x, adapter_y, P.FLOOR_Z, 12.20, 12.85, 2.76)
    fixtures = {"cover": cover, "tub": tub, "adapter": adapter}
    failed = []
    gauges = list(component_gauges(carrier))
    for name, shape in [*gauges, ("adapter", adapter)]:
        overlaps = {"plate": plate_overlap(shape, half)}
        overlaps.update({other: shape.intersect(solid).Volume()
                         for other, solid in fixtures.items() if name != other})
        for other, volume in overlaps.items():
            if volume > EPSILON:
                failed.append(f"{name} intersects {other} by {volume:.4f} mm³")

    start = (81.5 if half == "Left" else 2 * P.MIRROR_AX - 81.5, -25.5)
    with np.load(battery_dir / f"{half}-clearance.npz") as grid:
        corridor = wire_route(grid["x"], grid["y"], grid["ceiling"], start,
                              (adapter_x, adapter_y - 3.5))
    if corridor is None:
        failed.append("no floor corridor for the insulated 2.8 × 1.1 mm lead bundle")
    gap = -MAX_CARRIER - P.POWER_Z_TRAVEL - adapter.BoundingBox().zmax
    if gap < .25:
        failed.append(f"Adapter to carrier clearance is {gap:.2f} mm")
    print(f"{half}: {len(gauges)} swept envelopes, adapter gap {gap:.2f} mm"
          + (f", lead corridor {corridor['floor_route_mm']:.2f} mm" if corridor else ""),
          flush=True)
    for issue in failed:
        print(f"  {issue}", flush=True)
    return not failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board_dir", type=Path)
    parser.add_argument("cover_dir", type=Path)
    parser.add_argument("battery_dir", type=Path)
    args = parser.parse_args()
    results = []
    for half in ("Left", "Right"):
        stem = f"Hojicha44-{half}"
        results.append(check_half(
            half, args.board_dir / f"{stem}-Integrated.kicad_pcb",
            file_solid(args.cover_dir / f"{stem}-cover.step"), args.battery_dir,
        ))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
