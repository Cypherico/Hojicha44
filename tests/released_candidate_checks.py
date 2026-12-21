"""Negative controls for the active engineering archive, including rehashed edits."""
import copy
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hardware/pcb/integrated"))
from check_archive import inventory, verify
from check_released_candidate import (verify_firmware_receipt, verify_mechanical,
                                     verify_outer_digest, verify_sources)
from qualification import read_register


class ReleasedArchiveChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.register = read_register()
        cls.candidate = cls.register["integrated_development"]["candidate"]
        stem = f"Hojicha44-{cls.candidate}-engineering-CAM"
        path = ROOT / "hardware/pcb/releases" / cls.candidate / (stem + ".zip")
        with ZipFile(path) as archive:
            cls.original = inventory(archive, stem + "/")
        cls.receipt = json.loads(cls.original["ENGINEERING-RECEIPT.json"])

    def setUp(self):
        self.files = dict(self.original)

    def rehash(self):
        receipt = dict(self.receipt)
        excluded = {"SHA256SUMS", "ENGINEERING-RECEIPT.json"}
        receipt["generated_sha256"] = {
            name: hashlib.sha256(data).hexdigest() for name, data in self.files.items()
            if name not in excluded
        }
        self.files["ENGINEERING-RECEIPT.json"] = json.dumps(receipt).encode()
        self.files["SHA256SUMS"] = "".join(
            f"{hashlib.sha256(data).hexdigest()}  {name}\n"
            for name, data in self.files.items() if name != "SHA256SUMS"
        ).encode()

    def test_altered_rehashed_mechanical_drawing(self):
        name = "Mechanical/Plate/Hojicha44-Left-plate.dxf"
        self.files[name] += b"\n"
        self.rehash()
        verify(self.files)
        with self.assertRaisesRegex(ValueError, "Plate files differ"):
            verify_mechanical(self.files, self.receipt["source_sha256"])

    def test_missing_rehashed_gauge(self):
        del self.files["Mechanical/Enclosure/gauges/Left-inert-battery-gauge.stl"]
        self.rehash()
        verify(self.files)
        with self.assertRaisesRegex(ValueError, "Enclosure files differ"):
            verify_mechanical(self.files, self.receipt["source_sha256"])

    def test_open_hold_cannot_disappear_from_current_register(self):
        register = copy.deepcopy(self.register)
        current = register["integrated_development"]
        current["audit_holds"]["bare_pcb_fabrication"].remove("G4")
        with self.assertRaisesRegex(ValueError, "differs from the issued candidate holds"):
            verify_sources(self.files, self.candidate, register)

    def test_claimed_different_source(self):
        receipt = dict(self.receipt)
        receipt["base_commit"] = "8f8359041d62493975b68e63b0067448766e54dd"
        self.files["ENGINEERING-RECEIPT.json"] = json.dumps(receipt).encode()
        with self.assertRaisesRegex(ValueError, "outside this checkout|source inventory differs"):
            verify_sources(self.files, self.candidate, self.register)

    def test_firmware_receipt_rejects_bad_hand_or_dependency(self):
        build = json.loads(self.files["Firmware/BUILD-RECEIPT.json"])
        dependencies = dict(build["dependencies"])
        verify_firmware_receipt(build, dependencies)
        build["targets"][0]["programmer_half"] = "either"
        with self.assertRaisesRegex(ValueError, "programming identity"):
            verify_firmware_receipt(build, dependencies)
        build["dependencies"].clear()
        with self.assertRaisesRegex(ValueError, "dependency lock"):
            verify_firmware_receipt(build, dependencies)

    def test_substitution_with_recomputed_sidecar(self):
        with TemporaryDirectory() as scratch:
            path = Path(scratch) / "candidate.zip"
            with ZipFile(path, "w") as archive:
                archive.writestr("substitute.txt", "substitute")
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            path.with_suffix(".zip.sha256").write_text(f"{sha}  {path.name}\n")
            with self.assertRaisesRegex(ValueError, "independently pinned"):
                verify_outer_digest(path, "v999.0.0")
            with self.assertRaisesRegex(ValueError, "originally issued"):
                verify_outer_digest(path, "v0.7.6")


if __name__ == "__main__":
    unittest.main()
