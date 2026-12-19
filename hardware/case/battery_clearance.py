#!/usr/bin/env python3
"""Map battery clearance and export CAD screening gauges for both halves.

Use the case CAD environment and Shapely 2.2.0. The map screens placements
at 0.5 mm XY and 5° angular increments. STEP gauges are checked separately
against the tub and swept component envelope bounds.
"""
import argparse
from collections import defaultdict
from dataclasses import dataclass, replace
import heapq
import json
import math
from pathlib import Path
import re
import sys

import cadquery as cq
import numpy as np
from scipy import ndimage, signal
from shapely import intersects_xy
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.ops import unary_union

import gen_case
import params as P

ROOT = Path(gen_case.REPO)
sys.path.insert(0, str(ROOT / "pcb/generators"))
from audit_silk import footprints
from check_board import committed_pads

GRID = 0.5
XY_MARGIN = 0.65  # 0.40 travel plus 0.25 relative placement/fabrication
CASE_MARGIN = 0.25
SIDE_MARGIN = 0.5  # per edge, provisional pack insertion clearance
REFERENCE_CAP_TOP_Z = 11.14
INSULATION_MM = 0.25  # 0.125 mm each side
ADHESIVE_MM = 0.20
VERTICAL_TOLERANCE_MM = 0.25
AIR_MM = 0.35
STACK_ALLOWANCE = INSULATION_MM + ADHESIVE_MM + VERTICAL_TOLERANCE_MM + AIR_MM
EXPANSION_MM = 0.30  # CAD design reserve only, supplier limit pending
EXTRA_AIR_MM = 0.20  # production design reserve beyond the installation stack
SENSITIVITY_MM = (3.00, 3.10, 3.20, 3.30, 3.40)
PACK_NAME = "LiPol"
LEFT_CENTER = (56.0, -18.5)
LEFT_ANGLE = -15.0
LEFT_FEET = ((5.0, 28.0), (92.0, 33.0), (8.0, -18.0), (124.0, -40.0))


@dataclass(frozen=True)
class Obstacle:
    ref: str
    plan: Polygon
    z: float


@dataclass(frozen=True)
class PackFit:
    envelope: tuple[float, float, float]
    floor: float
    protrusion_limit: float
    keycap_height_limit: float


LEGACY_FIT = PackFit((48.0, 22.5, 3.20), -6.75, 2.10, 19.99)
# FD_2247_73 limits the standard body to 3.00 mm. This is a hard
# procurement limit for the protected, factory-sensored assembly. Its
# finished drawing and lead fit still require supplier confirmation.
INTEGRATED_FIT = PackFit((48.0, 22.5, 3.00), -6.30, 1.65, 19.54)


def outline(poly):
    return list(poly.exterior.coords)[:-1]


def switch_shapes():
    model = ROOT / "pcb/kicad/Hojicha44.3dshapes/SW_Hotswap_Kailh_Choc_V1.wrl"
    for block in re.findall(r"point\s*\[([^\]]+)\]", model.read_text()):
        points = np.fromstring(block.replace(",", " "), sep=" ").reshape(-1, 3) * 2.54
        if points[:, 2].min() >= -1.20:
            continue
        plan = MultiPoint(points[:, :2]).convex_hull
        if plan.geom_type == "Polygon":
            yield plan, points[:, 2].min() - (P.PCB_THICK_MAX - 1.20) - 0.10


def moving_geometry(half, path=None):
    path = path or ROOT / "pcb/kicad" / f"Hojicha44-{half}.kicad_pcb"
    pcb = Polygon(gen_case.read_pcb_outline(path))
    shapes = [Obstacle("PCB", pcb.buffer(XY_MARGIN), -P.PCB_THICK_MAX)]
    pins = defaultdict(list)
    for ref, _, x, y, hw, hh, _, _, layers, *_, kind in committed_pads(path):
        if kind == "thru_hole" or '"B.Cu"' in layers:
            pins[ref].append(Point(x, -y).buffer(math.hypot(hw, hh) + 0.15))
    switch = list(switch_shapes())
    if not (switch and min(z for _, z in switch) < -3.0):
        raise ValueError("Missing socket VRML geometry")
    for ref, x, y, angle, block in footprints(path):
        if re.fullmatch(r"SW_[LR]\d{2}", ref):
            for plan, z in switch:
                placed = translate(rotate(plan, angle, origin=(0, 0)), x, -y)
                shapes.append(Obstacle(ref + " socket/switch", placed.buffer(XY_MARGIN), z))
            depth = 3.57
        elif re.fullmatch(r"D_[LR]\d{2}", ref):
            # SOD-123 terminal span from check_component_fit.py. This circular
            # envelope also covers package rotation and solder at either end.
            center = unary_union(pins[ref]).centroid
            shapes.append(Obstacle(ref, center.buffer(math.hypot(3.95, 1.80) / 2 + XY_MARGIN),
                                   -P.PCB_THICK_MAX - 1.40))
            continue
        elif re.fullmatch(r"R_[LR]12", ref) and '(layer "B.Cu")' in block:
            # Conservative 2010 terminal outline and 0.7 mm maximum body
            # height plus 0.1 mm for solder and installation variation.
            plan = translate(rotate(box(-3.05, -1.45, 3.05, 1.45), angle, origin=(0, 0)), x, -y)
            shapes.append(Obstacle(ref, plan.buffer(XY_MARGIN), -P.PCB_THICK_MAX - .8))
            continue
        elif re.fullmatch(r"C_[LR](?:2|1[23])", ref) and '(layer "B.Cu")' in block:
            # Use the maximum body height (C2 is the larger part)
            # plus 0.10 mm solder/standoff and a conservative terminal outline.
            height = 1.05 if ref.endswith(("L2", "R2")) else 1.0
            plan = translate(rotate(box(-1.15, -.55, 1.15, .55), angle, origin=(0, 0)), x, -y)
            shapes.append(Obstacle(ref, plan.buffer(XY_MARGIN), -P.PCB_THICK_MAX - height))
            continue
        elif ref.startswith("ENC_"):
            depth = 3.70
        elif "PWR1" in ref:
            depth = P.POWER_LEAD_MAX
        elif ref.startswith("J_"):
            depth = 3.65
        elif ref.startswith("U_"):
            # Through-hole module socket, including lead/solder allowance.
            depth = 3.65
        elif ref in pins:
            if '(layer "B.Cu")' not in block:
                raise ValueError(f"Unclassified through-hole obstruction: {ref}")
            depth = P.PCB_THICK_MAX + 1.60
        else:
            continue
        groups = pins[ref]
        if groups:
            plan = unary_union(groups).buffer(XY_MARGIN)
            shapes.append(Obstacle(ref + " joints", plan, -depth))
    return shapes


def fixed_clearance(tub, xx, yy, ceiling):
    """Rasterize lower case surfaces into a lowest overhead Z field."""
    vertices, faces = tub.tessellate(0.05)
    coords = np.array([v.toTuple() for v in vertices])
    xs, ys = xx[0], yy[:, 0]
    for indices in faces:
        triangle = coords[list(indices)]
        if triangle[:, 2].max() <= P.FLOOR_Z + 0.0001:
            continue
        lower, upper = triangle.min(axis=0), triangle.max(axis=0)
        i0, i1 = xs.searchsorted([lower[0], upper[0] + 1e-9])
        j0, j1 = ys.searchsorted([lower[1], upper[1] + 1e-9])
        if i0 == i1 or j0 == j1:
            continue
        a, b, c = triangle
        u, v = b - a, c - a
        determinant = u[0]*v[1] - u[1]*v[0]
        if abs(determinant) < 1e-10:
            continue
        region = np.s_[j0:j1, i0:i1]
        dx, dy = xx[region] - a[0], yy[region] - a[1]
        s = (dx*v[1] - dy*v[0]) / determinant
        t = (u[0]*dy - u[1]*dx) / determinant
        inside = (s >= -1e-8) & (t >= -1e-8) & (s + t <= 1 + 1e-8)
        height = a[2] + s*u[2] + t*v[2]
        field = ceiling[region]
        np.minimum(field, np.where(inside, height, np.inf), out=field)


def map_height(tub, info, obstacles):
    cavity = Polygon(info["cav_poly"]).buffer(-CASE_MARGIN)
    skin = Polygon(info["skin"]).buffer(-P.BATTERY_WALL - CASE_MARGIN)
    area = cavity.intersection(skin)
    x0, y0, x1, y1 = area.bounds
    xx, yy = np.meshgrid(np.arange(math.floor(x0), x1, GRID),
                         np.arange(math.floor(y0), y1, GRID))
    ceiling = np.full(xx.shape, P.PLATE_UNDER - P.POWER_Z_TRAVEL)
    fixed_clearance(tub, xx, yy, ceiling)
    # CAD tessellation is an approximation and small XY registration or
    # printer drift must not turn an edge sample into a clearance claim.
    ceiling = ndimage.minimum_filter(ceiling, size=3)
    for part in obstacles:
        hit = intersects_xy(part.plan, xx, yy)
        ceiling[hit] = np.minimum(ceiling[hit], part.z - P.POWER_Z_TRAVEL)
    ceiling[~intersects_xy(area, xx, yy)] = np.nan
    return xx, yy, ceiling


def screen(xx, yy, ceiling, length, width, thickness):
    options = []
    for angle in range(0, 180, 5):
        local = rotate(box(-length / 2, -width / 2, length / 2, width / 2),
                       angle, origin=(0, 0))
        sides = max(max(abs(local.bounds[0]), local.bounds[2]),
                    max(abs(local.bounds[1]), local.bounds[3]))
        offsets = np.arange(-math.ceil(sides / GRID), math.ceil(sides / GRID) + 1) * GRID
        offsets_x, offsets_y = np.meshgrid(offsets, offsets)
        # Check cells touched by the envelope, including the square cell
        # half-diagonal so the coarse alignment cannot miss boundary cells.
        mask = intersects_xy(local.buffer(GRID / math.sqrt(2)), offsets_x, offsets_y)
        outside = signal.fftconvolve(~np.isfinite(ceiling), mask, mode="same")
        valid = (outside < 0.5)
        # FFT padding outside the grid is zero. Require the entire mask to
        # be inside the grid explicitly, rather than treating the border as air.
        count = signal.fftconvolve(np.ones(ceiling.shape), mask, mode="same")
        valid &= count > mask.sum() - 0.5
        for z in np.unique(ceiling[np.isfinite(ceiling)].round(2))[::-1]:
            bad = signal.fftconvolve(np.nan_to_num(ceiling, nan=-100) < z - 0.005,
                                     mask, mode="same")
            good = valid & (bad < 0.5)
            if not good.any():
                continue
            # Prefer interior locations with additional lateral placement freedom.
            ij = np.unravel_index(ndimage.distance_transform_edt(good).argmax(), good.shape)
            plan = translate(local, xx[ij], yy[ij])
            drop = max(0.0, P.FLOOR_Z + thickness + EXPANSION_MM + STACK_ALLOWANCE - z)
            options.append((drop, float(xx[ij]), float(yy[ij]), angle, plan))
            break
    return sorted(options, key=lambda option: option[:4])


def verify_pose(tub, obstacles, thickness, option):
    drop, x, y, angle, plan = option
    near = [(part.z - P.POWER_Z_TRAVEL, part.ref) for part in obstacles
            if part.plan.intersects(plan)]
    upper, closest = min(near, default=(P.PLATE_UNDER - P.POWER_Z_TRAVEL, "plate"))
    # Round the recess upward to the next 0.05 mm.
    drop = math.ceil(max(drop, P.FLOOR_Z + thickness + EXPANSION_MM + STACK_ALLOWANCE - upper, 0)
                     * 20 - 1e-6) / 20
    floor = P.FLOOR_Z - drop
    top = floor + thickness + EXPANSION_MM + STACK_ALLOWANCE
    cut = gen_case.prism(outline(plan), floor, P.FLOOR_Z + 0.02) if drop else None
    test_tub = tub.cut(cut) if cut else tub
    gauge = gen_case.prism(outline(plan), floor, top)
    if gauge.intersect(test_tub).Volume() > 1e-5 or top > upper + 1e-6:
        return None
    return {
        "x": x, "y": y, "angle_deg": angle, "protrusion_mm": drop,
        "floor_z": floor, "pack_stack_top_z": top,
        "min_air_after_stack_tolerance_mm": round(upper - top + AIR_MM, 2),
        "limiting_obstruction": closest, "moving_upper_z": upper,
    }, plan


def wire_route(xx, yy, ceiling, lead, edge):
    """Find a floor-level routing corridor for a flat 2.8 × 1.1 mm wire bundle."""
    z_limit = P.FLOOR_Z + 1.1 + 0.25  # bundle height plus vertical placement tolerance
    clear = ndimage.minimum_filter(np.nan_to_num(ceiling, nan=-100), size=7) >= z_limit

    def grid(pt):
        return round((pt[1] - yy[0, 0]) / GRID), round((pt[0] - xx[0, 0]) / GRID)

    start, stop = grid(lead), grid(edge)
    if not clear[start] or not clear[stop]:
        return None
    queue = [(0.0, 0.0, start)]
    parents = {}
    distances = {start: 0.0}
    while queue:
        _, distance, position = heapq.heappop(queue)
        if position == stop:
            points = [position]
            while points[-1] != start:
                points.append(parents[points[-1]])
            plan = LineString([(float(xx[p]), float(yy[p])) for p in reversed(points)])
            return {"floor_route_mm": round(plan.length, 2),
                    "waypoints_mm": list(plan.simplify(0.05).coords)}
        if distance != distances[position]:
            continue
        i, j = position
        for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1),
                       (-1, -1), (-1, 1), (1, -1), (1, 1)):
            next_position = i + di, j + dj
            if not (0 <= i + di < clear.shape[0] and 0 <= j + dj < clear.shape[1]):
                continue
            if not (clear[next_position] and clear[i + di, j] and clear[i, j + dj]):
                continue
            estimate = distance + GRID * math.hypot(di, dj)
            if estimate >= distances.get(next_position, math.inf):
                continue
            distances[next_position] = estimate
            parents[next_position] = position
            remaining = GRID * math.dist(next_position, stop)
            heapq.heappush(queue, (estimate + remaining, estimate, next_position))
    return None


def largest_rectangles(xx, yy, ceiling):
    """Largest axis-aligned grid rectangles at the stated Z thresholds."""
    result = {}
    for height in (1.0, 1.8, 2.4, 2.93, 3.4, 4.0):
        grid = ceiling - P.FLOOR_Z >= height - 1e-6
        runs = np.zeros(ceiling.shape[1], dtype=int)
        largest = (0, 0, 0, 0, 0)
        for row, available in enumerate(grid):
            runs = np.where(available, runs + 1, 0)
            active = []
            for column, depth in enumerate((*runs, 0)):
                start = column
                while active and active[-1][1] > depth:
                    start, previous = active.pop()
                    span = column - start
                    largest = max(largest, (previous * span, span, previous, row, start))
                if not active or active[-1][1] < depth:
                    active.append((start, depth))
        area, width, length, row, column = largest
        if area:
            result[str(height)] = {
                "size_mm": [width * GRID, length * GRID],
                "first_cell_center_mm": [float(xx[row, column]),
                                         float(yy[row - length + 1, column])],
            }
    return result


def make_mockup(out, half, tub, info, obstacles, field, fit, board, *, integrated=False):
    # Resolve from PCB presence so a parameterized integrated trial still
    # receives the same CAD gauge and tolerance checks.
    name = PACK_NAME
    length, width, thickness = fit.envelope
    x, y = LEFT_CENTER
    angle = LEFT_ANGLE
    if half == "Right":
        x, angle = 2 * P.MIRROR_AX - x, 180 - angle

    def place(shape):
        return translate(rotate(shape, angle, origin=(0, 0)), x, y)

    body = place(box(-length/2, -width/2, length/2, width/2))
    pocket = body.buffer(SIDE_MARGIN, join_style="mitre")
    # Widen the lead end locally for a low profile insulated wire bend.
    tail = place(box(length/2, -3, length/2 + 5, 3))
    cavity = pocket.union(tail)
    outside = cavity.buffer(P.BATTERY_WALL, join_style="mitre")
    safe_skin = Polygon(info["skin"]).buffer(-CASE_MARGIN)
    if not safe_skin.covers(outside):
        raise ValueError(f"{half} {name}: shallow well falls outside the tub")
    near = [(part.z - P.POWER_Z_TRAVEL, part.ref)
            for part in obstacles if part.plan.intersects(pocket)]
    ceiling, ref = min(near, default=(P.PLATE_UNDER - P.POWER_Z_TRAVEL, "plate"))
    # Keep the screening recess fixed. Changing the pack or the board
    # must fail this check before increasing the enclosure depth.
    floor = fit.floor
    stack_top = floor + thickness + EXPANSION_MM + STACK_ALLOWANCE
    residual_air = ceiling - stack_top
    if residual_air < EXTRA_AIR_MM - 1e-6:
        raise ValueError(f"{half} {name}: {residual_air:.2f} mm extra air "
                         f"at full travel, requires {EXTRA_AIR_MM:.2f} mm")

    shell = tub.fuse(gen_case.prism(outline(outside), floor - P.FLOOR_T,
                                    P.FLOOR_Z - 0.05))
    shell = shell.cut(gen_case.prism(outline(cavity), floor, P.FLOOR_Z + 0.02)).clean()
    if not shell.isValid() or len(shell.Solids()) != 1:
        raise ValueError(f"{half} {name}: invalid tub solid")

    installed_bottom = floor + INSULATION_MM/2 + ADHESIVE_MM
    pack = gen_case.prism(outline(body), installed_bottom, installed_bottom + thickness)
    stack = gen_case.prism(outline(pocket), floor, stack_top)
    if stack.intersect(shell).Volume() > 1e-5:
        raise ValueError(f"{half} {name}: stack collides at full travel")
    tail_top = floor + 1.35  # provisional bundle plus placement allowance
    if any(part.plan.intersects(tail) and part.z - P.POWER_Z_TRAVEL < tail_top
           for part in obstacles):
        raise ValueError(f"{half} {name}: moving component intersects the lead pocket")
    # Check the independently constructed floor and wall volumes, including
    # that the same battery gauge fails against a tub with no recess.
    floor_volume = gen_case.prism(outline(cavity), floor - P.FLOOR_T, floor)
    wall = gen_case.prism(outline(outside), floor, P.FLOOR_Z - 0.05).cut(
        gen_case.prism(outline(cavity), floor - 0.01, P.FLOOR_Z))
    if floor_volume.cut(shell).Volume() > 1e-5 or wall.cut(shell).Volume() > 1e-5:
        raise ValueError(f"{half} {name}: floor or wall thickness lost")
    if stack.intersect(tub).Volume() < 10:
        raise ValueError(f"{half} {name}: flat-floor negative control did not fail")
    feet = [(fx if half == "Left" else 2 * P.MIRROR_AX - fx, fy)
            for fx, fy in LEFT_FEET]
    for fx, fy in feet:
        landing = cq.Solid.makeCylinder(4.0, 0.10, (fx, fy, P.FLOOR_Z - P.FLOOR_T))
        if landing.cut(shell).Volume() > 1e-5:
            raise ValueError(f"{half} {name}: incomplete Ø8 mm foot landing at {(fx, fy)}")
        if outside.intersects(Point(fx, fy).buffer(4.0 + CASE_MARGIN)):
            raise ValueError(f"{half} {name}: foot landing crosses the recess wall")

    drop = round(P.FLOOR_Z - floor, 2)
    if drop > fit.protrusion_limit:
        raise ValueError(f"{half}: battery protrusion {drop:.2f} mm exceeds the accepted limit")
    support = drop + 0.40  # compressed foot height including desk clearance reserve
    pcb_to_desk = -P.FLOOR_Z + P.FLOOR_T + support
    keycap_height = round(REFERENCE_CAP_TOP_Z + pcb_to_desk, 2)
    if keycap_height > fit.keycap_height_limit:
        raise ValueError(f"{half}: keycap height {keycap_height:.2f} mm exceeds the accepted limit")

    base = out / f"{half}-{name}"
    from export_case_stls import export_and_check
    step = base.with_suffix(".step")
    cq.exporters.export(shell, str(step))
    export_and_check(step, base.with_suffix(".stl"))
    cq.exporters.export(pack, str(base.with_name(base.name + "-pack.step")))
    # Intersect the real solid with an XZ plane through the pack center.
    # Export solid section edges for inspection and generate the dimensioned
    # view from those same edges.
    section = cq.Workplane("XZ", origin=(0, y, 0)).add(shell).section().val()
    pcb = Polygon(gen_case.read_pcb_outline(board))
    start, stop = body.bounds[0] - 7, body.bounds[2] + 7
    for label, shapes in (
        ("tub", section.Edges()), ("pack", cq.Workplane("XZ", origin=(0, y, 0))
                                   .add(pack).section().val().Edges())):
        if not shapes:
            raise ValueError(f"{half} {name}: empty {label} CAD section")
        cq.exporters.export(cq.Compound.makeCompound(shapes),
                            str(base.with_name(f"{base.name}-{label}-section.step")))
    pcb_section = pcb.intersection(LineString([(start, y), (stop, y)]))
    write_section(base, start, stop, y, section, body, pcb_section, installed_bottom,
                  floor, ceiling, thickness, name)
    sensitivity = {}
    if integrated:
        minimum_air = AIR_MM + EXTRA_AIR_MM
        installed_allowance = STACK_ALLOWANCE - AIR_MM + EXPANSION_MM
        max_finished = round(ceiling - floor - installed_allowance - minimum_air, 6)
        for test_thickness in (*SENSITIVITY_MM, max_finished):
            height = test_thickness + installed_allowance
            trial = gen_case.prism(outline(pocket), floor, floor + height)
            overlap = trial.intersect(shell).Volume()
            air = ceiling - floor - height
            sensitivity[f"{test_thickness:.2f}"] = {
                "residual_air_mm": round(air, 3),
                "required_air_mm": minimum_air,
                "tub_overlap_mm3": round(overlap, 6),
                "passes": overlap <= 1e-5 and air >= minimum_air - 1e-6,
            }
        gauge_height = max_finished + installed_allowance
        # Separate a realistic lead-pocket probe from the finished-pack
        # planform. The gauge represents the entire installed stack.
        local_body = box(-length / 2, -width / 2, length / 2, width / 2)
        lead_probe = box(length / 2 - 0.4, -2.5, length / 2 + 4.5, 2.5)
        gauge = gen_case.prism(outline(local_body), 0, gauge_height).fuse(
            gen_case.prism(outline(lead_probe), 0, 1.35)).clean()
        installed_gauge = gauge.rotate((0, 0, 0), (0, 0, 1), angle).translate((x, y, floor))
        if not gauge.isValid() or len(gauge.Solids()) != 1 or installed_gauge.intersect(shell).Volume() > 1e-5:
            raise ValueError(f"{half}: inert stack gauge interferes with tub")
        gauge_step = out / f"{half}-inert-battery-gauge.step"
        cq.exporters.export(gauge, str(gauge_step))
        export_and_check(gauge_step, gauge_step.with_suffix(".stl"))
        sensitivity = {"finished_thickness_cases_mm": sensitivity,
                       "max_finished_pack_mm": [length, width, max_finished],
                       "inert_gauge_body_mm": [length, width, round(gauge_height, 3)],
                       "inert_gauge_lead_probe_mm": [4.5, 5, 1.35],
                       "minimum_air_mm": minimum_air}
    lead_start = place(Point(length/2 + 2.5, 0))
    # Candidate transition around the board edge toward the existing JST.
    # The final vertical turn and service loop need their own physical check.
    lead_edge_x = 136.0 if half == "Left" else 2 * P.MIRROR_AX - 136.0
    wires = wire_route(*field, (lead_start.x, lead_start.y), (lead_edge_x, 7.0))
    return {
        "center_mm": [x, y], "angle_deg": angle, "pack_mm": [length, width, thickness],
        "pocket_z_mm": floor, "full_travel_ceiling_z_mm": ceiling,
        "limiting_obstruction": ref,
        "min_air_after_stack_tolerance_mm": round(residual_air + AIR_MM, 2),
        "residual_air_beyond_stack_mm": round(residual_air, 2),
        "vertical_expansion_reserve_mm": EXPANSION_MM,
        "floor_and_wall_mm": P.FLOOR_T, "protrusion_mm": drop,
        **sensitivity,
        "compressed_foot_mm": support, "keycap_height_mm": keycap_height,
        "foot_diameter_mm": 8.0, "foot_positions_mm": feet,
        "knob_height_mm": round(P.ENC_KNOB_SHOULDER_Z + P.ENC_KNOB_H + pcb_to_desk, 2),
        "closest_component": min((round(part.plan.distance(pocket), 3), part.ref)
                                 for part in obstacles if part.ref != "PCB"),
        "wire_corridor": wires,
    }


def write_section(base, start, stop, y, section, body, pcb_section, bottom, floor,
                  ceiling, thickness, name):
    def lines(geometry):
        return [geometry] if geometry.geom_type == "LineString" else geometry.geoms

    def xz(points, color, width=0.10):
        coords = " ".join(f"{x-start:.3f},{-z:.3f}" for x, z in points)
        return f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="{width}"/>'

    span = stop - start
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" '
           f'viewBox="0 -6 {span} 23" font-family="Arial, sans-serif">',
           f'<rect y="-6" width="{span}" height="23" fill="#faf6ec"/>',
           f'<text x="1" y="-4" font-size="1.4">{base.name}, section at Y = {y:g} mm</text>']
    for edge in section.Edges():
        points = [edge.positionAt(i/16) for i in range(17)]
        if any(start <= p.x <= stop for p in points):
            svg.append(xz([(p.x, p.z) for p in points], "#272b2e"))
    cut = body.intersection(LineString([(start, y), (stop, y)]))
    lo, _, hi, _ = cut.bounds
    svg.append(f'<rect x="{lo-start:.3f}" y="{-bottom-thickness:.3f}" width="{hi-lo:.3f}" '
               f'height="{thickness:.3f}" fill="#d2a75d" stroke="#664c25" stroke-width=".1"/>')
    for line in lines(pcb_section):
        a, _, b, _ = line.bounds
        svg.append(xz([(a, 0), (b, 0)], "#4b908b"))
        svg.append(xz([(a, -P.PCB_THICK_MAX), (b, -P.PCB_THICK_MAX)], "#4b908b"))
        svg.append(xz([(a, -P.POWER_Z_TRAVEL), (b, -P.POWER_Z_TRAVEL)], "#385483"))
        svg.append(xz([(a, ceiling), (b, ceiling)], "#385483"))

    def vertical_dimension(x, lower, upper, label):
        color = "#42454c"
        svg.append(xz([(x, lower), (x, upper)], color))
        for elevation in (lower, upper):
            svg.append(xz([(x - 0.35, elevation), (x + 0.35, elevation)], color))
        svg.append(f'<text x="{x-start+0.50:.3f}" y="{-0.5*(upper+lower)+0.27:.3f}" '
                   f'font-size="0.90" fill="{color}">{label}</text>')

    vertical_dimension(hi - 3.0, bottom, bottom + thickness, f"{thickness:.2f}")
    vertical_dimension(hi - 3.0, floor - P.FLOOR_T, floor, f"{P.FLOOR_T:.2f}")
    vertical_dimension(hi + 2.5, floor - P.FLOOR_T, P.FLOOR_Z - P.FLOOR_T,
                       f"{P.FLOOR_Z-floor:.2f}")
    notes = (
        f"PCB top 0.00 rest / −{P.POWER_Z_TRAVEL:.2f} full travel. PCB max {P.PCB_THICK_MAX:.2f} mm.",
        f"{name} body {thickness:.2f} mm + {EXPANSION_MM:.2f} mm provisional expansion.",
        f"Floor z = {floor:.2f} mm. Floor and walls {P.FLOOR_T:.2f} mm nominal.",
        f"Protrusion {P.FLOOR_Z-floor:.2f} mm. Total installation allowance {STACK_ALLOWANCE:.2f} mm.",
    )
    for row, note in enumerate(notes):
        svg.append(f'<text x="1" y="{11+row*1.6}" font-size="1.2">{note}</text>')
    base.with_name(base.name + "-section.svg").write_text("\n".join(svg + ["</svg>"]))


def save_map(path, xx, yy, ceiling, candidates):
    x0, y0 = xx.min(), yy.min()
    width, height = xx.max() - x0 + GRID, yy.max() - y0 + GRID
    colors = [(1.0, "#994041"), (1.8, "#dd8855"), (2.4, "#dfbc67"),
              (3.0, "#81a99a"), (4.0, "#4e8da4"), (10, "#3c547e")]
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height+14}">',
           f'<rect width="{width}" height="{height+14}" fill="#faf6ec"/>']
    for i, j in zip(*np.nonzero(np.isfinite(ceiling))):
        gap = ceiling[i, j] - P.FLOOR_Z
        color = next(color for bound, color in colors if gap <= bound)
        svg.append(f'<rect x="{xx[i,j]-x0:.2f}" y="{height-(yy[i,j]-y0):.2f}" '
                   f'width="{GRID}" height="{GRID}" fill="{color}"/>')
    for name, (result, plan) in candidates.items():
        pts = " ".join(f"{x-x0:.2f},{height-(y-y0):.2f}" for x, y in outline(plan))
        svg.append(f'<polygon points="{pts}" fill="none" stroke="white" stroke-width=".5"/>')
        svg.append(f'<text x="{result["x"]-x0:.2f}" y="{height-(result["y"]-y0):.2f}" '
                   f'fill="white" font-size="2.5" text-anchor="middle">{name}</text>')
    svg.append(f'<text x="2" y="{height+5}" font-size="3">Height above z = −4.65 mm at full travel</text>')
    for i, (value, color) in enumerate(colors):
        x = i * 15 + 2
        label = f"≤{value:g} mm" if i < len(colors) - 1 else "&gt;4 mm"
        svg.append(f'<rect x="{x}" y="{height+8}" width="3" height="3" fill="{color}"/>'
                   f'<text x="{x+4}" y="{height+10.8}" font-size="2.4">{label}</text>')
    path.write_text("\n".join(svg + ["</svg>"]))


def scan_half(out, half, board=None, *, trial_depth=0.0):
    fit = INTEGRATED_FIT if board else LEGACY_FIT
    if trial_depth:
        if board is None or not 0 < trial_depth <= 0.30:
            raise ValueError("Deeper integrated trial must be within 0.30 mm")
        fit = replace(fit, floor=fit.floor-trial_depth,
                      protrusion_limit=fit.protrusion_limit+trial_depth,
                      keycap_height_limit=fit.keycap_height_limit+trial_depth)
    tub, info = gen_case.build_half(half, include_battery_well=False)
    obstacles = moving_geometry(half, board)
    outline_board = board or ROOT / "pcb/kicad" / f"Hojicha44-{half}.kicad_pcb"
    xx, yy, ceiling = map_height(tub, info, obstacles)
    np.savez_compressed(out / f"{half}-clearance.npz", x=xx, y=yy, ceiling=ceiling,
                        flat_floor_z=P.FLOOR_Z)
    candidates = {}
    length, width, thickness = fit.envelope
    options = screen(xx, yy, ceiling, length + 2 * SIDE_MARGIN,
                     width + 2 * SIDE_MARGIN, thickness)
    for option in options:
        verified = verify_pose(tub, obstacles, thickness, option)
        if verified:
            candidates[PACK_NAME] = verified
            break
    save_map(out / f"{half}-clearance.svg", xx, yy, ceiling, candidates)
    summary = {name: result for name, (result, _) in candidates.items()}
    summary["largest_rectangles"] = largest_rectangles(xx, yy, ceiling)
    summary["mockups"] = {
        PACK_NAME: make_mockup(out, half, tub, info, obstacles, (xx, yy, ceiling), fit, outline_board,
                               integrated=board is not None)
    }
    if trial_depth:
        summary["experimental_deeper_pocket_mm"] = trial_depth
        summary["qualification"] = "inert geometry comparison only"
    print(half, json.dumps(summary), flush=True)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--boards", type=Path, help="directory containing the integrated PCBs")
    parser.add_argument("--trial-depth", type=float, default=0,
                        help="compare a deeper floor with extra foot height, max 0.30 mm")
    args = parser.parse_args()
    if not math.isfinite(args.trial_depth) or not 0 <= args.trial_depth <= 0.30:
        parser.error("trial depth must be between 0 and 0.30 mm")
    if args.trial_depth and (not args.boards or args.out.exists()):
        parser.error("deeper trial requires integrated boards and a new output directory")
    args.out.mkdir(parents=True, exist_ok=True)
    results = {}
    for half in ("Left", "Right"):
        board = args.boards / f"Hojicha44-Integrated-{half}.kicad_pcb" if args.boards else None
        results[half] = scan_half(args.out, half, board, trial_depth=args.trial_depth)
    (args.out / "clearance.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
