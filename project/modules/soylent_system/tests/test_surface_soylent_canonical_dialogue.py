"""Guard the final text-only boundary without copying private game fixtures."""
from __future__ import annotations

import unittest
from dataclasses import replace
import hashlib

from modules.soylent_system import base
from modules.soylent_system.tools import surface_soylent_canonical_dialogue as polish
from modules.soylent_system.tools import surface_soylent_final_guidance as guidance
from modules.soylent_system.tools import surface_soylent_finale_closure as closure
from modules.soylent_system.tools import surface_soylent_story_finish as story
from shared.paths import PROJECT_ROOT
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue
from shared.tools.xgdisc import Mode2Image, FIELD_DIRECTORY, FIRST_FIELD_LOCAL_FILE, directory_file_fat_index
from shared.tools.xgfield import parse_field


def fixture(scene: int, *, text_edit=None, dimension_edit=None, through=None):
    changes = {item["id"]: item for item in polish.CHANGES[scene]}
    last = max(changes) if through is None else through
    specs = []
    for block_id in range(last + 1):
        item = changes.get(block_id)
        width, height, text = (58, 4, f"Existing block {block_id}.<Close>")
        if item:
            width, height, text = item["width"], item["height"], item["expected_text"]
        if block_id == 0:
            text = "<Opcode:01:FF>    Read\n    Leave<Close>"
        if text_edit and block_id == text_edit[0]:
            text = text_edit[1]
        if dimension_edit and block_id == dimension_edit[0]:
            width += dimension_edit[1]
        specs.append(DialogueBlockSpec(block_id, width, height, text))
    return encode_dialogue(specs)


class CanonicalDialogueTests(unittest.TestCase):
    def test_only_approved_blocks_change_and_dimensions_survive(self):
        for scene, changes in polish.CHANGES.items():
            with self.subTest(scene=scene):
                source = fixture(scene)
                result = polish.revise_dialogue(scene, source)
                before, after = parse_dialogue(source).blocks, parse_dialogue(result).blocks
                self.assertEqual(len(before), len(after))
                expected = {item["id"]: item["text"] for item in changes}
                for old, new in zip(before, after, strict=True):
                    self.assertEqual((old.width, old.height), (new.width, new.height))
                    if old.block_id in expected:
                        self.assertEqual(new.text, expected[old.block_id])
                    else:
                        self.assertEqual(old.payload, new.payload)
                # The native choice menu at block zero is deliberately unowned.
                self.assertEqual(before[0].payload, after[0].payload)

    def test_original_generation_story_is_outside_owned_ids(self):
        self.assertTrue(set(range(22)).isdisjoint(item["id"] for item in polish.CHANGES[622]))
        source = fixture(622)
        before = parse_dialogue(source).blocks
        after = parse_dialogue(polish.revise_dialogue(622, source)).blocks
        self.assertEqual([b.payload for b in before[:22]], [b.payload for b in after[:22]])

    def test_unknown_field_is_returned_without_parsing(self):
        source = b"Not a dialogue component"
        self.assertIs(polish.revise_dialogue(999, source), source)

    def test_target_wording_drift_fails_closed(self):
        item = polish.CHANGES[625][0]
        source = fixture(625, text_edit=(item["id"], "Unexpected revised scene.<Close>"))
        with self.assertRaisesRegex(polish.CanonicalDialogueError, "reviewed baseline"):
            polish.revise_dialogue(625, source)

    def test_target_dimension_drift_fails_closed(self):
        item = polish.CHANGES[625][0]
        with self.assertRaisesRegex(polish.CanonicalDialogueError, "dimensions changed"):
            polish.revise_dialogue(625, fixture(625, dimension_edit=(item["id"], 2)))

    def test_missing_target_fails_closed(self):
        with self.assertRaisesRegex(polish.CanonicalDialogueError, "missing"):
            polish.revise_dialogue(625, fixture(625, through=2))

    def test_whole_pass_is_idempotent_but_partial_application_fails(self):
        result = polish.revise_dialogue(625, fixture(625))
        self.assertIs(polish.revise_dialogue(625, result), result)
        item = polish.CHANGES[625][0]
        source = fixture(625, text_edit=(item["id"], item["text"]))
        with self.assertRaisesRegex(polish.CanonicalDialogueError, "partially applied"):
            polish.revise_dialogue(625, source)

    def test_old_metadata_constants_resolve_to_installed_text(self):
        for scene, changes in polish.CHANGES.items():
            original = parse_dialogue(fixture(scene)).blocks
            blocks = parse_dialogue(polish.revise_dialogue(scene, fixture(scene))).blocks
            for item in changes:
                with self.subTest(scene=scene, block=item["id"]):
                    self.assertEqual(polish.dialogue_id_for_text(scene, original, item["expected_text"]), item["id"])
                    self.assertEqual(polish.dialogue_id_for_text(scene, blocks, item["expected_text"]), item["id"])
                    self.assertEqual(polish.resolve_text(scene, item["text"]), item["text"])
        with self.assertRaisesRegex(polish.CanonicalDialogueError, "0 installed matches"):
            polish.dialogue_id_for_text(625, blocks, "Missing.<Close>")


class ActualPreparedFieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = (PROJECT_ROOT / "builds/soylent_system/soylent-v240-polish-20260926"
                / "Xenogears_Reimagined_soylent_system_soylent-v240-polish-20260926_CD2.bin")
        if not path.is_file():
            raise unittest.SkipTest("The explicit historical V240 image fixture is unavailable")
        image = Mode2Image(path)
        entries = image.read_index()
        first = image.read_directories()[FIELD_DIRECTORY].first_file
        loaded = {}
        for scene in (622, 565):
            index = directory_file_fat_index(first, FIRST_FIELD_LOCAL_FILE + 2 * scene)
            bundle = image.extract_entry(entries[index])
            graphics = image.extract_entry(entries[index + 1])
            parsed = parse_field(bundle)
            loaded[scene] = bundle, graphics, parsed
        bundle, graphics, parsed = loaded[622]
        components = tuple(part.data for part in parsed.parts)
        spec = replace(base.FINAL_GENERATION_SCENE,
                       patched_script_size=len(components[5]),
                       patched_script_sha256=hashlib.sha256(components[5]).hexdigest(),
                       patched_bundle_size=len(bundle), patched_bundle_sha256=hashlib.sha256(bundle).hexdigest())
        cls.field = base.PreparedField(spec, bundle, graphics, parsed.header, components, bundle)
        bundle, graphics, parsed = loaded[565]
        cls.donor = base.PreparedDonorField(base.DONOR_BY_SCENE[565], "V240 Service Manifold",
            bundle, graphics, parsed.header, tuple(part.data for part in parsed.parts), bundle, ())

    def verify_preservation(self, before, after):
        self.assertEqual(after.source_bundle, before.source_bundle)
        self.assertEqual(after.graphics, before.graphics)
        self.assertEqual(after.header[0x18C:], before.header[0x18C:])
        for index in range(9):
            if index != 7:
                self.assertEqual(after.components[index], before.components[index])
        self.assertEqual(tuple(part.data for part in parse_field(after.bundle).parts), after.components)

    def test_real_prepared_field_updates_spec_and_keeps_native_scene(self):
        after = polish.prepare_canonical_dialogue(self.field)
        self.assertIsInstance(after, base.PreparedField)
        self.verify_preservation(self.field, after)
        self.assertEqual(after.spec.patched_bundle_size, len(after.bundle))
        self.assertEqual(after.spec.patched_bundle_sha256, hashlib.sha256(after.bundle).hexdigest())
        self.assertEqual(after.spec.patched_script_sha256, self.field.spec.patched_script_sha256)
        old, new = parse_dialogue(self.field.components[7]).blocks, parse_dialogue(after.components[7]).blocks
        self.assertEqual([b.payload for b in old[:22]], [b.payload for b in new[:22]])
        self.assertEqual(story.story_metadata(self.field)["added_dialogue_ids"], story.story_metadata(after)["added_dialogue_ids"])
        self.assertEqual(closure.closure_metadata(self.field)["survivor_dialogue_ids"], closure.closure_metadata(after)["survivor_dialogue_ids"])

    def test_real_prepared_donor_keeps_identity_entries_and_actual_metadata(self):
        after = polish.prepare_canonical_dialogue(self.donor)
        self.assertIsInstance(after, base.PreparedDonorField)
        self.verify_preservation(self.donor, after)
        self.assertEqual(after.identity, self.donor.identity)
        self.assertEqual(after.entry_triangles, self.donor.entry_triangles)
        old = guidance.final_guidance_metadata((self.donor,))
        new = guidance.final_guidance_metadata((after,))
        self.assertEqual(old["service_closure"]["text"], guidance.TEXT[565])
        self.assertEqual(new["service_closure"]["text"], parse_dialogue(after.components[7]).blocks[16].text)
        self.assertNotEqual(old["service_closure"]["text"], new["service_closure"]["text"])


if __name__ == "__main__":
    unittest.main()
