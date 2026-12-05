"""Strict binary STL facet reader and tessellation fingerprint."""
import math
from pathlib import Path
import struct

COUNT = struct.Struct("<I")
FACET = struct.Struct("<12fH")


def binary_facets(path):
    data = Path(path).read_bytes()
    if len(data) < 84:
        raise ValueError(f"{path}: truncated binary STL header")
    count, = COUNT.unpack_from(data, 80)
    if not count or len(data) != 84 + count * FACET.size:
        raise ValueError(f"{path}: invalid binary STL record count")
    facets = []
    for index, record in enumerate(FACET.iter_unpack(memoryview(data)[84:])):
        coordinates = record[3:12]
        if not all(map(math.isfinite, coordinates)):
            raise ValueError(f"{path}: non-finite vertex in facet {index}")
        vertices = tuple(coordinates[i:i + 3] for i in (0, 3, 6))
        facets.append(min(vertices[i:] + vertices[:i] for i in range(3)))
    if len(set(facets)) != count:
        raise ValueError(f"{path}: duplicate directed facet")
    return sorted(facets)
