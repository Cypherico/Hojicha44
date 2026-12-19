"""Negative controls for the fabrication release gate."""
from pathlib import Path
from shutil import copytree
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hardware/pcb"))
from make_release import spec_version, verify_release

archived = sys.argv[1:] == ["--archived-v068"]
if sys.argv[1:] and not archived:
    raise SystemExit("Usage: release_checks.py [--archived-v068]")


def findings(path, with_manifest=True):
    return verify_release(path, with_manifest, archived_v068=archived)

source = ROOT / "hardware/pcb/releases" / f"v{spec_version()}"
if errors := findings(source):
    raise ValueError(errors)
with TemporaryDirectory() as directory:
    work = Path(directory) / source.name
    copytree(source, work)
    manifest = work / "MANIFEST.txt"
    original = manifest.read_text()
    manifest.write_text(original.replace(f"spec version: {spec_version()}", "spec version: 0.0.0"))
    assert any("manifest version" in finding for finding in findings(work))
    manifest.write_text(original)
    if "working design sha256:" in original:
        import re

        manifest.write_text(re.sub(r"(?m)^working design sha256: [0-9a-f]{64}$",
                                   "working design sha256: " + "0" * 64, original))
        reason = "archived manifest" if archived else "working design changed"
        assert any(reason in finding for finding in findings(work))
        manifest.write_text(original)
    artifact = work / "Left/pos-smt.csv"
    contents = artifact.read_bytes()
    artifact.unlink()
    assert any("pos-smt.csv" in finding for finding in findings(work))
    artifact.write_bytes(contents + b"\n")
    assert any("pos-smt.csv hash" in finding for finding in findings(work))
    artifact.write_bytes(contents)
    stencil = next((work / "Left").glob("*diodes-only-B_Paste.gbr"))
    original_stencil = stencil.read_text()
    stencil.write_text(original_stencil.replace("RoundRect,0.225000X", "RoundRect,0.245000X"))
    assert any("diode stencil" in finding
               for finding in findings(work, with_manifest=False))
    stencil.write_bytes(next((work / "Left").glob("*-B_Paste.gbp")).read_bytes())
    assert any("diode stencil" in finding for finding in findings(work))
print("Release gate rejected wrong version, missing placement, changed hash, changed apertures and full paste stencil")
