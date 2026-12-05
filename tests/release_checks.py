"""Negative controls for the fabrication release gate."""
from pathlib import Path
from shutil import copytree
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hardware/pcb"))
from make_release import spec_version, verify_release

source = ROOT / "hardware/pcb/releases" / f"v{spec_version()}"
assert not verify_release(source)
with TemporaryDirectory() as directory:
    work = Path(directory) / source.name
    copytree(source, work)
    manifest = work / "MANIFEST.txt"
    original = manifest.read_text()
    manifest.write_text(original.replace(f"spec version: {spec_version()}", "spec version: 0.0.0"))
    assert any("manifest version" in finding for finding in verify_release(work))
    manifest.write_text(original)
    if "working design sha256:" in original:
        import re

        manifest.write_text(re.sub(r"(?m)^working design sha256: [0-9a-f]{64}$",
                                   "working design sha256: " + "0" * 64, original))
        assert any("working design changed" in finding for finding in verify_release(work))
        manifest.write_text(original)
    artifact = work / "Left/pos-smt.csv"
    contents = artifact.read_bytes()
    artifact.unlink()
    assert any("pos-smt.csv" in finding for finding in verify_release(work))
    artifact.write_bytes(contents + b"\n")
    assert any("pos-smt.csv hash" in finding for finding in verify_release(work))
    artifact.write_bytes(contents)
    stencil = next((work / "Left").glob("*diodes-only-B_Paste.gbr"))
    original_stencil = stencil.read_text()
    stencil.write_text(original_stencil.replace("RoundRect,0.225000X", "RoundRect,0.245000X"))
    assert any("diode stencil" in finding
               for finding in verify_release(work, with_manifest=False))
    stencil.write_bytes(next((work / "Left").glob("*-B_Paste.gbp")).read_bytes())
    assert any("diode stencil" in finding for finding in verify_release(work))
print("Release gate rejected wrong version, missing placement, changed hash, changed apertures and full paste stencil")
