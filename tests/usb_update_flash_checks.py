"""Check a trial MCUboot flash budget against the immutable SWD images."""
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from intelhex import IntelHex

ROOT = Path(__file__).resolve().parents[1]
REVISION = "v0.7.6"
PAGE = 4096
FLASH_END = 0x100000
SETTINGS = 0xF8000
BOOT_END = 0x10000
SLOT_SIZE = 448 * 1024
# Budget one page for headers/metadata, one for trailers and one for
# swap-using-offset's reserved secondary sector. Confirm these on a real build.
PAYLOAD_BUDGET = SLOT_SIZE - 3 * PAGE


def swd_image_extent(source):
    ranges = IntelHex(StringIO(source)).segments()
    if not ranges or ranges[0][0] != 0:
        raise ValueError("Issued SWD application must begin at flash address zero")
    end = ranges[-1][1]
    if end > SETTINGS:
        raise ValueError("SWD image writes outside its application region")
    return end


class UpdateFlashChecks(unittest.TestCase):
    def test_partition_budget(self):
        end_secondary = BOOT_END + 2 * SLOT_SIZE
        boundaries = [0, BOOT_END, BOOT_END + SLOT_SIZE, end_secondary, SETTINGS, FLASH_END]
        self.assertEqual([end - start for start, end in zip(boundaries, boundaries[1:])],
                         [64 * 1024, SLOT_SIZE, SLOT_SIZE, 32 * 1024, 32 * 1024])
        self.assertTrue(all(address % PAGE == 0 for address in boundaries))
        dts = ROOT / "firmware/boards/arm/hojicha44_integrated/hojicha44_integrated.dts"
        self.assertRegex(dts.read_text(), r"(?s)storage_partition:.*?reg = <0x000f8000 0x00008000>;")

    def test_current_images_measured_by_flash_address(self):
        stem = f"Hojicha44-{REVISION}-engineering-CAM"
        archive_path = ROOT / "hardware/pcb/releases" / REVISION / (stem + ".zip")
        with ZipFile(archive_path) as archive:
            prefix = stem + "/Firmware/"
            receipt = json.loads(archive.read(prefix + "BUILD-RECEIPT.json"))
            self.assertEqual(len(receipt["targets"]), 9)
            ends = {"left": [], "right": [], "reset": []}
            for target in receipt["targets"]:
                image = archive.read(prefix + target["image"])
                self.assertEqual(sha256(image).hexdigest(), target["hex_sha256"])
                extent = swd_image_extent(image.decode("ascii"))
                half = target["programmer_half"]
                if target["variant"] == "reset":
                    self.assertEqual(half, "either")
                    half = "reset"
                ends[half].append(extent)
                self.assertLessEqual(extent, PAYLOAD_BUDGET)
        self.assertEqual({half: len(extents) for half, extents in ends.items()}, {
            "left": 4, "right": 4, "reset": 1})
        measured = {half: max(extents) for half, extents in ends.items()}
        print(f"Flash extents {measured}, trial payload headroom {PAYLOAD_BUDGET - max(measured.values())} bytes")

    def test_small_sparse_image_with_settings_write_is_rejected(self):
        image = IntelHex()
        image[0] = 0x11
        image[SETTINGS] = 0x22
        handle = StringIO()
        image.write_hex_file(handle)
        with self.assertRaisesRegex(ValueError, "outside its application region"):
            swd_image_extent(handle.getvalue())

    def test_linked_slot_image_cannot_be_used_as_stock_swd_image(self):
        image = IntelHex()
        image[BOOT_END] = 0x11
        handle = StringIO()
        image.write_hex_file(handle)
        with self.assertRaisesRegex(ValueError, "address zero"):
            swd_image_extent(handle.getvalue())


if __name__ == "__main__":
    unittest.main()
