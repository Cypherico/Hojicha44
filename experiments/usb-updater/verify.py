"""Verify compiled DK partitions, boot keys and disposable update images."""
import argparse
from hashlib import sha256
from pathlib import Path
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from intelhex import IntelHex

PARTITIONS = {
    "boot_partition": (0, 0x10000),
    "slot0_partition": (0x10000, 0x71000),
    "slot1_partition": (0x81000, 0x70000),
    "storage_partition": (0xF8000, 0x8000),
}
PAGE = 4096
HEADER = 0x200
VERSIONS = ("0.0.1", "0.0.2")


def require(condition, error):
    if not condition:
        raise ValueError(error)


def check_build(zephyr, *, recovery):
    address, size = PARTITIONS["boot_partition" if recovery else "slot0_partition"]
    config = set((zephyr / ".config").read_text().splitlines())
    dts = (zephyr / "zephyr.dts").read_text()
    for name, extent in PARTITIONS.items():
        match = re.search(rf"{name}: [^{{]+\{{[^}}]*?reg\s*=\s*<\s*(0x[\da-f]+)\s+(0x[\da-f]+)\s*>",
                          dts, re.S)
        require(match is not None and tuple(int(value, 16) for value in match.groups()) == extent,
                f"{zephyr}: wrong {name}")
    image = IntelHex(str(zephyr / "zephyr.hex"))
    ranges = image.segments()
    require(ranges and ranges[0][0] == address and
            ranges[-1][1] <= address + size,
            f"{zephyr}: incorrect flash offset or writes outside build partition")
    if recovery:
        expected = {"CONFIG_MCUBOOT_SERIAL=y", "CONFIG_BOOT_SERIAL_CDC_ACM=y",
                    "CONFIG_BOOT_SERIAL_ENTRANCE_GPIO=y", "CONFIG_BOOT_SWAP_USING_MOVE=y",
                    "CONFIG_BOOT_VALIDATE_SLOT0=y", "CONFIG_BOOT_SIGNATURE_TYPE_ECDSA_P256=y"}
        excluded = {"CONFIG_MCUBOOT_SERIAL_DIRECT_IMAGE_UPLOAD=y", "CONFIG_ENABLE_MGMT_PERUSER=y"}
        require("mcuboot-button0" in dts and "zephyr,uart-mcumgr" not in dts,
                "Physical recovery gesture or CDC destination differs")
    else:
        expected = {"CONFIG_BOOTLOADER_MCUBOOT=y", "CONFIG_MCUMGR_GRP_IMG=y",
                    "CONFIG_MCUMGR_TRANSPORT_UART=y", "CONFIG_USB_DEVICE_STACK=y"}
        excluded = {"CONFIG_MCUMGR_GRP_IMG_ALLOW_CONFIRM_NON_ACTIVE_IMAGE_SECONDARY=y",
                    "CONFIG_MCUMGR_GRP_IMG_DIRECT_UPLOAD=y", "CONFIG_MCUMGR_GRP_FS=y",
                    "CONFIG_MCUMGR_GRP_SETTINGS=y"}
        require("zephyr,uart-mcumgr = &cdc_acm_uart0;" in dts, "Update app must use USB CDC")
    require(expected <= config and not excluded & config,
            f"{zephyr}: wrong boot, transport or partition write policy")
    return image


def verify(imgtool, output):
    def command(*args, failure=None):
        run = subprocess.run([sys.executable, str(imgtool), *map(str, args)],
                             capture_output=True, text=True)
        if failure:
            require(run.returncode != 0 and failure in run.stdout,
                    f"Expected rejection ({failure}), got: {run.stdout}{run.stderr}")
        else:
            require(run.returncode == 0, run.stdout + run.stderr)
        return run.stdout

    app_path = output / "application/zephyr"
    check_build(app_path, recovery=False)
    unsigned = (app_path / "zephyr.bin").read_bytes()
    require(unsigned[:HEADER] == bytes(HEADER), "Expected an empty preallocated MCUboot header")
    _, vector = struct.unpack_from("<II", unsigned, HEADER)
    require(0x10200 <= vector < 0x81000 and vector & 1, "Application reset vector differs")
    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        for half in ("left", "right"):
            for encoding in ("pem", "raw"):
                command("getpub", "-k", output / "keys" / f"{half}.pem",
                        "-e", encoding, "-o", scratch / f"{half}.{encoding}")
            boot = check_build(output / f"boot-{half}/zephyr", recovery=True)
            boot_bytes = (output / f"boot-{half}/zephyr/zephyr.bin").read_bytes()
            require((scratch / f"{half}.raw").read_bytes() in boot_bytes,
                    f"{half}: expected public key absent from boot binary")
            print(f"{half} boot: {boot.maxaddr() + 1} bytes below 0x10000")

        for half, peer in (("left", "right"), ("right", "left")):
            for version in VERSIONS:
                image = output / f"{half}-{version}.bin"
                kind = command("verify", "-k", scratch / f"{half}.pem", image)
                require(f"Image version: {version}+0\n" in kind, f"{half}: unexpected paired version")
                command("verify", "-k", scratch / f"{peer}.pem", image, failure="No signature found")
                payload = image.read_bytes()
                require(payload[HEADER:len(unsigned)] == unsigned[HEADER:],
                        f"{half}: signing changed or relocated the linked payload")
                require(HEADER < len(payload) <= PARTITIONS["slot1_partition"][1] - PAGE,
                        f"{half}: update leaves insufficient room for the trailer")
                bad = bytearray(payload)
                bad[HEADER] ^= 1
                corrupted = scratch / "altered.bin"
                corrupted.write_bytes(bad)
                command("verify", "-k", scratch / f"{half}.pem", corrupted, failure="invalid hash")
                print(f"{half} {version}: {len(payload)} signed bytes, SHA-256 {sha256(payload).hexdigest()}")

            # Sparse SWD recovery fixture. The settings partition remains out of
            # this image. A programmer's full-chip erase would still clear it.
            boot = IntelHex(str(output / f"boot-{half}/zephyr/zephyr.hex"))
            boot.frombytes((output / f"{half}-{VERSIONS[0]}.bin").read_bytes(), offset=0x10000)
            require(boot.maxaddr() < 0x81000, "SWD recovery fixture writes outside boot and slot 0")
            boot.write_hex_file(str(output / f"DK-ONLY-{half}-swd-recovery.hex"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("imgtool", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    verify(args.imgtool, args.output)
