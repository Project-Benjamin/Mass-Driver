"""Preservation and fail-closed checks for the contained core controls.

The real action/receipt/commit paths are additionally exercised by the private
Sony-BIOS native probe; this suite checks that the adapter keeps those actions
and every native machinery update instead of replacing their implementation.
"""
from dataclasses import replace
import unittest

from modules.soylent_system import build as campaign, encounters
from modules.soylent_system.tests.disc_fixtures import source_disc_path
from modules.soylent_system.tools import surface_soylent_canonical_dialogue as wording
from modules.soylent_system.tools import surface_soylent_core_control_scene as scene
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgencounter import EncounterTable
from shared.tools.xgfield import FIELD_HEADER_MINIMUM, SIZE_TABLE_OFFSET, parse_field
from shared.tools.xgscript import AtelScript


class CoreControlSceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fields, _donors, _titles = campaign._prepare_v240_foundation(
            source_disc_path("mass_driver_base"), source_disc_path("pw_disc1"),
        )
        cls.unrelated = next(item for item in fields if item.spec.identity.scene == 625)
        core = next(item for item in fields if item.spec.identity.scene == 626)
        cls.before = encounters.prepare_encounters(wording.prepare_canonical_dialogue(core))
        cls.after = scene.prepare_core_control_scene(cls.before)

    def test_native_geometry_graphics_and_original_dialogue_stay_exact(self):
        # Repacking updates only component sizes/stream locations in this
        # header. The native scene flags and complete actor/node table remain.
        self.assertEqual(self.before.header[:SIZE_TABLE_OFFSET],
                         self.after.header[:SIZE_TABLE_OFFSET])
        self.assertEqual(self.before.header[FIELD_HEADER_MINIMUM:],
                         self.after.header[FIELD_HEADER_MINIMUM:])
        self.assertEqual(self.before.graphics, self.after.graphics)
        self.assertEqual(
            [index for index, (old, new) in enumerate(zip(
                self.before.components, self.after.components, strict=True,
            )) if old != new],
            [5, 7] if self.before.components[6] == self.after.components[6] else [5, 6, 7],
        )
        for index in (0, 1, 2, 3, 4, 8):
            self.assertEqual(self.before.components[index], self.after.components[index])
        old = parse_dialogue(self.before.components[7]).blocks
        new = parse_dialogue(self.after.components[7]).blocks
        self.assertEqual(tuple(block.payload for block in old),
                         tuple(block.payload for block in new[:-1]))
        self.assertEqual((new[-1].width, new[-1].height), (58, 6))
        measurable_menu = replace(new[-1], text=new[-1].text.replace("<Opcode:01:FF>", ""))
        self.assertEqual(campaign._campaign_dialogue_layout_issues(measurable_menu), ())
        self.assertEqual(tuple(part.data for part in parse_field(self.after.bundle).parts),
                         self.after.components)

    def test_existing_control_gate_and_machinery_actions_are_preserved(self):
        before = AtelScript(self.before.components[5])
        after = AtelScript(self.after.components[5])
        expected_prefix = bytearray(before.bytecode)
        expected_prefix[8:15] = campaign.base.FieldEntry(0, -400, 0, 0, 0).pack()
        self.assertEqual(after.bytecode[:before.bytecode_size], bytes(expected_prefix))
        changed = {(0, 1)} | {(entity, slot) for entity in (2, 3, 4) for slot in (0, 1)}
        for entity in range(before.entity_count):
            for slot in range(32):
                if (entity, slot) not in changed:
                    self.assertEqual(before.get_script_pointer(entity, slot),
                                     after.get_script_pointer(entity, slot))
        for entity in (59, 60, 61, 1):
            self.assertEqual(before.get_script_pointer(entity, 2),
                             after.get_script_pointer(entity, 2))

    def test_party_is_hidden_before_first_frame_and_never_gets_a_walk_update(self):
        editor = AtelScript(self.after.components[5])
        for entity in (2, 3, 4):
            init = editor.get_script_pointer(entity, 0)
            update = editor.get_script_pointer(entity, 1)
            self.assertEqual(editor.bytecode[init + 7:init + 9], b"\x23\x00")
            self.assertEqual(editor.bytecode[update:update + 2], b"\x23\x00")
        director = editor.get_script_pointer(0, 1)
        self.assertEqual(editor.bytecode[director:director + len(scene.CLEAR_ENCOUNTERS)],
                         scene.CLEAR_ENCOUNTERS)
        table = EncounterTable(self.after.components[6])
        self.assertEqual(tuple(table.get_weight(slot) for slot in range(16)), (0,) * 16)
        self.assertEqual(self.before.components[6][:512], self.after.components[6][:512])
        self.assertEqual(next(edit for edit in self.after.spec.entry_edits
                              if edit.parameter == 1).playable.pack(),
                         campaign.base.FieldEntry(0, -400, 0, 0, 0).pack())

    def test_metadata_reports_contained_scene_and_existing_control_actions(self):
        metadata = scene.scene_metadata(self.after)
        self.assertEqual(metadata["choices"],
                         ["Fusion", "Pattern", "Containment", "Continue", "Return"])
        self.assertEqual(metadata["existing_control_actions"], [[59, 2], [60, 2], [61, 2]])
        self.assertEqual(metadata["existing_safe_commit_action"], [1, 2])
        self.assertEqual(metadata["continue_destination"], [625, 0])
        self.assertEqual(metadata["return_destination"], [624, 1])
        self.assertFalse(metadata["free_walking"])
        self.assertFalse(metadata["random_encounters"])

    def test_changed_inputs_and_repeat_application_fail_closed(self):
        parts = list(self.before.components)
        parts[1] = parts[1][:-1] + bytes((parts[1][-1] ^ 1,))
        with self.assertRaisesRegex(campaign.SurfaceCampaignBuildError, "geometry"):
            scene.prepare_core_control_scene(replace(self.before, components=tuple(parts)))
        parts = list(self.before.components)
        script = bytearray(parts[5])
        editor = AtelScript(script)
        action = editor.get_script_pointer(59, 2)
        script[len(script) - editor.bytecode_size + action] ^= 1
        parts[5] = bytes(script)
        with self.assertRaisesRegex(campaign.SurfaceCampaignBuildError, "input script"):
            scene.prepare_core_control_scene(replace(self.before, components=tuple(parts)))
        header = self.before.header[:-1] + bytes((self.before.header[-1] ^ 1,))
        with self.assertRaisesRegex(campaign.SurfaceCampaignBuildError, "input header"):
            scene.prepare_core_control_scene(replace(self.before, header=header))
        with self.assertRaises(campaign.base.SurfaceSoylentBuildError):
            scene.prepare_core_control_scene(self.after)
        self.assertIs(scene.prepare_core_control_scene(self.unrelated), self.unrelated)


if __name__ == "__main__":
    unittest.main()
