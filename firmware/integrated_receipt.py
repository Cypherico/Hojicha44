#!/usr/bin/env python3
"""Verify each integrated HEX against its build and a reviewed source checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from integrated_keymap import integrated_keymap
from source_receipt import receipt

FIRMWARE = Path(__file__).resolve().parent
VARIANTS = ("mac_left", "mac_right", "win_left", "win_right")
TARGETS = {(variant, f"hojicha44_{half}") for variant in VARIANTS for half in ("left", "right")}
TARGETS.add(("reset", "settings_reset"))

CLOCK = {
    "CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y",
    "CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC_CALIBRATION=y",
    "CONFIG_CLOCK_CONTROL_NRF_K32SRC_500PPM=y",
}
SAFE_POLICY = "CONFIG_HOJICHA44_CHARGING_DISABLED=y"
BENCH_POLICY = "CONFIG_HOJICHA44_BENCH_CHARGING=y"
POLICIES = {SAFE_POLICY, BENCH_POLICY, "CONFIG_HOJICHA44_QUALIFIED_CHARGING=y"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def cache_value(cache, key):
    match = re.search(rf"^{key}:\w+=(.+)$", cache, re.MULTILINE)
    require(match, f"Build cache lacks {key}")
    return match[1]


def trusted_toolchain():
    """Resolve tools from the caller's environment, never from a build receipt."""
    paths = []
    if root := os.environ.get("GNUARMEMB_TOOLCHAIN_PATH"):
        paths.append((Path(root) / "bin", "arm-none-eabi"))
    if root := os.environ.get("ZEPHYR_SDK_INSTALL_DIR"):
        paths.append((Path(root) / "arm-zephyr-eabi/bin", "arm-zephyr-eabi"))
    for prefix in ("arm-none-eabi", "arm-zephyr-eabi"):
        if gcc := shutil.which(f"{prefix}-gcc"):
            paths.append((Path(gcc).resolve().parent, prefix))
    for directory, prefix in paths:
        compiler, linker, objcopy, nm = (
            directory / f"{prefix}-{name}" for name in ("gcc", "ld", "objcopy", "nm"))
        if all(tool.is_file() and os.access(tool, os.X_OK) for tool in (compiler, linker, objcopy, nm)):
            return compiler, linker, objcopy, nm
    raise ValueError("Set GNUARMEMB_TOOLCHAIN_PATH or ZEPHYR_SDK_INSTALL_DIR to an approved Arm toolchain")


def toolchain_evidence(tools):
    return {path.name: {
        "sha256": sha(path),
        "version": subprocess.check_output([str(path), "--version"], text=True).splitlines()[0],
    } for path in tools}


def inspect(directory, variant, target, tools):
    require((variant, target) in TARGETS, f"Unsupported firmware target {variant}/{target}")
    compiler, _, objcopy, nm = tools
    build = directory / "build" / variant / target
    zephyr = build / "zephyr"
    image = directory / "hex" / variant / f"{target}.hex"
    require(sha(image) == sha(zephyr / "zmk.hex"), f"{image}: differs from built image")
    cache = build / "CMakeCache.txt"
    cache_text = cache.read_text()
    elf = zephyr / "zmk.elf"
    require(Path(cache_value(cache_text, "CMAKE_OBJCOPY")).resolve() == objcopy.resolve()
            and Path(cache_value(cache_text, "CMAKE_C_COMPILER")).resolve() == compiler.resolve(),
            f"{build}: build toolchain is outside the approved environment")
    require(cache_value(cache_text, "BOARD") == "hojicha44_integrated"
            and cache_value(cache_text, "SHIELD") == target, f"{build}: build target mismatch")
    with tempfile.TemporaryDirectory() as scratch:
        rebuilt = Path(scratch) / "rebuilt.hex"
        subprocess.run([objcopy, "--gap-fill", "0xff", "--output-target=ihex",
                        "--remove-section=.comment", "--remove-section=COMMON",
                        "--remove-section=.eh_frame", elf, rebuilt], check=True)
        require(sha(rebuilt) == sha(image), f"{image}: differs from ELF-derived HEX")

    config = set((zephyr / ".config").read_text().splitlines())
    require(CLOCK <= config and "CONFIG_CLOCK_CONTROL_NRF_K32SRC_XTAL=y" not in config,
            f"{build}: incorrect LF clock")
    config_header = zephyr / "include/generated/autoconf.h"
    compiled = set(config_header.read_text().splitlines())
    require({f"#define {flag[:-2]} 1" for flag in CLOCK} <= compiled,
            f"{build}: compiler configuration is missing LFRC")
    policies = config & POLICIES
    require(len(policies) == 1, f"{build}: expected one charging policy")
    policy, = policies
    require({f"#define {flag[:-2]} 1" for flag in POLICIES} & compiled ==
            {f"#define {policy[:-2]} 1"}, f"{build}: compiled charging policy disagrees with Kconfig")
    symbols = subprocess.check_output([nm, "--defined-only", elf], text=True)
    charging_symbol = re.search(r"(?m)\scharge_step(?:\.[^\s]+)?$", symbols)
    require(bool(charging_symbol) == (policy != SAFE_POLICY),
            f"{build}: executable charging worker disagrees with Kconfig")
    sleep = "CONFIG_ZMK_SLEEP=y" in config
    require(sleep == ("#define CONFIG_ZMK_SLEEP 1" in compiled),
            f"{build}: compiled sleep policy disagrees with Kconfig")
    sleep_timeout = None
    if sleep:
        timeouts = [line for line in config if line.startswith("CONFIG_ZMK_IDLE_SLEEP_TIMEOUT=")]
        require(len(timeouts) == 1, f"{build}: sleep timeout missing or ambiguous")
        sleep_timeout = int(timeouts[0].split("=", 1)[1])
        require(sleep_timeout > 0 and f"#define CONFIG_ZMK_IDLE_SLEEP_TIMEOUT {sleep_timeout}" in compiled,
                f"{build}: compiled sleep timeout differs")
    reset = target == "settings_reset"
    require(("CONFIG_ZMK_SETTINGS_RESET_ON_START=y" in config) == reset, f"{build}: reset role mismatch")
    dts = (zephyr / "zephyr.dts").read_text()
    require("pmic@6b" in dts and "hojicha44" in dts.lower(), f"{build}: board DTS mismatch")
    inputs = [zephyr / ".config", config_header, zephyr / "zephyr.dts", elf, cache]
    if not reset:
        left = target == "hojicha44_left"
        require(("CONFIG_ZMK_SPLIT_ROLE_CENTRAL=y" in config) == left
                and ("CONFIG_ZMK_USB=y" in config) == left
                and "CONFIG_ZMK_SPLIT_BLE=y" in config, f"{build}: incorrect hand or transport role")
        keymap = build / "input.keymap"
        desired = FIRMWARE / f"config/variants/hojicha44_{variant}.keymap"
        require(keymap.read_text() == integrated_keymap(desired.read_text()),
                f"{build}: keymap is stale or from another variant")
        inputs.append(keymap)
    return {
        "variant": variant, "target": target, "board": "hojicha44_integrated",
        "programmer": "SWD nRF52840",
        "programmer_half": target.removeprefix("hojicha44_") if not reset else "either",
        "policy": policy, "sleep_enabled": sleep, "sleep_timeout_ms": sleep_timeout,
        "image": str(image.relative_to(directory)), "hex_sha256": sha(image),
        "resolved_build_files": {str(path.relative_to(build)): sha(path) for path in inputs},
    }


def images(directory):
    root = directory / "hex"
    result = []
    for image in root.rglob("*.hex"):
        parts = image.relative_to(root).parts
        require(len(parts) == 2 and not image.is_symlink(), f"{image}: unexpected firmware file")
        result.append((parts[0], image.stem))
    return sorted(result)


def approved_dependencies():
    return json.loads((FIRMWARE / "integrated-west-lock.json").read_text())


def dependencies(workspace):
    projects = subprocess.check_output(["west", "list", "-f", "{name}\t{abspath}"],
                                       cwd=workspace, text=True)
    result = {}
    for project_line in sorted(set(projects.splitlines())):
        name, path = project_line.split("\t", 1)
        if name == "manifest":
            continue
        project = Path(path)
        require((project / ".git").exists(), f"{path}: missing west checkout")
        git = ["git", "-C", path]
        commit = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        dirty = subprocess.check_output([*git, "status", "--porcelain"], text=True)
        require(not dirty, f"{path}: dirty west project")
        result[str(project.relative_to(workspace))] = commit
    require(result == approved_dependencies(), "West dependencies differ from the integrated revision lock")
    return result


def create(directory, workspace):
    source = json.loads((directory / "SOURCE.json").read_text())
    require(source == receipt(working_tree=bool(source.get("working_tree"))),
            "Firmware sources changed during build")
    tools = trusted_toolchain()
    targets = [inspect(directory, *target, tools) for target in images(directory)]
    require(targets, f"{directory}: no compiled targets")
    policies = {entry["policy"] for entry in targets}
    require(policies in ({SAFE_POLICY}, {BENCH_POLICY}), "Build mixes or uses unapproved charger profiles")
    sleep_modes = {(entry["sleep_enabled"], entry["sleep_timeout_ms"]) for entry in targets}
    require(len(sleep_modes) == 1, "Build mixes sleep profiles")
    sleep, _ = sleep_modes.pop()
    require(not sleep or policies == {SAFE_POLICY}, "Sleep trials must use charging-disabled firmware")
    purpose = ("sleep_characterization" if sleep else
               "simulator_only" if policies == {BENCH_POLICY} else "charging_disabled")
    return {
        "source": source, "dependencies": dependencies(workspace),
        "toolchain": toolchain_evidence(tools),
        "purpose": purpose,
        "targets": targets,
    }


def verify(directory):
    declared = json.loads((directory / "BUILD-RECEIPT.json").read_text())
    require(declared["dependencies"] == approved_dependencies(), "Wrong dependency revisions")
    source = declared["source"]
    current = receipt()
    commit = source.get("commit", "")
    require(set(source) == {"commit", "sources"} and re.fullmatch(r"[0-9a-f]{40}", commit)
            and source.get("sources") == current["sources"],
            "Current committed firmware sources differ from build")
    # Mechanical or manufacturing commits can follow the firmware build.
    # In that case the firmware input digests must be identical and the
    # build commit must belong to this checkout's history.
    history = subprocess.run(["git", "merge-base", "--is-ancestor", commit, current["commit"]],
                             cwd=FIRMWARE, capture_output=True)
    require(history.returncode == 0, "Firmware build commit is outside this checkout's history")
    revision = subprocess.run(["git", "diff", "--quiet", commit, current["commit"], "--", "."],
                              cwd=FIRMWARE, capture_output=True)
    require(revision.returncode == 0, "Claimed build commit contains different firmware inputs")
    require(declared["purpose"] == "charging_disabled", "Manufacturing package requires charging disabled")
    require(images(directory) == sorted(TARGETS), "Engineering package requires all nine images")
    tools = trusted_toolchain()
    require(declared["toolchain"] == toolchain_evidence(tools), "Toolchain receipt differs")
    verified = [inspect(directory, *target, tools) for target in sorted(TARGETS)]
    require(verified == declared["targets"], "Build receipt differs from resolved builds")
    require(all(entry["policy"] == SAFE_POLICY for entry in verified),
            "Engineering package accepts only disabled-charging images")
    require(not any(entry["sleep_enabled"] for entry in verified),
            "Engineering package excludes sleep characterization images")
    expected = "".join(f"{entry['hex_sha256']}  {entry['image']}\n" for entry in verified)
    require((directory / "SHA256SUMS").read_text() == expected, "Firmware checksum manifest differs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--record", metavar="WEST_WORKSPACE", type=Path)
    modes.add_argument("--check-workspace", action="store_true")
    args = parser.parse_args()
    if args.record:
        data = create(args.directory, args.record)
        (args.directory / "BUILD-RECEIPT.json").write_text(json.dumps(data, indent=2) + "\n")
    elif args.check_workspace:
        dependencies(args.directory)
    else:
        verify(args.directory)
