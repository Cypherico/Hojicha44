"""Find legal local assembly positions in the fixed controller bay."""
import math
import re

from audit_silk import split_top
from specctra import translate


def courtyard(text, x, y, angle):
    points = []
    for kind, item in split_top(text):
        if kind not in {"fp_rect", "fp_line", "fp_poly"} or '"F.CrtYd"' not in item:
            continue
        points.extend(translate(x, y, angle, float(dx), float(dy))
                      for dx, dy in re.findall(r"\((?:start|end|xy) ([-.\d]+) ([-.\d]+)\)", item))
    for kind, item in split_top(text):
        if kind == "fp_circle" and '"F.CrtYd"' in item:
            center, edge = (tuple(map(float, re.search(rf"\({f} ([-.\d]+) ([-.\d]+)\)", item).groups()))
                            for f in ("center", "end"))
            radius = math.dist(center, edge)
            xx, yy = translate(x,y,angle,*center)
            points.extend(((xx-radius, yy-radius), (xx+radius, yy+radius)))
    if not points:
        return None
    xs, ys = zip(*points)
    return min(xs), min(ys), max(xs), max(ys)


def legal(box, obstacles, inside):
    a, b, c, d = box
    if not all(inside(x, y) for x, y in ((a,b), (c,b), (c,d), (a,d))):
        return False
    return all(c + 0.05 < x0 or x1 + 0.05 < a or d + 0.05 < y0 or y1 + 0.05 < b
               for x0, y0, x1, y1 in obstacles)


def place_near(ref, source, center, angle, obstacles, inside, search=6):
    bounds = courtyard(source, 0, 0, angle)
    if bounds is None:
        raise ValueError(f"{ref} needs a courtyard")
    x, y = center
    candidates = sorted(((dx / 2, dy / 2) for dx in range(-2*search, 2*search+1)
                         for dy in range(-2*search, 2*search+1)),
                        key=lambda off: math.hypot(*off))
    for dx, dy in candidates:
        xx, yy = x + dx, y + dy
        box = tuple(v + (xx if i % 2 == 0 else yy) for i, v in enumerate(bounds))
        if legal(box, obstacles, inside):
            obstacles.append(box)
            return xx, yy
    raise ValueError(f"{ref}: no legal placement within {search} mm of {center}")
