"""Check that the STL gate accepts representation changes and rejects geometry changes."""
from pathlib import Path
from struct import pack_into, unpack_from
from tempfile import TemporaryDirectory
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hardware/case"))
from export_case_stls import facet_signature

source = ROOT / "hardware/case/out/Hojicha44-Left-tub.stl"
data = source.read_bytes()
records = [data[i:i+50] for i in range(84, len(data), 50)]
with TemporaryDirectory() as tmp:
    probe = Path(tmp) / "probe.stl"
    reordered = bytearray(data[:84] + b"".join(reversed(records)))
    reordered[84:96] = bytes(12)  # Cached facet normal.
    probe.write_bytes(reordered)
    expected = facet_signature(source)
    assert facet_signature(probe) == expected
    vertex = 96
    pack_into("<f", reordered, vertex, unpack_from("<f", reordered, vertex)[0] + 0.01)
    probe.write_bytes(reordered)
    assert facet_signature(probe) != expected
print("STL gate accepts reordered records and cached normals, rejects a moved vertex")
