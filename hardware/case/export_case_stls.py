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
    mesh = trimesh.load_mesh(stl)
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


def facet_signature(path):
    """Ignore binary STL record order, cached normals and float roundoff."""
    mesh = trimesh.load_mesh(path, process=False)
    if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise ValueError(f"{path}: empty or non-finite tessellation")
    triangles = np.rint(mesh.triangles * 1000).astype(np.int64)
    facets = []
    for triangle in triangles:
        vertices = [tuple(v) for v in triangle]
        # Cyclic rotations preserve the normal. Reversing the winding fails.
        facets.append(min(tuple(vertices[i:] + vertices[:i]) for i in range(3)))
    return sorted(facets)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-dir", type=Path, default=Path(__file__).parent / "out")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory(dir=args.case_dir) as scratch:
        for part in PARTS:
            candidate = Path(scratch) / f"{part}.stl"
            export_and_check(args.case_dir / f"{part}.step", candidate)
            target = args.case_dir / candidate.name
            if args.check:
                if facet_signature(candidate) != facet_signature(target):
                    raise ValueError(f"{target}: differs from current STEP tessellation")
        if not args.check:
            for part in PARTS:
                candidate = Path(scratch) / f"{part}.stl"
                candidate.replace(args.case_dir / candidate.name)


if __name__ == "__main__":
    main()
