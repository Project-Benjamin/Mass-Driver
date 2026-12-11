"""Meld observation: witness ordering, reciprocal exits, and preservation."""
from dataclasses import replace
import struct
import unittest

from modules.soylent_system import build as campaign, encounters
from modules.soylent_system.tests.disc_fixtures import source_disc_path
from modules.soylent_system.tests.test_build_surface_soylent_campaign import _run_appointment_vm
from modules.soylent_system.tools import surface_soylent_canonical_dialogue as wording
from modules.soylent_system.tools import surface_soylent_meld_observation as fix
from shared.tools.xgdisc import Mode2Image
from shared.tools.xgfield import parse_field
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgscript import AtelScript


class MeldObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source, donor = source_disc_path("mass_driver_base"), source_disc_path("pw_disc1")
        if not source.is_file() or not donor.is_file():
            raise unittest.SkipTest("Configured chapter discs are unavailable")
        fields, _, _ = campaign._prepare_v240_foundation(source, donor, include_title=False)
        # Earlier final passes do not touch625 script/header. The canonical
        # dialogue pass supplies the exact reviewed existing exchange.
        cls.before = encounters.prepare_encounters(wording.prepare_canonical_dialogue(
            next(f for f in fields if f.spec.identity.scene == 625)))
        cls.after = fix.prepare_meld_observation(cls.before)
        cls.old, cls.new = AtelScript(cls.before.components[5]), AtelScript(cls.after.components[5])
        cls.blocks = parse_dialogue(cls.after.components[7]).blocks
        cls.menu = fix.observation_metadata(cls.after)["menu_dialogue_id"]
        cls.start = cls.new.get_script_pointer(0, 1)
        cls.other = fields[0]

    def run_scene(self, state, choice=1, **kwargs):
        return _run_appointment_vm(self.new.bytecode, start_pc=self.start,
                                   variables={campaign.STATE_OPERAND: state},
                                   menu_choices={self.menu: choice}, **kwargs)

    def test_witness_precedes_state_commit_and_forward_transition(self):
        result = self.run_scene(0x3BF0)
        events = result["events"]
        self.assertEqual(result["field_change"], (622, 0))
        self.assertEqual(result["variables"][campaign.STATE_OPERAND], 0x7BF0)
        dialogue = [e for e in events if e[0] == "dialogue"]
        self.assertEqual(dialogue[:4], [("dialogue", 7, None), ("dialogue", 8, 2),
                                        ("dialogue", 9, 1), ("dialogue", 10, 3)])
        # Stop while the final Citan window is still active, before WAIT9C.
        marker = b"\xFC\x03\x0A\x00\x01\x9C"
        close_pc = self.new.bytecode.index(marker, self.start) + len(marker) - 1
        before_close = self.run_scene(0x3BF0, stop_pcs=(close_pc,))
        self.assertEqual(before_close["variables"][campaign.STATE_OPERAND], 0x3BF0)
        self.assertIn(("encounter_timer", 1200, 0), events)
        self.assertEqual(result["control_restores"], 0)
        first_dialogue = next(i for i, event in enumerate(events) if event[0] == "dialogue")
        self.assertIn(("camera_focal", 768, 0), events[:first_dialogue])
        self.assertIn(("camera_override", "target", -46, 139, -825), events[:first_dialogue])
        self.assertIn(("camera_override", "eye", 1274, -616, -1038), events[:first_dialogue])

    def test_return_after_witness_uses_the_reciprocal_core_arrival(self):
        result = self.run_scene(0x3BF0, choice=2)
        self.assertEqual(result["field_change"], (626, 1))
        self.assertEqual(result["variables"][campaign.STATE_OPERAND], 0x7BF0)

    def test_witnessed_and_secured_visits_do_not_repeat_or_rewrite_progress(self):
        for state, expected in ((0x7BF0, 11), (0xFBF0, 6)):
            with self.subTest(state=state):
                result = self.run_scene(state)
                self.assertEqual(result["dialogue_ids"], (expected, self.menu))
                self.assertEqual(result["variables"][campaign.STATE_OPERAND], state)
                self.assertEqual(result["bit_writes"], ())
                self.assertEqual(result["field_change"], (622, 0))

    def test_party_is_hidden_before_first_update_and_free_roam_watchers_are_retired(self):
        changed = {(0, 1)} | {(e, s) for e in (1, 2, 3) for s in (0, 1)}
        self.assertEqual(self.new.bytecode[:self.old.bytecode_size], self.old.bytecode)
        for entity in range(self.old.entity_count):
            for slot in range(32):
                if (entity, slot) not in changed:
                    self.assertEqual(self.new.get_script_pointer(entity, slot), self.old.get_script_pointer(entity, slot))
        for entity, (_, body) in fix.PARTY_INIT.items():
            pc = self.new.get_script_pointer(entity, 0)
            self.assertEqual(self.new.bytecode[pc:pc + len(body) + 1], body[:-1] + b"\x23\x00")
            pc = self.new.get_script_pointer(entity, 1)
            self.assertEqual(self.new.bytecode[pc:pc + 2], b"\x23\x00")

    def test_authentic_room_and_all_existing_dialogue_are_unchanged(self):
        for index in (0, 1, 2, 3, 4, 6, 8):
            self.assertEqual(self.before.components[index], self.after.components[index])
        self.assertEqual(self.before.graphics, self.after.graphics)
        self.assertEqual(self.before.header[0x154:], self.after.header[0x154:])
        previous = parse_dialogue(self.before.components[7]).blocks
        self.assertEqual([b.payload for b in previous], [b.payload for b in self.blocks[:len(previous)]])
        # Only new speaker windows omit printed names; their quoted wording is
        # still the existing exchange, without new plot information.
        old_text = previous[3].text + previous[5].text
        for text in fix.PRESENTATION[1:]:
            self.assertIn(text.replace("<Close>", ""), old_text)
        self.assertIs(fix.prepare_meld_observation(self.other), self.other)

    def test_containment_view_comes_from_actual_retail_director_and_focal_setting(self):
        retail = source_disc_path("retail_disc2")
        if not retail.is_file():
            self.skipTest("Configured clean retail Disc2 is unavailable")
        image = Mode2Image(retail)
        native_field = parse_field(image.extract_entry(image.read_index()[1856 - 5]))
        original = AtelScript(native_field.parts[5].data)
        # The scene is reached through the actual native director entries;
        # bytecode0 is an arrival table, not the director's camera routine.
        self.assertEqual((original.get_script_pointer(0, 0), original.get_script_pointer(0, 1)), (0x000F, 0x0020))
        self.assertEqual(original.bytecode[0x0188:0x0198], fix.NATIVE_CAMERA_OVERRIDES)
        self.assertEqual(original.bytecode[0x0138:0x013D], fix.NATIVE_FOCAL_RAMP)
        self.assertEqual(struct.unpack_from("<hhh", fix.NATIVE_CAMERA_OVERRIDES, 1), (-46, 139, -825))
        self.assertEqual(struct.unpack_from("<hhh", fix.NATIVE_CAMERA_OVERRIDES, 9), (1274, -616, -1038))
        # Native model5 is suspended atY-750; following party arrivals atY0
        # frames the cylinder wall instead of the assembly described by text.
        init = original.get_script_pointer(5, 0)
        self.assertEqual(original.bytecode[init + 3:init + 12], bytes.fromhex("FE 1C 00 00 00 00 12 FD E0"))
        camera_start = self.start + 7  # FE54, then the existing F7 encounter setup.
        self.assertEqual(self.new.bytecode[camera_start:camera_start + len(fix.OBSERVATION_CAMERA)], fix.OBSERVATION_CAMERA)
        self.assertEqual(fix.OBSERVATION_CAMERA[:6], bytes.fromhex("99 B6 00 83 00 80"))
        self.assertEqual(fix.OBSERVATION_CAMERA[-11:], bytes.fromhex("AC 80 00 80 AC 81 00 80 EF 03 80"))
        self.assertEqual(fix.OBSERVATION_CAMERA[6:22], fix.NATIVE_CAMERA_OVERRIDES)
        self.assertEqual(fix.OBSERVATION_CAMERA[22:30], b"\x63" + fix.NATIVE_CAMERA_OVERRIDES[1:8])
        self.assertEqual(fix.OBSERVATION_CAMERA[30:38], b"\xA3" + fix.NATIVE_CAMERA_OVERRIDES[9:16])
        metadata = fix.observation_metadata(self.after)["observation_camera"]
        self.assertTrue(metadata["arrival_independent"])
        self.assertEqual(metadata["focal_length"], 768)

    def test_offscreen_director_cannot_auto_close_or_auto_accept_departure_menu(self):
        menu = b"\xF5" + struct.pack("<H", self.menu) + b"\x01\xA9\x12\x9C"
        self.assertEqual(self.new.bytecode.count(menu), 1)
        # The checked view sets native director m4/0200 offscreen. Native
        # createDialogWindow auto-closes offscreen-owned flags00 windows;
        # flags01 overrides that rule. Mode3 also anchors this menu to screen.
        flags = 0x0A00  # Exact native camera test capture (previous view0800).
        def auto_closes(dialogue_flags):
            return bool(flags & 0x0200) and not dialogue_flags & 1
        self.assertTrue(auto_closes(0))
        self.assertFalse(auto_closes(menu[3]))
        for choice, destination in ((1, (622, 0)), (2, (626, 1))):
            with self.subTest(choice=choice):
                self.assertEqual(self.run_scene(0x7BF0, choice=choice)["field_change"], destination)

    def test_camera_vm_rejects_unmodeled_variable_focal_operands(self):
        code = bytearray(self.new.bytecode)
        pc = self.start + 8  # FE54/F7/99 precede B6.
        self.assertEqual(code[pc], 0xB6)
        struct.pack_into("<H", code, pc + 1, 0x0300)
        with self.assertRaisesRegex(AssertionError, "unsupported camera focal mode"):
            _run_appointment_vm(bytes(code), start_pc=self.start,
                variables={campaign.STATE_OPERAND: 0x3BF0}, menu_choices={self.menu: 1})

    def test_changed_or_already_patched_input_cannot_pass_the_scene_guard(self):
        parts = list(self.before.components)
        damaged = bytearray(parts[5]); damaged[-1] ^= 1; parts[5] = bytes(damaged)
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            fix.prepare_meld_observation(replace(self.before, components=tuple(parts)))
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            fix.prepare_meld_observation(self.after)


if __name__ == "__main__":
    unittest.main()
