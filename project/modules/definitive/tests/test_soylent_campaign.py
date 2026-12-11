"""Checked campaign boundaries and live-state preservation, without GPU claims."""
from dataclasses import replace
from pathlib import Path
import re
import struct
import unittest
from unittest.mock import patch

from modules.definitive import soylent_campaign as campaign
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_mass_driver_campaign import BoundaryVM
from modules.soylent_system import build as canonical
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


ROOT = Path(__file__).resolve().parents[3]
RETAIL = ROOT / "Xenogears (Disc 2).bin"
BASE = ROOT / "output/Xenogears_PW_CD2_mass_driver_standalone_v166.bin"
DONOR = ROOT / "work/soylent-development-20261019/cd1-story-script.bin"


class CampaignVM(BoundaryVM):
    """Extend the existing emitted-bytecode model with native GameProgress."""
    def run(self, pc, *, stop=(), limit=1000):
        for _ in range(limit):
            try:
                return super().run(pc, stop=stop, limit=limit)
            except AssertionError as error:
                match = re.fullmatch(r"Unexpected boundary instruction 87 at ([0-9A-F]{4})", str(error))
                if match is None:
                    raise
                instruction_pc = int(match[1], 16)
                self.word(0, struct.unpack_from("<H", self.code, instruction_pc + 1)[0] & 0x7FFF)
                pc = instruction_pc + 3
        raise AssertionError("Campaign boundary did not finish")


@unittest.skipUnless(RETAIL.is_file() and BASE.is_file() and DONOR.is_file(), "Audited local chapter discs are required")
class SoylentCampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = RetailDisc(RETAIL, 2)
        # Prepare through the real public API once, retaining the exact checked
        # canonical input for preservation comparisons. No canonical guards are
        # bypassed and no old prepared payload is imported from work/.
        original = canonical.prepare_campaign
        captured = []
        def capture(*args, **kwargs):
            value = original(*args, **kwargs)
            captured.append(value)
            return value
        with patch.object(canonical, "prepare_campaign", side_effect=capture):
            cls.output, cls.audit = campaign.prepare_soylent_campaign(
                cls.source.read, base_disc=BASE, donor_disc=DONOR)
        fields, donors, title = captured[0]
        cls.prepared = {item.spec.identity.scene if hasattr(item, "spec") else item.identity.scene: item
                        for item in (*fields, *donors)}
        cls.contract = campaign._load_contract()
        cls.records = {row["field"]: row for row in cls.contract["fields"]}
        cls.story = parse_field(cls.output[1952]).parts[5].data
        cls.entry = cls.audit["story"]["entry_pc"]

    def room_script(self, field):
        return parse_field(self.output[606 + 2 * field]).parts[5].data

    def vm(self, phase=0):
        vm = CampaignVM(self.story)
        vm.word(campaign.PHASE, phase)
        vm.state[0x1D34:0x1D37] = bytes((0, 1, 9))
        struct.pack_into("<H", vm.state, 0x1D32, 0x7FF)
        struct.pack_into("<H", vm.state, 0x2318, 0)
        vm.writes.clear()
        return vm

    def test_ownership_no_title_player_state_or_global_combat(self):
        self.assertEqual(set(self.output), set(campaign.OWNED_RESOURCES))
        self.assertEqual(len(self.output), 30)
        self.assertFalse(set(self.output) & {22, 36, 37, 38, 47, 1586, 1587, 2593, 2595, 2599, 2684, 2685, 2706, 2871, 2872, 4052})
        self.assertEqual(self.audit["runtime_status"], "untested")
        self.assertTrue(self.audit["normal_combat"])

    def test_targets_are_retail_dummies_or_original_facility(self):
        dummy = "aafefb97ceb8e4667c719b99c4250b286e03087315b61848d196300140a95a2c"
        for field, item in self.prepared.items():
            canonical_id = 606 + 2 * field
            if field in campaign.ANNEX_FIELDS:
                for resource in (canonical_id, canonical_id + 1):
                    data = self.source.read(resource)
                    self.assertEqual(len(data), 24)
                    self.assertEqual(campaign._sha(data), dummy)
            else:
                self.assertEqual(item.graphics, self.source.read(canonical_id + 1))
                self.assertNotIn(canonical_id + 1, self.output)

    def test_retail_story_only_five_byte_hook_changes(self):
        before, after = (parse_field(data) for data in (self.source.read(1952), self.output[1952]))
        original, modified = AtelScript(before.parts[5].data), AtelScript(after.parts[5].data)
        for index in range(9):
            if index != 5:
                self.assertEqual(before.parts[index].data, after.parts[index].data)
        self.assertEqual(original.to_bytes()[:original.bytecode_offset], modified.to_bytes()[:modified.bytecode_offset])
        self.assertEqual(original.bytecode[:campaign.STORY_HOOK], modified.bytecode[:campaign.STORY_HOOK])
        self.assertEqual(original.bytecode[campaign.STORY_HOOK + 5:], modified.bytecode[campaign.STORY_HOOK + 5:original.bytecode_size])
        self.assertEqual(original.bytecode[0x220:0x236], bytes.fromhex("FE1800FE1AFE1801FE1AC6FE1809FE1AFEA109800B80"))

    def test_entry_preserves_live_records_original_flags_and_mass_driver_state(self):
        vm = self.vm()
        before = bytes(vm.state)
        vm.run(self.entry)
        self.assertEqual(vm.field, (623, 0))
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.state[0x1930:0x1930 + campaign.PHASE], before[0x1930:0x1930 + campaign.PHASE])
        self.assertEqual(vm.state[0x1930 + 0x3E8:0x1930 + 0x400], before[0x1930 + 0x3E8:0x1930 + 0x400])
        self.assertEqual(vm.state[0x1D34:0x1D37], bytes((0, 1, 9)))
        self.assertEqual(int.from_bytes(vm.state[0x1D32:0x1D34], "little"), (1 << 0) | (1 << 1) | (1 << 9))
        self.assertEqual(int.from_bytes(vm.state[0x2318:0x231A], "little"), (1 << 0) | (1 << 1) | (1 << 9))
        self.assertEqual(set(vm.writes), {campaign.PHASE, *campaign.INITIAL_WORDS})
        for operand, expected in campaign.INITIAL_WORDS.items():
            self.assertEqual(vm.word(operand), expected)

    def test_resumed_entry_does_not_reset_quest_state(self):
        vm = self.vm(1)
        before = bytes(vm.state)
        vm.run(self.entry)
        self.assertEqual(vm.field, (623, 0))
        self.assertEqual(vm.writes, [])
        self.assertEqual(vm.state[:0x1D30], before[:0x1D30])

    def test_completed_entry_returns_to_original_aftermath(self):
        vm = self.vm(2)
        before = bytes(vm.state)
        vm.run(self.entry)
        self.assertEqual(vm.field, (618, 1))
        self.assertEqual(vm.word(0), 0x107)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(set(vm.writes), {0, campaign.PHASE})

    def test_all_353_storage_sites_are_explicit_and_guarded(self):
        count = 0
        for field, item in self.prepared.items():
            original = AtelScript(item.components[5])
            isolated = AtelScript(campaign._isolate_script(item.components[5], self.records[field]["legacy_variable_edits"]))
            expected = bytearray(original.bytecode)
            for edit in self.records[field]["legacy_variable_edits"]:
                count += 1
                self.assertEqual(original.bytecode[edit["pc"]:edit["pc"] + len(bytes.fromhex(edit["before"]))], bytes.fromhex(edit["before"]))
                struct.pack_into("<H", expected, edit["operand_pc"], edit["new_variable"])
            self.assertEqual(isolated.bytecode, bytes(expected))
        self.assertEqual(count, 353)

    def test_canonical_geometry_battles_native_text_and_other_components_preserved(self):
        for field, item in self.prepared.items():
            after = parse_field(self.output[606 + 2 * field])
            for index in range(9):
                if index not in (5, 7):
                    self.assertEqual(item.components[index], after.parts[index].data)
            old = parse_dialogue(item.components[7]).blocks
            new = parse_dialogue(after.parts[7].data).blocks
            self.assertEqual([block.payload for block in old], [block.payload for block in new[:len(old)]])
            self.assertEqual(len(new), len(old) + (field in campaign.DISCOVERY_RECORDS))

    def test_discoveries_are_player_controls_and_do_not_replace_directors(self):
        for field, (entity, slot, native_pc, bit, text) in campaign.DISCOVERY_RECORDS.items():
            original, adapted = AtelScript(self.prepared[field].components[5]), AtelScript(self.room_script(field))
            self.assertEqual(original.get_script_pointer(0, 1), adapted.get_script_pointer(0, 1))
            wrapper = adapted.get_script_pointer(entity, slot)
            vm = CampaignVM(self.room_script(field))
            vm.word(campaign.STATE, 1 << bit)
            self.assertEqual(vm.run(wrapper, stop=(native_pc,)), native_pc)
            parsed = parse_dialogue(parse_field(self.output[606 + 2 * field]).parts[7].data)
            self.assertEqual(parsed.blocks[-1].text, text)

    def test_campaign_arrival_uses_original_four_windows_only_from_673(self):
        script = self.room_script(623)
        editor = AtelScript(script)
        for previous in (621, 622, 4, 0):
            vm = CampaignVM(script)
            vm.word(4, previous)
            self.assertEqual(vm.run(campaign.ARRIVAL_PC), 0xF66)
        vm = CampaignVM(script)
        vm.word(4, 673)
        self.assertEqual(vm.run(campaign.ARRIVAL_PC, stop=(campaign.ARRIVAL_PC + 8,)), campaign.ARRIVAL_PC + 8)
        self.assertEqual(editor.bytecode[campaign.ARRIVAL_PC + 8:0xF67],
                         AtelScript(self.prepared[623].components[5]).bytecode[campaign.ARRIVAL_PC + 8:0xF67])

    def test_mercy_closure_commits_original_outcome_after_native_battle(self):
        script = self.room_script(622)
        editor = AtelScript(script)
        self.assertEqual(editor.bytecode[0x16BF:0x16C4], bytes.fromhex("710980FE7F"))
        vm = CampaignVM(script)
        vm.word(campaign.PHASE, 1)
        before = bytes(vm.state)
        vm.run(campaign.FINALE_COMMIT_PC)
        self.assertEqual(vm.field, (618, 1))
        self.assertEqual(vm.word(0), 0x107)
        self.assertEqual(vm.word(campaign.PHASE), 2)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(set(vm.writes[-2:]), {0, campaign.PHASE})

    def test_native_continue_does_not_run_entry_initializer(self):
        script = self.room_script(622)
        editor = AtelScript(script)
        normal = next(row["normal_update_pc"] for row in self.audit["rooms"] if row["field"] == 622)
        for phase in (0, 1):
            vm = CampaignVM(script)
            vm.word(campaign.PHASE, phase)
            vm.writes.clear()
            self.assertEqual(vm.run(editor.get_script_pointer(0, 1), stop=(normal,)), normal)
            self.assertEqual(vm.writes, [])
        vm = CampaignVM(script)
        vm.word(campaign.PHASE, 2)
        vm.run(editor.get_script_pointer(0, 1))
        self.assertEqual(vm.field, (618, 1))
        for field in (590, 622):
            before, after = AtelScript(self.prepared[field].components[5]), AtelScript(self.room_script(field))
            pc = before.get_script_pointer(0, 0)
            self.assertEqual(after.get_script_pointer(0, 0), pc)
            self.assertEqual(before.bytecode[pc:pc + 10], after.bytecode[pc:pc + 10])
            self.assertIn(bytes.fromhex("355400000040"), after.bytecode[pc:pc + 10])

    def test_original_pre_sufal_continue_reaches_boss_with_zero_private_bank(self):
        # Untouched retail No07/Break the Seal stores GP0102,0054=2 and a
        # zero new chapter bank.0054, not the saved old0002, selects Continue's
        # native PC entry. Its former(0,0) lies in containment materialF8.
        script = self.room_script(622)
        editor = AtelScript(script)
        original = AtelScript(self.prepared[622].components[5])
        self.assertEqual(original.bytecode[15:22], campaign.LEGACY_SAVE_ENTRY)
        self.assertEqual(editor.bytecode[15:22], campaign.SAFE_SAVE_ENTRY)
        # Ordinary campaign623->622 arrivals0/1 do not change.
        self.assertEqual(editor.bytecode[1:15], original.bytecode[1:15])
        vm = CampaignVM(script)
        for operand in range(0x03DA, 0x0400, 2):
            vm.word(operand, 0)
        vm.word(0, 0x0102)
        vm.word(2, 2)
        vm.word(0x54, 2)
        before = bytes(vm.state)
        vm.writes.clear()
        self.assertEqual(vm.run(editor.get_script_pointer(0, 0), stop=(0x145E,)), 0x145E)
        self.assertEqual(vm.word(0x54), 0)
        self.assertEqual(vm.writes, [0x54])
        # Zero flags lead to the native confrontation confirmation. Choosing
        # Yes reaches the ordinary boss opening, with no clinic/meld grants.
        self.assertEqual(vm.run(editor.get_script_pointer(29, 2), stop=(0x1A25,)), 0x1A25)
        vm.word(0x14, 1)
        self.assertEqual(vm.run(0x1A4B, stop=(0x1664,)), 0x1664)
        self.assertEqual(vm.run(0x1675, stop=(0x1680,)), 0x1680)
        self.assertEqual(editor.bytecode[0x16BF:0x16C4], bytes.fromhex("710980FE7F"))
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.state[0x1930 + 0x03DA:0x1930 + 0x0400], bytes(0x26))
        vm.run(campaign.FINALE_COMMIT_PC)
        self.assertEqual(vm.field, (618, 1))
        self.assertEqual(vm.word(0), 0x0107)
        self.assertEqual(vm.word(campaign.PHASE), 2)
        self.assertEqual(vm.word(campaign.STATE), 0)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])

    def test_legacy_arrival_guard_rejects_changed_entry_or_nonordinary_geometry(self):
        item = self.prepared[622]
        editor = AtelScript(item.components[5])
        data = bytearray(editor.to_bytes())
        data[editor.bytecode_offset + 15] ^= 1
        with self.assertRaises(campaign.SoylentCampaignError):
            campaign._legacy_generation_save_entry(AtelScript(data), item.components[1])
        walkmesh = bytearray(item.components[1])
        triangle_offset = struct.unpack_from("<I", walkmesh, 0x18)[0]
        material_offset = struct.unpack_from("<I", walkmesh, 0x14)[0]
        material = struct.unpack_from("<7H", walkmesh, triangle_offset + 15 * 14)[6]
        struct.pack_into("<I", walkmesh, material_offset + material * 4, 0xF8)
        with self.assertRaises(campaign.SoylentCampaignError):
            campaign._legacy_generation_save_entry(editor, bytes(walkmesh))

    def test_exact_native_return_cleanup_preserves_simultaneous_chapter_banks(self):
        script = parse_field(self.source.read(1842)).parts[5].data
        editor = AtelScript(script)
        self.assertEqual(editor.bytecode[0x750:0x753], bytes.fromhex("091E24"))
        vm = CampaignVM(script)
        vm.state[0x1D34:0x1D37] = bytes((0, 1, 9))
        struct.pack_into("<H", vm.state, 0x1D32, 0x203)
        struct.pack_into("<H", vm.state, 0x2318, 0x203)
        before = bytes(vm.state)
        vm.run(editor.get_script_pointer(30, 4))
        self.assertEqual(vm.state[0x1D34:0x1D37], b"\xFF" * 3)
        self.assertEqual(int.from_bytes(vm.state[0x1D32:0x1D34], "little"), 0x7FF)
        self.assertEqual(int.from_bytes(vm.state[0x2318:0x231A], "little"), 0)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.state[0x1930 + 0x3DA:0x1930 + 0x400], before[0x1930 + 0x3DA:0x1930 + 0x400])
        self.assertEqual(editor.bytecode[0x64:0x68], bytes.fromhex("797AFEA4"))

    def test_conflicting_owner_and_drifting_inputs_fail_closed(self):
        with self.assertRaises(campaign.SoylentCampaignError):
            campaign.prepare_soylent_campaign(self.source.read, base_disc=BASE, donor_disc=DONOR,
                                              replacements={1952: b"conflict"})
        item = self.prepared[622]
        with self.assertRaises(campaign.SoylentCampaignError):
            campaign._patch_room(replace(item, bundle=item.bundle + b"drift"), self.records[622])
        # A matching byte pair used as a jump target is not a variable. Field
        # 620 contains exactly this false positive in its old native script.
        original = AtelScript(self.prepared[620].components[5])
        pc = 0x03E7
        raw = original.bytecode[pc:pc + 8]
        self.assertEqual(raw[0], 2)
        self.assertEqual(raw[6:8], bytes.fromhex("FA03"))
        with self.assertRaises(campaign.SoylentCampaignError):
            campaign._isolate_script(self.prepared[620].components[5], [dict(
                pc=pc, operand_pc=pc + 6, old_variable=0x3FA,
                new_variable=campaign.STATE, before=raw.hex())])


if __name__ == "__main__":
    unittest.main()
