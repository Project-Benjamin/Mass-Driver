"""Native arrival portraits, held input, and original-field preservation."""
from dataclasses import replace
import unittest

from modules.soylent_system.tools import surface_soylent_arrival as arrival
from modules.soylent_system.tests.disc_fixtures import source_disc_path
from modules.soylent_system.tests.test_build_surface_soylent_campaign import _run_appointment_vm
from modules.soylent_system.tests.test_surface_soylent_canonical_scene import Probe
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue
from shared.tools.xgfield import FIELD_HEADER_MINIMUM, SIZE_TABLE_OFFSET, parse_field
from shared.tools.xgscript import AtelScript
from modules.soylent_system import build as campaign


class ArrivalTests(unittest.TestCase):
    def test_only_title_arrival_runs_the_cover_identity_exchange(self):
        pc = 0x400
        code = bytes(pc) + arrival.arrival_action(pc, (2, 3, 4, 5))
        for previous in (0, 4, 490, 621, 622, 623):
            with self.subTest(previous=previous):
                state = {4: previous, campaign.STATE_OPERAND: 0xFFFF, campaign.APPOINTMENT_OPERAND: 0x1234}
                result = _run_appointment_vm(code, start_pc=pc, variables=state, stop_pcs=(len(code) - 1,))
                self.assertEqual(result['dialogue_ids'], (2, 3, 4, 5) if previous == 4 else ())
                self.assertEqual([event for event in result['events'] if event[0] == 'dialogue'],
                    [('dialogue', 2, 2), ('dialogue', 3, 3), ('dialogue', 4, 4), ('dialogue', 5, 2)]
                    if previous == 4 else [])
                self.assertEqual(result['bit_writes'], ())
                self.assertEqual(result['variables'], state)
                self.assertEqual(result['variables'][campaign.STATE_OPERAND], 0xFFFF)
                self.assertEqual(result['variables'][campaign.APPOINTMENT_OPERAND], 0x1234)
                self.assertIsNone(result['field_change'])
                self.assertEqual(result['control_suspends'], int(previous == 4))
                self.assertEqual(result['control_restores'], int(previous == 4))

    def test_quotes_are_unchanged_and_fit_four_native_portrait_windows(self):
        self.assertEqual(arrival.TEXTS, (
            '"Another Soylent System...\nWhy are people coming here?"<Close>',
            '"They think it will stop the\nchanges. We have to find out\nwhat is happening to them."<Close>',
            '"Then let us enter as\npatients. Use an assumed\nname, Fei. We should avoid\nattention for now."<Close>',
            '"All right. But after what we\nsaw in Solaris, I don\'t trust\nwhat they call treatment."<Close>',
        ))
        blocks = parse_dialogue(encode_dialogue(tuple(
            DialogueBlockSpec(i, 58, 5, text) for i, text in enumerate(arrival.TEXTS)))).blocks
        self.assertEqual(len(blocks), 4)
        for block in blocks:
            self.assertFalse(campaign._campaign_dialogue_layout_issues(block))
            self.assertNotIn('<New>', block.text)
            self.assertNotRegex(block.text, r'^(Fei|Elly|Citan)\n')

    def test_held_cross_cannot_skip_a_speaker_or_restore_control_early(self):
        pc = 0x400
        code = bytes(pc) + arrival.arrival_action(pc, (2, 3, 4, 5))
        run = Probe(code, pc=pc, variables={4: 4})
        run.pad_buttons = campaign.base.mass_driver.PAD_MASK_CROSS
        for _ in range(120):
            run.step()
        self.assertEqual(run.presentations, [])
        self.assertFalse(run.control)

        for expected_count in range(1, 5):
            run.pad_buttons = 0
            for _ in range(120):
                event = run.step()
                if event and event[0] == 'dialogue':
                    break
            else:
                self.fail('Releasing Cross did not reach the next speaker')
            self.assertEqual(len(run.presentations), expected_count)
            run.pad_buttons = campaign.base.mass_driver.PAD_MASK_CROSS
            for _ in range(120):
                run.step()
            self.assertEqual(len(run.presentations), expected_count)
            self.assertFalse(run.control)
        self.assertEqual(run.presentations, [
            (2, 2, 'Fei', 1), (3, 3, 'Elly', 1),
            (4, 4, 'Citan', 1), (5, 2, 'Fei', 1)])
        run.pad_buttons = 0
        run.finish(stop_before=len(code) - 1)
        self.assertTrue(run.control)
        self.assertIsNone(run.portrait)
        self.assertFalse(any(event[0] == 'write' for event in run.events))

    def test_wrong_window_count_fails_before_emitting_a_partial_scene(self):
        for ids in ((), (2,), (2, 3, 4), (2, 3, 4, 5, 6)):
            with self.subTest(ids=ids), self.assertRaises(campaign.SurfaceCampaignBuildError):
                arrival.arrival_action(0x400, ids)


class ArrivalFieldPreservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source, donor = source_disc_path('mass_driver_base'), source_disc_path('pw_disc1')
        if not source.is_file() or not donor.is_file():
            raise unittest.SkipTest('Configured chapter discs are unavailable')
        fields, _, _ = campaign._prepare_v240_foundation(source, donor, include_title=False)
        cls.before = next(item for item in fields if item.spec.identity.scene == 623)
        cls.other = next(item for item in fields if item.spec.identity.scene != 623)
        cls.after = arrival.prepare_arrival(cls.before)

    def test_existing_dialogue_and_all_other_field_data_remain_exact(self):
        before = parse_dialogue(self.before.components[7]).blocks
        after = parse_dialogue(self.after.components[7]).blocks
        self.assertEqual(len(after), len(before) + 4)
        self.assertEqual([block.payload for block in before], [block.payload for block in after[:len(before)]])
        self.assertEqual([(block.width, block.height) for block in before],
                         [(block.width, block.height) for block in after[:len(before)]])
        self.assertEqual([block.text for block in after[len(before):]], list(arrival.TEXTS))
        old, new = AtelScript(self.before.components[5]), AtelScript(self.after.components[5])
        self.assertEqual(new.bytecode[:old.bytecode_size], old.bytecode)
        for entity in range(old.entity_count):
            for slot in range(32):
                if (entity, slot) != (0, 1):
                    self.assertEqual(old.get_script_pointer(entity, slot), new.get_script_pointer(entity, slot))
        for index in (0, 1, 2, 3, 4, 6, 8):
            self.assertEqual(self.before.components[index], self.after.components[index])
        self.assertEqual(self.before.graphics, self.after.graphics)
        self.assertEqual(self.before.header[:SIZE_TABLE_OFFSET], self.after.header[:SIZE_TABLE_OFFSET])
        self.assertEqual(self.before.header[FIELD_HEADER_MINIMUM:], self.after.header[FIELD_HEADER_MINIMUM:])
        self.assertEqual(tuple(part.data for part in parse_field(self.after.bundle).parts), self.after.components)

    def test_occupied_director_or_repeated_application_fails_closed(self):
        old = AtelScript(self.before.components[5])
        old.set_script_pointer(0, 1, 0x20)
        parts = list(self.before.components); parts[5] = old.to_bytes()
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            arrival.prepare_arrival(replace(self.before, components=tuple(parts)))
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            arrival.prepare_arrival(self.after)
        self.assertIs(arrival.prepare_arrival(self.other), self.other)


if __name__ == '__main__':
    unittest.main()
