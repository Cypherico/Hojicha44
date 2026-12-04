#!/usr/bin/env python3
"""Record the candidate's exact render outputs and their fabrication inputs."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from asset_gate import ROOT, hashes, verify

sys.path.insert(0, str(ROOT / "hardware"))
from release_candidate import PREVIEW_OUTPUTS, RENDER_OUTPUTS


def render_inputs(assets):
    source_files = [path.relative_to(ROOT) for path in (ROOT / "media/renders").glob("*.py")]
    source_files.extend(Path(name) for name in (
        "hardware/case/params.py", "media/renders/render_candidate.sh",
        "media/renders/build_previews.sh",
        "hardware/layout/generated/v2/keymap.png",
        "hardware/plate/Hojicha44-Left-lands.json",
        "hardware/plate/Hojicha44-Right-lands.json",
    ))
    return {
        "scripts_and_placement_sources": hashes(ROOT, source_files),
        "asset_provenance": hashes(assets, [Path("PROVENANCE.json")])["PROVENANCE.json"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--assets", type=Path,
                        default=Path(os.environ.get("H44_RENDER_ASSETS",
                                                  ROOT / "media/renders/output/assets")))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    verify(args.assets, ROOT / "hardware/case/out")
    inputs = render_inputs(args.assets)
    renders = hashes(args.output, map(Path, RENDER_OUTPUTS + PREVIEW_OUTPUTS))
    stamp = args.output / "MANIFEST.json"
    if args.check:
        data = json.loads(stamp.read_text())
        if data["inputs"] != inputs or data["renders"] != renders:
            raise ValueError("render source or output hashes have changed")
        return
    blender = subprocess.check_output([os.environ.get("H44_BLENDER", "blender"), "--version"],
                                      text=True).splitlines()[0]
    stamp.write_text(json.dumps({"renderer": blender, "inputs": inputs, "renders": renders},
                               indent=2) + "\n")


if __name__ == "__main__":
    main()
