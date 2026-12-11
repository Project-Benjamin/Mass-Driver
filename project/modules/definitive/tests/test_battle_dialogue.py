"""Whole native battle-event archive coverage without changing event scripts."""
import hashlib
from pathlib import Path
import struct
import unittest

from modules.definitive import battle_dialogue as battle, dialogue
from modules.definitive.build import RetailDisc
from modules.definitive.item_spell_audit import archive_members, decode_member
from shared.tools import xgdialog_name_color as color


ROOT = Path(__file__).resolve().parents[3]


@unittest.skipUnless((ROOT / 'Xenogears (Disc 1).bin').is_file(), 'Configured USA retail media required')
class BattleDialogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readers = [RetailDisc(ROOT / f'Xenogears (Disc {disc}).bin', disc) for disc in (1, 2)]
        cls.source = cls.readers[0].read(battle.CANONICAL_ID)
        cls.originals = archive_members(cls.source, battle.MEMBER_COUNT)
        cls.output, cls.audit = battle.patch_battle_dialogue(cls.readers[0].read)
        cls.patched = cls.output[battle.CANONICAL_ID]
        cls.members = archive_members(cls.patched, battle.MEMBER_COUNT)

    def test_both_disc_native_directory_entries_are_identical_and_guarded(self):
        for reader in self.readers:
            source = reader.read(battle.CANONICAL_ID)
            self.assertEqual(source, self.source)
            self.assertEqual(hashlib.sha256(source).hexdigest(), battle.ARCHIVE_SHA256)
            output, audit = battle.patch_battle_dialogue(reader.read)
            self.assertEqual(output[battle.CANONICAL_ID], self.patched)
            self.assertEqual(audit['events'], 48)
            self.assertEqual(audit['blocks'], 357)
        for source in (b'', self.source[:-1], bytes([self.source[0] ^ 1]) + self.source[1:]):
            with self.assertRaisesRegex(battle.BattleDialogueError, 'Exact clean USA'):
                battle.patch_battle_dialogue(lambda canonical: source)

    def test_even_event_scripts_placeholders_and_unselected_members_stay_exact(self):
        changed = set(self.audit['changed_dialogue_members'])
        self.assertTrue(changed)
        self.assertTrue(all(member % 2 for member in changed))
        for member in range(96):
            if member not in changed:
                self.assertEqual(self.members[member], self.originals[member])
        for member in battle.EMPTY_MEMBER_IDS:
            self.assertEqual(decode_member(self.members[member]), battle.EMPTY_DIALOGUE)
        first = struct.unpack_from('<I', self.source, 4)[0]
        self.assertEqual(first, struct.unpack_from('<I', self.patched, 4)[0])
        self.assertEqual(self.patched[:4], self.source[:4])
        self.assertEqual(self.patched[4 + 96 * 4:first], self.source[4 + 96 * 4:first])
        self.assertTrue(all(pointer % 4 == 0 for pointer in struct.unpack_from('<96I', self.patched, 4)))

    def test_opening_two_live_fei_pages_and_body_text_are_lossless(self):
        before = dialogue.retail_blocks(decode_member(self.originals[3]))
        after = dialogue.retail_blocks(decode_member(self.members[3]))
        self.assertEqual(hashlib.sha256(decode_member(self.originals[3])).hexdigest(),
                         '43eeebf65def55c62203b45692d77b0f652d9e1a548bc9628999d0367e5a0fc5')
        self.assertTrue(before[0].text.startswith('Fei\n"Hiyaaaaa!"'))
        self.assertTrue(before[1].text.startswith('Fei\n"Huff,<Delay:8> huff<Delay:8>'))
        for index in (0, 1):
            self.assertEqual(after[index].payload, color.MARKER_BYTES + before[index].payload)
            self.assertEqual((after[index].width, after[index].height), (before[index].width, before[index].height))
        self.assertEqual(after[6].payload[:len(before[6].payload)], before[6].payload)

    def test_every_changed_member_preserves_all_original_text_controls_ids_and_dimensions(self):
        expected_blocks = expected_pages = 0
        for row in self.audit['members']:
            member = row['dialogue_member']
            if member in battle.EMPTY_MEMBER_IDS:
                continue
            original = decode_member(self.originals[member])
            expected, mark_audit = dialogue.mark_dialogue(original, name_color='green')
            actual = decode_member(self.members[member])
            self.assertEqual(actual[:len(expected)], expected)
            self.assertLessEqual(len(actual) - len(expected), 7)
            self.assertFalse(any(actual[len(expected):]))
            original_blocks = dialogue.retail_blocks(original)
            expected_blocks_after = dialogue.retail_blocks(expected)
            self.assertEqual(len(original_blocks), len(expected_blocks_after))
            for before, after in zip(original_blocks, expected_blocks_after):
                plain = after.text.replace(color.MARKER_TOKEN, '').replace(color.ORDINARY_TOKEN, '')
                self.assertEqual(plain, before.text)
                self.assertEqual((after.block_id, after.width, after.height),
                                 (before.block_id, before.width, before.height))
            expected_blocks += len(mark_audit['marked_block_ids'])
            expected_pages += mark_audit['named_pages']
        self.assertEqual(expected_blocks, 318)
        self.assertEqual(expected_pages, self.audit['named_pages'])
        self.assertEqual(self.audit['page_status_counts'].get('inline_name_review', 0), 0)
        self.assertEqual(self.audit['page_status_counts'].get('name_width_review', 0), 0)

    def test_additional_native_labels_and_unnamed_continuations_use_existing_page_policy(self):
        for member, block in ((11, 0), (21, 8), (33, 0), (77, 2)):
            text = dialogue.retail_blocks(decode_member(self.members[member]))[block].text
            self.assertTrue(text.startswith(color.MARKER_TOKEN))
        spectators = dialogue.retail_blocks(decode_member(self.members[33]))[1]
        decision = dialogue.speaker_decision(spectators, name_color='green')
        self.assertEqual(decision.marked_pages, (0, 1, 3))
        self.assertIn('<New>' + color.ORDINARY_TOKEN + 'The remaining', spectators.text)
        pirate = dialogue.retail_blocks(decode_member(self.members[11]))[0]
        self.assertIn('<New>' + color.ORDINARY_TOKEN + 'You come jumping', pirate.text)
        # Native unnamed cries, computer messages and narration gain no label.
        for member, block in ((9, 0), (5, 0), (39, 0), (43, 1), (59, 3)):
            old = dialogue.retail_blocks(decode_member(self.originals[member]))[block]
            new = dialogue.retail_blocks(decode_member(self.members[member]))[block]
            self.assertEqual(new.payload[:len(old.payload)], old.payload)

    def test_composition_is_idempotent_and_rejects_unknown_archive_replacements(self):
        sentinel = bytes(range(100))
        originals = {38: sentinel, 2594: b'composed descriptions'}
        result, _ = battle.patch_battle_dialogue(self.readers[0].read, originals)
        self.assertEqual(originals, {38: sentinel, 2594: b'composed descriptions'})
        self.assertEqual(result[38], sentinel)
        self.assertEqual(result[2594], originals[2594])
        self.assertEqual(battle.patch_battle_dialogue(self.readers[0].read, result)[0], result)
        self.assertEqual(battle.patch_battle_dialogue(self.readers[0].read, {battle.CANONICAL_ID: self.source})[0][battle.CANONICAL_ID], self.patched)
        with self.assertRaisesRegex(battle.BattleDialogueError, 'Unknown preceding'):
            battle.patch_battle_dialogue(self.readers[0].read, {battle.CANONICAL_ID: self.patched + b'foreign'})


if __name__ == '__main__':
    unittest.main()
