"""Check that the STL gate accepts representation changes and rejects geometry changes."""
from pathlib import Path
from struct import pack_into, unpack_from
from tempfile import TemporaryDirectory
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hardware/case"))
from stl_records import binary_facets

source = ROOT / "hardware/case/out/Hojicha44-Left-tub.stl"
data = source.read_bytes()
records = [data[i:i+50] for i in range(84, len(data), 50)]
with TemporaryDirectory() as tmp:
    probe = Path(tmp) / "probe.stl"
    reordered = bytearray(data[:84] + b"".join(reversed(records)))
    reordered[84:96] = bytes(12)  # Cached facet normal.
    probe.write_bytes(reordered)
    expected = binary_facets(source)
    assert binary_facets(probe) == expected
    vertex = 96
    pack_into("<f", reordered, vertex, unpack_from("<f", reordered, vertex)[0] + 0.01)
    probe.write_bytes(reordered)
    assert binary_facets(probe) != expected
print("STL gate accepts reordered records and cached normals, rejects a moved vertex")

with TemporaryDirectory() as tmp:
    probe = Path(tmp) / "probe.stl"
    first = records[0]
    cyclic = first[:12] + first[24:48] + first[12:24] + first[48:]
    reversed_face = first[:24] + first[36:48] + first[24:36] + first[48:]
    probe.write_bytes(data[:84] + cyclic + data[134:])
    assert binary_facets(probe) == expected
    probe.write_bytes(data[:84] + reversed_face + data[134:])
    assert binary_facets(probe) != expected
    missing = bytearray(data[:84] + data[134:])
    pack_into("<I", missing, 80, len(records) - 1)
    probe.write_bytes(missing)
    assert binary_facets(probe) != expected
    nonfinite = bytearray(data)
    pack_into("<f", nonfinite, 96, float("nan"))
    for invalid in (data[:-1], nonfinite, data[:134] + data[84:134] + data[184:]):
        probe.write_bytes(invalid)
        try:
            binary_facets(probe)
        except ValueError:
            continue
        raise AssertionError("accepted malformed, non-finite or duplicate facet")
print("STL reader handles cyclic ordering and rejects malformed, duplicate and non-finite records")
