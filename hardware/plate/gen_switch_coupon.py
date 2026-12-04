#!/usr/bin/env python3
"""Generate a millimetre DXF cut coupon for Choc clip qualification."""
import itertools
from pathlib import Path

OUTPUT = Path(__file__).parent / "coupons/choc-v1.dxf"


def rectangle(layer, cx, cy, width, height):
    corners = [(cx + x * width / 2, cy + y * height / 2)
               for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return [0, "LWPOLYLINE", 100, "AcDbEntity", 8, layer,
            100, "AcDbPolyline", 90, 4, 70, 1,
            *itertools.chain.from_iterable((10, x, 20, y) for x, y in corners)]


data = [0, "SECTION", 2, "HEADER", 9, "$ACADVER", 1, "AC1015",
        9, "$INSUNITS", 70, 4, 0, "ENDSEC", 0, "SECTION", 2, "ENTITIES"]
data.extend(rectangle("OUTLINE", 41, 14, 82, 28))
for index, size in enumerate((13.9, 14.0, 14.1, 14.2)):
    data.extend(rectangle("CUTOUT", 12.5 + 19 * index, 14, size, size))
data.extend((0, "ENDSEC", 0, "EOF"))
OUTPUT.write_text("\n".join(map(str, data)) + "\n")
