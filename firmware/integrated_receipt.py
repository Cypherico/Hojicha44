#!/usr/bin/env python3
"""Bind the integrated SWD payloads to the builds that produced them."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile
import subprocess

from source_receipt import receipt

TARGETS = {
    (variant, f"hojicha44_{half}")
    for variant in ("mac_left", "mac_right", "win_left", "win_right")
    for half in ("left", "right")
} | {("reset", "settings_reset")}

CLOCK = {
    "CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y",
    "CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC_CALIBRATION=y",
    "CONFIG_CLOCK_CONTROL_NRF_K32SRC_500PPM=y",
}
SAFE_POLICY = "CONFIG_HOJICHA44_CHARGING_DISABLED=y"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def inspect(directory, variant, target):
    build = directory / "build" / variant / target
    zephyr = build / "zephyr"
    image = directory / "hex" / variant / f"{target}.hex"
    require(sha(image) == sha(zephyr / "zmk.hex"), f"{image}: differs from built image")
    cache = build / "CMakeCache.txt"
    elf = zephyr / "zmk.elf"
    objcopy = re.search(r"^CMAKE_OBJCOPY:FILEPATH=(.+)$", cache.read_text(), re.MULTILINE)
    require(objcopy, f"{build}: missing objcopy in build cache")
    with tempfile.TemporaryDirectory() as scratch:
        rebuilt = Path(scratch) / "rebuilt.hex"
        subprocess.run([objcopy[1], "--gap-fill", "0xff", "--output-target=ihex",
                        "--remove-section=.comment", "--remove-section=COMMON",
                        "--remove-section=.eh_frame", elf, rebuilt], check=True)
        require(sha(rebuilt) == sha(image), f"{image}: differs from ELF-derived HEX")
    config = set((zephyr / ".config").read_text().splitlines())
    require(CLOCK <= config and "CONFIG_CLOCK_CONTROL_NRF_K32SRC_XTAL=y" not in config,
            f"{build}: incorrect LF clock")
    dts = (zephyr / "zephyr.dts").read_text()
    require("pmic@6b" in dts and "hojicha44" in dts.lower(), f"{build}: board DTS mismatch")
    policies = [line for line in config if line.startswith("CONFIG_HOJICHA44_")
                and line.endswith("=y")]
    require(len(policies) == 1, f"{build}: expected one charging policy")
    return {
        "variant": variant, "target": target, "board": "hojicha44_integrated",
        "programmer": "SWD nRF52840",
        "programmer_half": target.removeprefix("hojicha44_") if variant != "reset" else "either",
        "policy": policies[0],
        "image": str(image.relative_to(directory)), "hex_sha256": sha(image),
        "resolved_build_files": {
            str(path.relative_to(build)): sha(path)
            for path in (zephyr / ".config", zephyr / "zephyr.dts", elf, cache)
        },
    }


def images(directory):
    return sorted((path.parent.name, path.stem) for path in (directory / "hex").rglob("*.hex"))


def dependencies(workspace):
    projects = subprocess.check_output(["west", "list", "-f", "{name}\t{abspath}"],
                                       cwd=workspace, text=True)
    result = {}
    for project_line in sorted(set(projects.splitlines())):
        name, path = project_line.split("\t", 1)
        if name == "manifest":
            # The generated workspace manifest wraps the pinned project manifest.
            continue
        project = Path(path)
        commit = subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"], text=True).strip()
        dirty = subprocess.check_output(["git", "-C", path, "status", "--porcelain"], text=True)
        # west's manifest repo can be the only non-Zephyr project in the workspace.
        require(not dirty, f"{path}: dirty west project")
        result[str(project.relative_to(workspace))] = commit
    return result


def create(directory, workspace):
    source = json.loads((directory / "SOURCE.json").read_text())
    require(source == receipt(working_tree=True), "Firmware sources changed during build")
    return {
        "source": source,
        "dependencies": dependencies(workspace),
        "targets": [inspect(directory, *target) for target in images(directory)],
    }


def verify(directory, verify_source=True):
    declared = json.loads((directory / "BUILD-RECEIPT.json").read_text())
    require(declared["dependencies"].get("zmk") and declared["dependencies"].get("zephyr"),
            "Incomplete dependency receipt")
    if verify_source:
        require(declared["source"] == receipt(working_tree=True), "Current source receipt differs")
    require(images(directory) == sorted(TARGETS), "Engineering package requires all nine images")
    verified = [inspect(directory, *target) for target in sorted(TARGETS)]
    require(verified == declared["targets"], "Build receipt differs from resolved builds")
    require(all(entry["policy"] == SAFE_POLICY for entry in verified),
            "Engineering package accepts only disabled-charging images")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--record", metavar="WEST_WORKSPACE", type=Path)
    args = parser.parse_args()
    if args.record:
        data = create(args.directory, args.record)
        (args.directory / "BUILD-RECEIPT.json").write_text(json.dumps(data, indent=2) + "\n")
    else:
        verify(args.directory)
