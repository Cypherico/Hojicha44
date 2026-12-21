"""Negative controls for candidate gates and the integrated verification entry points."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.extend(str(ROOT / folder) for folder in
                ("hardware", "hardware/pcb/integrated", "hardware/case"))
from check_archive import verify as verify_archive
from power_budget import calculate
from qualification import integrated, read_register
from guard_limits import dc_fault_sensitivity
from verify import check_direct, check_hardware, check_key_transform, check_matrix, check_radio_exclusions
from verify_cam import check_assembly, check_cam


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.data = read_register()
        self.current = self.data["integrated_development"]
        self.tag = self.current["candidate"]

    def test_current_candidate_holds(self):
        gates = integrated(self.data, self.tag)
        self.assertEqual(gates["technical_cam_review"], "permitted_with_exceptions")
        self.assertEqual(set(gates.values()), {"no_go", "permitted_with_exceptions"})

    def test_unknown_revision(self):
        with self.assertRaisesRegex(ValueError, "explicit current"):
            integrated(self.data, "v0.6.8")

    def test_missing_gate_and_unknown_state(self):
        for state in [None, "pass"]:
            with self.subTest(state=state):
                data = copy.deepcopy(self.data)
                gates = data["integrated_development"]["release_gates"]
                if state is None:
                    del gates["live_cell_operation"]
                else:
                    gates["live_cell_operation"] = state
                    data["integrated_development"]["live_cell_operation"] = "blocked"
                with self.assertRaises(ValueError):
                    integrated(data, self.tag)

    def test_false_approval(self):
        self.current["release_gates"]["live_cell_operation"] = "qualified"
        self.current["live_cell_operation"] = "qualified"
        with self.assertRaisesRegex(ValueError, "open blockers"):
            integrated(self.data, self.tag)
        self.current["audit_holds"]["live_cell_operation"] = []
        self.current["blockers"]["live_cell_operation"] = []
        self.current["approval_evidence"] = {"live_cell_operation": {}}
        with self.assertRaisesRegex(ValueError, "prerequisite battery_simulator_operation"):
            integrated(self.data, self.tag)

    def test_metadata_and_digest_cannot_approve_bare_fabrication(self):
        candidate = self.current
        gate = "bare_pcb_fabrication"
        candidate["release_gates"][gate] = "qualified"
        candidate["first_article_fabrication"] = "qualified"
        candidate["audit_holds"][gate] = []
        candidate["blockers"]["first_article_fabrication"] = []
        path = Path("hardware/pcb/integrated/assembly/ENQUIRY.md")
        candidate["approval_evidence"] = {gate: {
            "candidate": self.tag, "reviewed_by": "Fixture Reviewer", "path": str(path),
            "sha256": hashlib.sha256((ROOT / path).read_bytes()).hexdigest(),
        }}
        with self.assertRaisesRegex(ValueError, "separately reviewed release authorization"):
            integrated(self.data, self.tag)

    def test_missing_bare_board_hold_reason(self):
        self.current["audit_holds"]["bare_pcb_fabrication"] = []
        self.current["blockers"]["first_article_fabrication"] = []
        with self.assertRaisesRegex(ValueError, "contradictory hold or missing reason"):
            integrated(self.data, self.tag)

    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "register.json"
            path.write_text('{"candidate":"v0.7.3","candidate":"v0.6.8"}')
            with self.assertRaisesRegex(ValueError, "duplicate qualification key"):
                read_register(path)


class BlockerRegisterTests(unittest.TestCase):
    def test_requires_action_record_and_rejects_unreviewable_evidence(self):
        register = read_register()
        design = register["integrated_development"]
        candidate = design["candidate"]
        integrated(register, candidate, require_actions=True)
        record = design["blocker_actions"].pop("G4")
        with self.assertRaisesRegex(ValueError, "owner and closure record"):
            integrated(register, candidate, require_actions=True)
        design["blocker_actions"]["G4"] = record
        record["evidence"] = "../unreviewable.json"
        with self.assertRaisesRegex(ValueError, "blocker evidence is unavailable"):
            integrated(register, candidate, require_actions=True)


class KeyTransformTests(unittest.TestCase):
    def test_swapped_encoder_position_and_wrong_half_are_rejected(self):
        mapping = " ".join(hex(row << 8 | col) for row, width in enumerate((12, 12, 12, 10))
                           for col in range(width))
        valid = ("zmk,matrix-transform = &default_transform;\n"
                 "\tdefault_transform: transform {\n\t\trows = < 0x5 >;\n"
                 f"\t\tcolumns = < 0xc >;\n\t\tmap = < {mapping} 0x400 0x406 >;\n\t}};")
        check_key_transform(valid, "fixture", "Left")
        with self.assertRaisesRegex(ValueError, "changed logical key"):
            check_key_transform(valid.replace("0x400 0x406", "0x406 0x400"), "fixture", "Left")
        with self.assertRaisesRegex(ValueError, "incorrect handed key offset"):
            check_key_transform(valid, "fixture", "Right")


class GuardCoordinationTests(unittest.TestCase):
    def test_resistive_fault_has_no_clearing_guarantee(self):
        cases = dc_fault_sensitivity()
        partial = [case for case in cases if case["fault_ohm"] == 10]
        self.assertEqual(len(cases), 12)
        self.assertTrue(all(case["below_lowest_specified_overload_test_current"] for case in partial))
        self.assertGreater(max(case["max_fault_W"] for case in partial), 1)
        hard = [case for case in cases if case["fault_ohm"] == .05]
        self.assertGreater(max(case["max_R11_W"] for case in hard), 1)
        self.assertGreater(max(case["max_R12_W"] for case in hard), 5)


class PowerBudgetTests(unittest.TestCase):
    def setUp(self):
        self.inputs = json.loads((ROOT / "hardware/pcb/integrated/power-budget.json").read_text())

    def test_storage_and_on_duty(self):
        profiles = calculate(self.inputs)["profiles"]
        # 10 µA board + 2 µA PCM + 5.4 µA equivalent cell self-discharge.
        self.assertAlmostEqual(profiles["physical_off_storage"]["left"]["daily_use_mah"], 0.4176)
        self.assertGreater(profiles["manual_off_light"]["left"]["estimated_days"],
                           profiles["always_connected_light"]["left"]["estimated_days"])

    def test_incomplete_day_rejected(self):
        self.inputs["profiles"]["manual_off_light"]["state_hours"]["physical_off"] -= 1
        with self.assertRaisesRegex(ValueError, "allocate 24 hours"):
            calculate(self.inputs)


class IntegratedFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.scratch.cleanup)
        base = Path(cls.scratch.name)
        archive, = (ROOT / "hardware/pcb/releases/v0.7.3").glob("*.zip")
        with ZipFile(archive) as package:
            package.extractall(base)
        cls.verified, = base.iterdir()

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.directory = Path(scratch.name)
        for folder in ("KiCad", "Bare-PCB", "PCBA"):
            shutil.copytree(self.verified / folder, self.directory / folder)
        self.stem = self.directory / "KiCad/Hojicha44-Integrated-Left"
        self.cam = self.directory / "Bare-PCB/Left"
        self.assembly = self.directory / "PCBA/Left"

    def change(self, path, old, new):
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1))

    def test_positive_fixtures(self):
        self.assertEqual(len(check_hardware(self.directory / "KiCad", "Left", "0.7.3")), 15)
        check_cam(self.cam, self.stem.name, "Left", "0.7.3")
        check_assembly(self.stem, self.assembly, "Left", self.cam)

    def test_modified_pcb_connection(self):
        self.change(self.stem.with_suffix(".kicad_pcb"), '(net "/VBAT")', '(net "/VBUS")')
        with self.assertRaisesRegex(ValueError, "PCB / schematic parity"):
            check_hardware(self.directory / "KiCad", "Left", "0.7.3")

    def test_wrong_critical_component(self):
        self.change(self.stem.with_suffix(".xml"), "DMN2056U-7", "DMN2056U-70")
        # A component name is duplicated in value and MPN; replace all.
        p = self.stem.with_suffix(".xml")
        p.write_text(p.read_text().replace("DMN2056U-7", "INVALID-FET"))
        with self.assertRaisesRegex(ValueError, "expected DMN2056U-7"):
            check_hardware(self.directory / "KiCad", "Left", "0.7.3")

    def test_wrong_hand(self):
        parent = self.directory / "KiCad"
        for extension in (".xml", ".kicad_pcb"):
            shutil.copy((parent / "Hojicha44-Integrated-Right").with_suffix(extension),
                        self.stem.with_suffix(extension))
        with self.assertRaisesRegex(ValueError, "U_L1"):
            check_hardware(parent, "Left", "0.7.3")

    def test_archive_rejects_changed_cam_with_rehashed_inventory(self):
        files = {file.relative_to(self.verified).as_posix(): file.read_bytes()
                 for file in self.verified.rglob("*") if file.is_file()}
        self.assertGreater(verify_archive(files), 150)
        drill = next(name for name in files if name.startswith("Bare-PCB/Left/") and name.endswith(".drl"))
        files[drill] += b"\n; corruption"
        with self.assertRaisesRegex(ValueError, "differs from SHA256SUMS"):
            verify_archive(files)
        sums = sorted((name, hashlib.sha256(data).hexdigest()) for name, data in files.items()
                      if name != "SHA256SUMS")
        files["SHA256SUMS"] = "".join(f"{sha}  {name}\n" for name, sha in sums).encode()
        with self.assertRaisesRegex(ValueError, "Engineering receipt is stale"):
            verify_archive(files)

    def test_matching_pcb_and_schematic_can_still_reverse_a_diode(self):
        xml = ET.parse(self.stem.with_suffix(".xml"))
        pads = {(n.get("ref"), n.get("pin")): net.get("name")
                for net in xml.findall("./nets/net") for n in net.findall("node")}
        mpns = {node.get("ref"): node.findtext("./fields/field[@name='MPN']")
                for node in xml.findall("./components/comp")}
        check_matrix("Left", pads, mpns)
        cathode, anode = ("D_L00", "1"), ("D_L00", "2")
        pads[cathode], pads[anode] = pads[anode], pads[cathode]
        with self.assertRaisesRegex(ValueError, "matrix polarity or connection"):
            check_matrix("Left", pads, mpns)

    def test_current_bypass_pads(self):
        current = ROOT / "hardware/pcb/integrated/kicad"
        for hand in ("Left", "Right"):
            with self.subTest(hand=hand):
                self.assertEqual(len(check_hardware(current, hand)), 26)

    def test_direct_switch_cannot_share_another_key_input(self):
        board = ROOT / "hardware/pcb/integrated/kicad/Hojicha44-Integrated-Left.xml"
        xml = ET.parse(board)
        pads = {(n.get("ref"), n.get("pin")): net.get("name")
                for net in xml.findall("./nets/net") for n in net.findall("node")}
        mpns = {node.get("ref"): node.findtext("./fields/field[@name='MPN']")
                for node in xml.findall("./components/comp")}
        check_direct("Left", pads, mpns)
        pads["SW_L02", "2"] = "/DIRECT01"
        with self.assertRaisesRegex(ValueError, "incorrect direct-input endpoints"):
            check_direct("Left", pads, mpns)

    def test_antenna_keepout_requires_every_copper_layer_and_all_copper_types(self):
        board = ROOT / "hardware/pcb/integrated/kicad/Hojicha44-Integrated-Left.kicad_pcb"
        valid = board.read_text()
        check_radio_exclusions(valid, "Left")
        for invalid in (valid.replace(' "In1.Cu" "In2.Cu")', ' "In2.Cu")', 1),
                        valid.replace("(copperpour not_allowed)", "(copperpour allowed)", 1)):
            with self.assertRaisesRegex(ValueError, "antenna exclusion"):
                check_radio_exclusions(invalid, "Left")

    def test_corrupted_cam_header(self):
        path = self.cam / f"{self.stem.name}-F_Cu.gtl"
        self.change(path, "%TF.FileFunction,Copper,L1,Top*%", "%TF.FileFunction,Copper,L4,Bot*%")
        with self.assertRaisesRegex(ValueError, "F_Cu.gtl"):
            check_cam(self.cam, self.stem.name, "Left", "0.7.3")

    def test_invalid_placement(self):
        path = self.assembly / "Left-positions.csv"
        with path.open("a") as stream:
            stream.write("SW_L00,K00,Choc,0,25.5,0,top\n")
        with self.assertRaisesRegex(ValueError, "SW_L00"):
            check_assembly(self.stem, self.assembly, "Left", self.cam)

    def test_incomplete_via_map(self):
        path = self.cam / "Via-Treatment.csv"
        path.write_text("\n".join(path.read_text().splitlines()[:4]))
        with self.assertRaisesRegex(ValueError, "via treatment map differs"):
            check_assembly(self.stem, self.assembly, "Left", self.cam)

    def test_legacy_plate_thickness_guard(self):
        source = (ROOT / "hardware/plate/gen_plate.py").read_text()
        self.assertIn("PLATE_THICK = 1.2", source)
        bad = source.replace("PLATE_THICK = 1.2", "PLATE_THICK = 1.5", 1)
        # Execute the actual gate with the current interpreter optimization.
        env = {"__file__": str(ROOT / "hardware/plate/gen_plate.py"), "__name__": "plate_fixture"}
        with patch.object(sys, "path", [str(ROOT / "hardware/plate"), *sys.path]):
            with self.assertRaisesRegex(ValueError, "PLATE_THICK"):
                exec(compile(bad, "plate_fixture", "exec"), env)


if __name__ == "__main__":
    unittest.main(verbosity=2)
