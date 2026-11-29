"""Audit binary STL topology and compare mesh volume with its CAD solid."""
from collections import Counter
import math
import struct

import cadquery as cq


def check_mesh(path, expected_volume):
    data = path.read_bytes()
    count, = struct.unpack_from("<I", data, 80)
    assert len(data) == 84 + 50 * count, path
    edges = Counter()
    oriented = Counter()
    volume = 0
    for _, _, _, *vertices, _attribute in struct.iter_unpack("<12fH", data[84:]):
        assert all(map(math.isfinite, vertices)), path
        a, b, c = (tuple(round(value, 5) for value in vertices[i:i + 3])
                   for i in (0, 3, 6))
        normal = cq.Vector(b).sub(cq.Vector(a)).cross(cq.Vector(c).sub(cq.Vector(a)))
        assert normal.Length > 1e-10, path
        volume += cq.Vector(a).dot(cq.Vector(b).cross(cq.Vector(c))) / 6
        for start, end in ((a, b), (b, c), (c, a)):
            edge = tuple(sorted((start, end)))
            edges[edge] += 1
            oriented[edge] += 1 if start == edge[0] else -1
    assert all(count == 2 for count in edges.values()), path
    assert all(value == 0 for value in oriented.values()), path
    assert abs(volume - expected_volume) < 0.005 * expected_volume, path
    print(f"{path.name}: {count} triangles, closed and consistently oriented, "
          f"mesh volume {volume:.2f} mm³ (STEP {expected_volume:.2f})", flush=True)

