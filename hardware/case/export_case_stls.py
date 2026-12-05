#!/usr/bin/env python3
"""Tessellate the released case STEPs and validate the resulting print meshes."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import cadquery as cq
import numpy as np
import trimesh
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib

from stl_records import binary_facets

PARTS = tuple(f"Hojicha44-{half}-{part}" for half in ("Left", "Right")
              for part in ("tub", "cover"))
LINEAR_MM = 0.02
ANGULAR_RAD = 0.10


def connected(mesh):
    neighbors = [[] for _ in mesh.faces]
    for a, b in mesh.face_adjacency:
        neighbors[a].append(b)
        neighbors[b].append(a)
    pending = [0]
    visited = {0}
    while pending:
        for neighbor in neighbors[pending.pop()]:
            if neighbor not in visited:
                visited.add(neighbor)
                pending.append(neighbor)
    return len(visited) == len(mesh.faces)


def export_and_check(step, stl):
    solid = cq.importers.importStep(str(step)).val()
    if not solid.isValid() or len(solid.Solids()) != 1:
        raise ValueError(f"{step}: expected one valid solid")
    if not solid.exportStl(str(stl), LINEAR_MM, ANGULAR_RAD, parallel=False):
        raise ValueError(f"{step}: STL export failed")
    return check_mesh(stl, solid)


def check_mesh(stl, solid):
    facets = binary_facets(stl)
    mesh = trimesh.load_mesh(stl, file_type="stl")
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(solid.wrapped, box, False, False)
    bounds = np.asarray(box.Get()).reshape(2, 3)
    error = abs(solid.Volume() - mesh.volume)
    if (not mesh.is_volume or not connected(mesh)
            or not np.all(mesh.area_faces > 0)
            or not np.allclose(mesh.bounds, bounds, atol=0.03, rtol=0)
            or error > 0.001 * solid.Volume()):
        raise ValueError(f"{stl}: invalid or mismatched solid (volume error {error:.3f} mm³)")
    print(f"{Path(stl).name}: {mesh.extents.round(3)} mm, {mesh.volume:.3f} mm³, "
          f"{len(mesh.faces)} triangles, STEP volume error {error:.3f} mm³")

    return mesh, facets


def surface_difference(source, target):
    """Sample vertices, edge midpoints and centroids in one direction."""
    midpoints = source.vertices[source.edges_unique].mean(axis=1)
    samples = np.concatenate((source.vertices, midpoints, source.triangles_center))
    maximum = 0.0
    for first in range(0, len(samples), 128):
        batch = samples[first:first + 128]
        _, distance, _ = trimesh.proximity.closest_point(target, batch)
        maximum = max(maximum, float(distance.max()))
    return maximum


def compare_surfaces(target, fresh, recorded):
    area_error = abs(fresh.area - recorded.area) / fresh.area
    deviation = max(surface_difference(fresh, recorded),
                    surface_difference(recorded, fresh))
    print(f"{target.name}: bidirectional sampled deviation {deviation:.6f} mm, "
          f"relative area difference {area_error:.6%}")
    if deviation > LINEAR_MM or area_error > 0.001:
        raise ValueError(f"{target}: does not match current STEP mesh surface")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-dir", type=Path, default=Path(__file__).parent / "out")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--diagnostics", type=Path, help="retain freshly tessellated meshes")
    args = parser.parse_args()
    with TemporaryDirectory(dir=args.case_dir) as scratch:
        for part in PARTS:
            candidate = Path(scratch) / f"{part}.stl"
            step = args.case_dir / f"{part}.step"
            fresh, fresh_facets = export_and_check(step, candidate)
            if args.diagnostics:
                args.diagnostics.mkdir(parents=True, exist_ok=True)
                (args.diagnostics / candidate.name).write_bytes(candidate.read_bytes())
            target = args.case_dir / candidate.name
            if args.check:
                solid = cq.importers.importStep(str(step)).val()
                recorded, recorded_facets = check_mesh(target, solid)
                if fresh_facets != recorded_facets:
                    compare_surfaces(target, fresh, recorded)
        if not args.check:
            for part in PARTS:
                candidate = Path(scratch) / f"{part}.stl"
                candidate.replace(args.case_dir / candidate.name)


if __name__ == "__main__":
    main()
