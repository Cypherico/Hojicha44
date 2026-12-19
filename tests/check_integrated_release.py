#!/usr/bin/env python3
"""Exercise known assembly and firmware release failures with disposable inputs."""
import csv
import hashlib
import json
import re
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "hardware/pcb/integrated"), str(ROOT / "firmware")]
from integrated_receipt import verify
from verify_cam import check_assembly, check_cam
from verify import check_firmware, check_hardware


def rejects(action, reason, error):
    try:
        action()
    except error as exc:
        if reason not in str(exc):
            raise AssertionError(f"Expected {reason!r}, got {exc!r}") from exc
    else:
        raise AssertionError(f"Expected rejection for {reason}")
    print(f"Rejected {reason}")


def firmware_negative(normal, bench, scratch):
    mixed = scratch / "mixed"
    mixed.mkdir()
    shutil.copytree(normal / "hex", mixed / "hex")
    source_build = normal / "build"
    dest_build = mixed / "build"
    dest_build.mkdir()
    controlled = source_build / "mac_left" / "hojicha44_left"
    for variant in source_build.iterdir():
        shadow = dest_build / variant.name
        if variant.name != "mac_left":
            shadow.symlink_to(variant.resolve(), target_is_directory=True)
            continue
        shadow.mkdir()
        for target in variant.iterdir():
            if target != controlled:
                (shadow / target.name).symlink_to(target.resolve(), target_is_directory=True)
            else:
                local = shadow / target.name
                files = local / "zephyr"
                files.mkdir(parents=True)
                (local / "CMakeCache.txt").symlink_to((target / "CMakeCache.txt").resolve())
                (files / "include").symlink_to((target / "zephyr/include").resolve())
                (local / "input.keymap").symlink_to((target / "input.keymap").resolve())
                for name in (".config", "zephyr.dts", "zmk.elf"):
                    (files / name).symlink_to((target / "zephyr" / name).resolve())
                shutil.copy(target / "zephyr/zmk.hex", files)
    shutil.copy(normal / "BUILD-RECEIPT.json", mixed)
    build_receipt = mixed / "BUILD-RECEIPT.json"
    baseline = build_receipt.read_text()
    earlier = json.loads(baseline)
    earlier["source"]["commit"] = "a06750d50222e3d2167a36068941a028fbc37f01"
    build_receipt.write_text(json.dumps(earlier))
    rejects(lambda: verify(mixed), "Claimed build commit contains different firmware", ValueError)
    build_receipt.write_text(baseline)
    path = Path("hex/mac_left/hojicha44_left.hex")
    shutil.copy(bench / path, mixed / path)
    # Reproduce the audit control, including regenerating the untrusted local
    # checksum file after changing the delivered binary.
    (mixed / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256(image.read_bytes()).hexdigest()}  {image.relative_to(mixed)}\n"
        for image in sorted((mixed / "hex").rglob("*.hex"))
    ))
    rejects(lambda: verify(mixed), "differs from built image", ValueError)
    shutil.copy(bench / path, dest_build / "mac_left/hojicha44_left/zephyr/zmk.hex")
    rejects(lambda: verify(mixed), "differs from ELF-derived HEX", ValueError)
    (mixed / "hex/reset/settings_reset.hex").unlink()
    rejects(lambda: verify(mixed), "requires all nine images", ValueError)
    shutil.copy(normal / "hex/reset/settings_reset.hex", mixed / "hex/reset/settings_reset.hex")
    shutil.copy(normal / path, mixed / path)
    shutil.copy(normal / path, dest_build / "mac_left/hojicha44_left/zephyr/zmk.hex")
    rejects(lambda: verify(mixed), "checksum manifest differs", ValueError)


def gpio_negative(normal, package, scratch):
    firmware = scratch / "modified-gpio"
    firmware.mkdir()
    source = normal / "build/mac_left/hojicha44_left/zephyr"
    shutil.copy(source / ".config", firmware)
    dts = (source / "zephyr.dts").read_text()
    needle = "a-gpios = < &gpio1 0xf 0x0 >;"
    if needle not in dts:
        raise AssertionError("Fixture encoder GPIO does not match compiled baseline")
    (firmware / "zephyr.dts").write_text(dts.replace(needle, "a-gpios = < &gpio1 0xe 0x0 >;", 1))
    pins = check_hardware(package / "KiCad", "Left")
    rejects(lambda: check_firmware(firmware, "Left", pins), "PCB-to-firmware mismatch", ValueError)
    direct_pin = "input-gpios = < &gpio1 0x4 0x11 >"
    if direct_pin not in dts:
        raise AssertionError("Fixture direct-input GPIO absent")
    (firmware / "zephyr.dts").write_text(dts.replace(direct_pin, "input-gpios = < &gpio1 0x4 0x10 >", 1))
    rejects(lambda: check_firmware(firmware, "Left", pins), "direct-input pull-up or polarity", ValueError)
    child = "kscan = < &direct_row0 >;\n\t\t\trow-offset = < 0x0 >;"
    (firmware / "zephyr.dts").write_text(dts.replace(child, child.replace("0x0", "0x1"), 1))
    rejects(lambda: check_firmware(firmware, "Left", pins), "direct scanner row offsets", ValueError)


def cam_negative(package, scratch):
    builds = package / "KiCad"
    for half in ("Left", "Right"):
        cam = package / "Bare-PCB" / half
        stem = builds / f"Hojicha44-Integrated-{half}"
        assembly = scratch / half
        shutil.copytree(package / "PCBA" / half, assembly)
        check_assembly(stem, assembly, half, cam)
        c12 = scratch / f"{half}-c12"
        c12.mkdir()
        ipc = cam / (stem.name + ".d356")
        for source in cam.iterdir():
            if source != ipc:
                (c12 / source.name).symlink_to(source.resolve())
        modified = ipc.read_text()
        for number in (2, 12, 13):
            changed, count = re.subn(
                rf"(?m)^(327/\S+\s+C_{half[0]}{number}\s*-)1(?=\s)", r"\g<1>3", modified)
            if count != 1:
                raise AssertionError(f"C{number} IPC negative fixture is stale")
            (c12 / ipc.name).write_text(changed)
            rejects(lambda: check_cam(c12, stem.name, half),
                    f"C{number} IPC pad absent or incorrect", ValueError)

        positions = assembly / f"{half}-positions.csv"
        original = positions.read_text()
        reference = f"SW_{half[0]}00"
        with positions.open("a") as stream:
            stream.write(f"{reference},K00,Choc,0,25.5,0,top\n")
        rejects(lambda: check_assembly(stem, assembly, half, cam), reference, ValueError)
        positions.write_text(original)

        map_dir = scratch / f"{half}-drills"
        map_dir.mkdir()
        for source in cam.iterdir():
            if source.name != "Via-Treatment.csv":
                (map_dir / source.name).symlink_to(source.resolve())
        treatment = cam / "Via-Treatment.csv"
        with treatment.open(newline="") as stream:
            reader = csv.DictReader(stream)
            rows = list(reader)
        # Keep only the three QFN sites previously named in order notes.
        with (map_dir / treatment.name).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=reader.fieldnames)
            writer.writeheader()
            writer.writerows(rows[:3])
        rejects(lambda: check_assembly(stem, assembly, half, map_dir),
                "via treatment map differs", ValueError)


if __name__ == "__main__":
    normal, bench, package, *sleep = map(Path, sys.argv[1:])
    verify(normal)
    if sleep:
        candidate, = sleep
        rejects(lambda: verify(candidate), "Manufacturing package requires charging disabled", ValueError)
    with tempfile.TemporaryDirectory() as scratch:
        firmware_negative(normal, bench, Path(scratch))
        cam_negative(package, Path(scratch))
        gpio_negative(normal, package, Path(scratch))
