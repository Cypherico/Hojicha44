"""Audit reference cap meshes against adjacent caps and both covers in Blender.

The projected convex-hull test covers simultaneous independent key travel.
Cover collisions are sampled at 0.25 mm through a 3 mm press and at five
lateral offsets. The 0.20 mm per-axis movement is a qualification allowance
to measure on the first article. Units in the collision calculation are mm.
"""
import itertools
import math
from pathlib import Path
import sys

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene

WOBBLE = 0.20


def mesh_data(obj):
    # Recover the fabrication frame from the presentation pose.
    posed = obj.parent.matrix_world @ obj.matrix_parent_inverse
    matrix = posed.inverted() @ obj.matrix_world
    vertices = [matrix @ vertex.co / scene.SCALE for vertex in obj.data.vertices]
    obj.data.calc_loop_triangles()
    faces = [tuple(tri.vertices) for tri in obj.data.loop_triangles]
    return vertices, faces


def projected_gap(left, right):
    """Signed separating-axis margin after both caps move within XY allowance."""
    gap = -math.inf
    for polygon in (left, right):
        for a, b in zip(polygon, (*polygon[1:], polygon[0])):
            edge = b - a
            if edge.length < 1e-8:
                continue
            axis = Vector((edge.y, -edge.x)).normalized()
            proj_a = [axis.dot(point) for point in left]
            proj_b = [axis.dot(point) for point in right]
            reserve = 2 * WOBBLE * (abs(axis.x) + abs(axis.y))
            gap = max(gap, min(proj_b) - max(proj_a) - reserve,
                      min(proj_a) - max(proj_b) - reserve)
    return gap


def check_half(half, groups):
    caps = groups["caps"]
    if len(caps) != 21:
        raise ValueError(f"{half}: expected 21 reference cap meshes")
    meshes = {cap: mesh_data(cap) for cap in caps}
    hulls = {}
    for cap, (vertices, _) in meshes.items():
        points = [v.to_2d() for v in vertices]
        hulls[cap] = [points[index] for index in convex_hull_2d(points)]
    gap, a, b = min((projected_gap(hulls[a], hulls[b]), a.name, b.name)
                    for a, b in itertools.combinations(caps, 2))
    print(f"{half} simultaneous key clearance: {gap:.3f} mm ({a}, {b})", flush=True)
    failures = []
    if gap <= 0:
        failures.append(f"{half}: projected cap envelopes touch with movement allowance")

    cover, = groups["cover"]
    fixed = BVHTree.FromPolygons(*mesh_data(cover), all_triangles=True)
    offsets = [(0, 0), *itertools.product((-WOBBLE, WOBBLE), repeat=2)]
    for cap, (vertices, triangles) in meshes.items():
        for dz, (dx, dy) in itertools.product(range(13), offsets):
            # Travel of the whole stack is checked in the cover envelope too.
            for gasket in (-0.40, 0.40):
                shift = Vector((dx, dy, gasket - dz / 4))
                moving = BVHTree.FromPolygons([v + shift for v in vertices], triangles,
                                              all_triangles=True)
                if moving.overlap(fixed):
                    failures.append(f"{cap.name}: cover contact at press {dz / 4:.2f} mm, "
                                    f"stack {gasket:+.2f} mm, wobble {dx:+.2f}/{dy:+.2f} mm")
                    break
            else:
                continue
            break
    if not failures:
        print(f"{half}: all 21 caps clear cover in 2,730 sampled states", flush=True)
    return failures


def check_stack(half, groups):
    """Sweep the modeled board, plate and mounted meshes against both case pieces."""
    fixed = {name: BVHTree.FromPolygons(*mesh_data(groups[name][0]), all_triangles=True)
             for name in ("tub", "cover")}
    moving_groups = ("board", "plate", "swbodies", "nano", "encoder", "knob", "jack")
    failures = []
    count = 0
    for group in moving_groups:
        for obj in groups[group]:
            vertices, faces = mesh_data(obj)
            for dz in (-0.40, 0.0, 0.40):
                shift = Vector((0, 0, dz))
                moving = BVHTree.FromPolygons([v + shift for v in vertices], faces,
                                              all_triangles=True)
                count += 1
                for name, stationary in fixed.items():
                    if moving.overlap(stationary):
                        failures.append(f"{half} {group}/{obj.name}: contacts {name} at dz={dz:+.2f} mm")
    print(f"{half}: {count} stack mesh states, {len(failures)} contact findings", flush=True)
    return failures


def main():
    args = scene.parse_args()
    args.shots = ""
    scene.init_scene()
    parts, _ = scene.build_keyboard(args)
    failures = []
    for half in ("L", "R"):
        failures.extend(check_half(half, parts[half]))
        failures.extend(check_stack(half, parts[half]))
    if failures:
        raise ValueError("\n".join(failures))


if __name__ == "__main__":
    main()
