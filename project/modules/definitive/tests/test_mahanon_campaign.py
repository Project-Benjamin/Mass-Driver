"""Retail boundaries, player-triggered records and live-state preservation.

The bounded ATEL model acknowledges presentation/loading instructions. It
does not simulate the GPU, menu UI, memory-card I/O or complete battles.
"""
from pathlib import Path
import json
import re
import struct
import unittest

from modules.definitive import mahanon_campaign as campaign
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_mass_driver_campaign import BoundaryVM
from modules.mass_driver import build as md
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


ROOT = Path(__file__).resolve().parents[3]
RETAIL = ROOT / "Xenogears (Disc 2).bin"


class MahanonVM(BoundaryVM):
    """Execute actual emitted control/menu branches against sentinel records."""
    def __init__(self, script):
        super().__init__(script)
        self.choices = []
        self.dialogue = []
        self.menus = []
        self.menu_arg = 0
        self.member_selection = None
        self.menu_calls = []
        self.heals = []
        self.entity_calls = []
        self.initialized = []
        self.follow_updates = 0

    def execute(self, pc, *, stop=(), limit=3000):
        stack = []
        for _ in range(limit):
            if pc in stop:
                return pc
            c, op = self.code, self.code[pc]
            if op in (0, 0x5B):
                return pc
            if op == 1:
                pc = int.from_bytes(c[pc + 1:pc + 3], "little")
            elif op == 2:
                left, right, target = (int.from_bytes(c[pc + a:pc + a + 2], "little") for a in (1, 3, 6))
                mode = c[pc + 5]
                if mode == 0x40:
                    succeeds = self.word(left) == right
                elif mode == 0x41:
                    succeeds = self.word(left) != right
                elif mode == 0x46:
                    succeeds = bool(self.word(left) & right)
                else:
                    raise AssertionError(f"Unexpected Mahanon comparison{mode:02X}")
                pc = pc + 8 if succeeds else target
            elif op == 5:
                stack.append(pc + 3)
                pc = int.from_bytes(c[pc + 1:pc + 3], "little")
            elif op == 0x0D:
                pc = stack.pop()
            elif op == 9:
                self.entity_calls.append((c[pc + 1], c[pc + 2] & 31))
                if self.entity_calls[-1] == (0, 5):
                    # Acknowledge the native operator animation's completion,
                    # without pretending this model renders or times it.
                    self.word(0x412, 0xC00)
                pc += 3
            elif op == 0x35:
                operand, value = struct.unpack_from("<HH", c, pc + 1)
                self.word(operand, value if c[pc + 5] == 0x40 else self.word(value))
                pc += 6
            elif op in (0x3A, 0x3B):
                operand, bit = struct.unpack_from("<HH", c, pc + 1)
                self.word(operand, self.word(operand) | 1 << bit if op == 0x3A else self.word(operand) & ~(1 << bit))
                pc += 6
            elif op == 0x31:
                pc = int.from_bytes(c[pc + 3:pc + 5], "little")
            elif op in (0xF5, 0xD2):
                self.dialogue.append(int.from_bytes(c[pc + 1:pc + 3], "little"))
                pc += 4
            elif op == 0xA9:
                if not self.choices:
                    raise AssertionError("A native choice was reached without a modeled answer")
                self.word(0x14, self.choices.pop(0))
                pc += 2
            elif op == 0x16:
                selector = int.from_bytes(c[pc + 1:pc + 3], "little") & 0x7FFF
                char = self.state[0x1D34 + selector - 0xFD] if 0xFD <= selector <= 0xFF else selector
                self.initialized.append(char)
                pc += 3
            elif op == 0xA7:
                self.follow_updates += 1
                pc += 1
            elif op == 0x12:
                field, parameter = struct.unpack_from("<HH", c, pc + 1)
                self.field = (field & 0xFFF, parameter & 0x7FFF)
                self.gear_load = bool(field & 0x4000)
                return pc
            elif op == 0x79 or op == 0x7A:
                self.heals.append(op)
                pc += 1
            elif op == 0xFE:
                ext = c[pc + 1]
                if ext == 0x19:
                    party = [v for v in self.state[0x1D34:0x1D37] if v not in (0xFF, c[pc + 2])]
                    self.state[0x1D34:0x1D37] = bytes(party + [0xFF] * (3 - len(party)))
                    pc += 3
                elif ext == 0xA4:
                    self.heals.append(ext)
                    pc += 2
                elif ext == 0x99:
                    self.menu_arg = c[pc + 2] ^ 1
                    pc += 3
                elif ext == 0x55:
                    self.menus.append(self.menu_arg)
                    pc += 2
                elif ext == 0x56:
                    self.menu_calls.append(int.from_bytes(c[pc + 2:pc + 4], "little"))
                    if self.member_selection is not None:
                        self.state[0x1D34:0x1D37] = bytes(self.member_selection)
                    pc += 4
                elif ext == 0x9F:
                    character = int.from_bytes(c[pc + 3:pc + 5], "little") & 0x7FFF
                    value = int.from_bytes(self.state[0x2318:0x231A], "little")
                    value = value | 1 << character if c[pc + 2] == 0 else value & ~(1 << character)
                    self.state[0x2318:0x231A] = struct.pack("<H", value)
                    pc += 5
                elif ext == 0x0D:
                    pc += 4
                elif ext in (0x53, 0x54, 0x87):
                    pc += 2
                else:
                    raise AssertionError(f"Unmodeled Mahanon extension{ext:02X} at{pc:04X}")
            elif op in (0x26, 0x74, 0xA1, 0x9A, 0xEF):
                pc += 3
            elif op == 0x9B:
                pc += 5
            elif op == 0xD0 or op == 0xF1:
                pc += 11
            elif op in (0xF4, 0x6F):
                pc += 2
            elif op in (0xBC, 0x14, 0x33, 0x9C):
                pc += 1
            elif op == 0x5A:
                # A yield is a useful finite boundary for the room's idle loop.
                return pc
            else:
                raise AssertionError(f"Unmodeled Mahanon opcode{op:02X} at{pc:04X}")
        raise AssertionError("Mahanon control path did not reach a finite boundary")


@unittest.skipUnless(RETAIL.is_file(), "Checked USA retail Disc2 required")
class MahanonCampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retail = RetailDisc(RETAIL, 2)
        cls.output, cls.audit = campaign.prepare_mahanon_campaign(cls.retail.read)
        cls.rooms = {f: parse_field(cls.output[606 + 2 * f]) for f in campaign.FIELDS}
        cls.reports = {r["field"]: r for r in cls.audit["rooms"]}

    def vm(self, field, *, state=0):
        vm = MahanonVM(self.rooms[field].parts[5].data)
        vm.word(campaign.STATE, state)
        vm.word(0, 0x120 if field == 653 else 0x122)
        vm.state[0x1D34:0x1D37] = bytes((0, 9, 3))
        vm.state[0x2318:0x231A] = bytes(2)
        vm.writes.clear()
        return vm

    def test_only_two_original_bundles_no_graphics_donors_or_boss_resources(self):
        self.assertEqual(set(self.output), {1912, 1916})
        self.assertEqual(self.audit["allocated_resources"], [])
        self.assertEqual(self.audit["private_state_words"], [0x3D6])
        self.assertEqual(self.audit["runtime_status"], "untested")
        self.assertFalse(self.audit["new_random_battles"])
        self.assertTrue(self.audit["normal_combat"])

    def test_all_geometry_models_actor_sprite_encounter_and_original_text_stay_retail(self):
        for f, after in self.rooms.items():
            before = parse_field(self.retail.read(606 + 2 * f))
            self.assertEqual(before.header[:0x100], after.header[:0x100])
            for component in set(range(9)) - {5, 7}:
                self.assertEqual(before.parts[component].data, after.parts[component].data)
            old_text, new_text = (parse_dialogue(x.parts[7].data).blocks for x in (before, after))
            self.assertEqual([x.payload for x in old_text], [x.payload for x in new_text[:len(old_text)]])
            old, new = (AtelScript(x.parts[5].data) for x in (before, after))
            expected = bytearray(old.bytecode)
            if f == 653:
                expected[1:22] = md._pack_field_entry(campaign.WRECK_VISIBLE_ENTRY) * 3
            if f == 655:
                p = self.reports[f]["presentation_pc"]
                expected[0x74B:0x750] = md._jump(p) + b"\x0E\x0E"
                expected[0x86A:0x86F] = md._jump(0x86F) + b"\x0E\x0E"
            self.assertEqual(new.bytecode[:old.bytecode_size], expected)
            self.assertEqual(old.to_bytes()[:0x84], new.to_bytes()[:0x84])

    def test_native_preparation_menu_and_member_selection_body_byte_identical(self):
        old = AtelScript(parse_field(self.retail.read(1912)).parts[5].data)
        new = AtelScript(self.rooms[653].parts[5].data)
        self.assertEqual(new.bytecode[0x1E0:0x263], old.bytecode[0x1E0:0x263])
        self.assertEqual(new.bytecode[0x1FF:0x209], bytes.fromhex("FE9900FE55FE87FE9901"))
        self.assertEqual(new.bytecode[0x219:0x21F], bytes.fromhex("FE560804FE87"))

    def test_all_wreck_arrivals_fix_only_the_21_occluded_entry_bytes(self):
        old = AtelScript(parse_field(self.retail.read(1912)).parts[5].data)
        new = AtelScript(self.rooms[653].parts[5].data)
        for parameter in (0, 1, 2):
            self.assertEqual(md._read_field_entry(old.to_bytes(), parameter), campaign.WRECK_NATIVE_ENTRY)
            entry = md._read_field_entry(new.to_bytes(), parameter)
            self.assertEqual(entry, md.FieldEntryAddition(0, -2200, 0, 0, 4))
            campaign.room._ordinary_routes(self.rooms[653].parts[1].data,
                (entry.x, entry.z), [(0, -900), (-450, 400), (450, 400), campaign.DESCENT])
            # Native entry setup writes orbit AF9E6, not view AF98C. The
            # preserved dolly produces measured view-1536 on native r6.
            self.assertEqual(((entry.camera_direction + 4) & 7) << 9, 0x800)
        differences = {i for i in range(old.bytecode_size) if old.bytecode[i] != new.bytecode[i]}
        self.assertTrue(differences)
        self.assertLessEqual(differences, set(range(1, 22)))
        self.assertEqual(new.bytecode[22:old.bytecode_size], old.bytecode[22:])

    def test_first_entry_and_cold_continue_keep_live_state_and_can_decline(self):
        for parameter in (0, 2):
            with self.subTest(parameter=parameter):
                vm = self.vm(653)
                vm.word(2, parameter)
                vm.word(0x54, 2)
                before = bytes(vm.state)
                for actor in (1, 2, 3):
                    vm.execute(vm.script.get_script_pointer(actor, 0))
                vm.execute(self.reports[653]["director_pc"])
                self.assertEqual(bytes(vm.state), before)
                self.assertEqual(vm.initialized, [0, 9, 3])
                vm.choices = [2]
                vm.execute(self.reports[653]["descent_pc"])
                self.assertIsNone(vm.field)
                self.assertEqual(vm.word(campaign.STATE), 1)
                self.assertEqual(vm.state[:0x1930], before[:0x1930])
                self.assertEqual(vm.state[0x1930 + 0x3D8:], before[0x1930 + 0x3D8:])
                self.assertEqual(vm.word(0), 0x120)
                self.assertEqual(vm.word(2), parameter)
                self.assertEqual(vm.word(0x54), 2)

    def test_actual_menu_branch_then_original_gear_transition(self):
        vm = self.vm(653)
        vm.choices = [1, 0, 2]  # descend, nativeOpenMenu, nativeStart
        # Execute through the helper; stop on the original yield just before
        # transition, then execute the exact transition as the next frame.
        pc = vm.execute(self.reports[653]["descent_pc"])
        self.assertEqual(vm.menus, [1])
        self.assertEqual(vm.menu_arg, 0)
        vm.execute(pc + 1)
        self.assertEqual(vm.field, (654, 0))
        self.assertTrue(vm.gear_load)
        self.assertEqual(vm.word(0), 0x120)

    def test_member_menu_return_script_retains_live_selection_then_exits(self):
        vm = self.vm(653)
        before = bytes(vm.state[:0x1930])
        vm.member_selection = (0, 9, 6)
        vm.choices = [1, 1]
        pc = vm.execute(self.reports[653]["descent_pc"])
        vm.execute(pc + 1)
        self.assertEqual(vm.menu_calls, [0x408])
        self.assertEqual(vm.state[0x1D34:0x1D37], bytes((0, 9, 6)))
        self.assertEqual(vm.state[:0x1930], before)
        self.assertEqual(vm.field, (654, 0))

    def test_native_member_menu_reload_reinitializes_changed_party_at_visible_entry1(self):
        # Native r5 Sony evidence shows member selection may reload653 before
        # the helper returns. Model that fresh field initialization explicitly,
        # separate from the helper-return bytecode path above.
        vm = self.vm(653, state=1 << campaign.ASSESSED)
        vm.state[0x1D34:0x1D37] = bytes((0, 9, 4))
        vm.word(2, 1)
        vm.word(0x54, 2)
        before = bytes(vm.state)
        for actor in (1, 2, 3):
            vm.execute(vm.script.get_script_pointer(actor, 0))
            vm.execute(vm.script.get_script_pointer(actor, 1))
        vm.execute(self.reports[653]["director_pc"])
        self.assertEqual(md._read_field_entry(vm.script.to_bytes(), 1), campaign.WRECK_VISIBLE_ENTRY)
        self.assertEqual(vm.initialized, [0, 9, 4])
        self.assertEqual(bytes(vm.state), before)
        self.assertEqual(vm.follow_updates, 3)
        vm.choices = [2]
        vm.execute(self.reports[653]["descent_pc"])
        self.assertIsNone(vm.field)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.word(campaign.STATE), 1 << campaign.ASSESSED)
        self.assertEqual(self.reports[653]["native_member_change_reload_parameter"], 1)
        self.assertEqual(self.reports[653]["native_cold_continue_parameter"], 2)
        self.assertIn("File/Save disabled", self.reports[655]["native_save_context"])

    def test_dynamic_exploration_slots_match_any_live_selection_without_captured_records(self):
        for party in ((0, 9, 3), (0, 4, 6), (0, 7, 0xFF)):
            vm = self.vm(653)
            vm.state[0x1D34:0x1D37] = bytes(party)
            for actor in (1, 2, 3):
                vm.execute(vm.script.get_script_pointer(actor, 0))
                vm.execute(vm.script.get_script_pointer(actor, 1))
            self.assertEqual(vm.initialized, list(party))
            self.assertEqual(vm.follow_updates, 3)

    def test_native_razael_heals_withdrawal_once_and_zero_bank_legacy_path(self):
        vm = self.vm(655)
        before = bytes(vm.state[:0x1930])
        vm.execute(self.reports[655]["director_pc"], stop=(campaign.RZ_INTRO,))
        self.assertEqual(vm.heals, [0x79, 0x7A, 0xA4])
        self.assertEqual(vm.state[0x1D34:0x1D37], bytes((0, 3, 0xFF)))
        self.assertEqual(vm.state[:0x1930], before)
        self.assertEqual(vm.word(campaign.STATE), 1 << campaign.ARRIVED)
        vm.heals.clear()
        vm.execute(self.reports[655]["director_pc"], stop=(campaign.RZ_INTRO,))
        self.assertEqual(vm.heals, [])
        self.assertEqual(vm.word(0), 0x122)

    def test_system_data_stays_optional_repeatable_and_preserves_live_records_and_all_chapter_banks(self):
        vm = self.vm(655)
        vm.word(campaign.FREE, 1)
        before = bytes(vm.state)
        vm.choices = [0]
        vm.execute(self.reports[655]["records_pc"])
        self.assertEqual(vm.dialogue[-5:], list(range(11, 16)))
        self.assertNotIn(16, vm.dialogue)
        self.assertEqual(vm.word(campaign.REQUEST), 0)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.state[0x1930 + 0x3D8:], before[0x1930 + 0x3D8:])
        vm.choices, vm.dialogue = [0], []
        vm.execute(self.reports[655]["records_pc"])
        self.assertEqual(vm.dialogue[-5:], list(range(11, 16)))

    def test_power_first_shows_original_system_facts_before_zohar_without_extra_walk(self):
        vm = self.vm(655)
        vm.word(campaign.FREE, 1)
        vm.choices = [1]
        vm.execute(self.reports[655]["records_pc"])
        self.assertEqual(vm.dialogue[-6:], list(range(11, 17)))
        self.assertEqual(vm.word(campaign.REQUEST), 1)
        self.assertTrue(vm.word(campaign.STATE) & 1 << campaign.SYSTEMS_READ)
        self.assertFalse(vm.word(campaign.STATE) & 1 << campaign.CAPTURE)
        blocks = self.reports[655]["blocks"]
        self.assertLess(vm.dialogue.index(blocks["computer"]), vm.dialogue.index(11))

    def test_power_after_system_read_does_not_repeat_exposition(self):
        vm = self.vm(655, state=1 << campaign.SYSTEMS_READ)
        vm.word(campaign.FREE, 1)
        vm.choices = [1]
        vm.execute(self.reports[655]["records_pc"])
        self.assertEqual(vm.dialogue[-1:], [16])
        self.assertFalse(set(range(11, 16)) & set(vm.dialogue))

    def test_canceled_record_never_advances_or_heals(self):
        vm = self.vm(655)
        vm.word(campaign.FREE, 1)
        before = bytes(vm.state[:0x1930])
        vm.choices = [2]
        vm.execute(self.reports[655]["records_pc"])
        self.assertEqual(vm.word(campaign.STATE), 0)
        self.assertEqual(vm.word(campaign.REQUEST), 0)
        self.assertEqual(vm.heals, [])
        self.assertEqual(vm.state[:0x1930], before)

    def test_actual_director_restages_then_resumes_native_interruption_in_its_own_context(self):
        vm = self.vm(655, state=1 << campaign.ARRIVED | 1 << campaign.SYSTEMS_READ)
        vm.word(campaign.REQUEST, 1)
        vm.word(campaign.FREE, 1)
        before = bytes(vm.state)
        vm.execute(self.reports[655]["idle_pc"], stop=(campaign.RZ_RESUME,))
        self.assertEqual(vm.entity_calls, [(2, 4), (0, 5)])
        self.assertEqual(vm.word(campaign.FREE), 0)
        self.assertTrue(vm.word(campaign.STATE) & 1 << campaign.CAPTURE)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.state[0x1930 + 0x3D8:], before[0x1930 + 0x3D8:])
        self.assertEqual(vm.heals, [])

    def test_pc_updates_return_to_the_exact_original_staging_and_original_slot_locals_remain(self):
        old = AtelScript(parse_field(self.retail.read(1916)).parts[5].data)
        for actor, char in campaign.RZ_CAST.items():
            vm = self.vm(655)
            new = vm.script
            self.assertEqual(new.get_script_pointer(actor, 0), old.get_script_pointer(actor, 0))
            init = old.get_script_pointer(actor, 0)
            self.assertEqual(new.bytecode[init:init + 12], old.bytecode[init:init + 12])
            self.assertEqual(new.bytecode[init + 7:init + 12], b"\xFE\x8B" + struct.pack("<H", campaign.RZ_CAST_LOCALS[actor]) + b"\0")
            vm.word(campaign.FREE, 1)
            vm.execute(new.get_script_pointer(actor, 1))
            self.assertEqual(vm.follow_updates, 1)
            vm.word(campaign.FREE, 0)
            self.assertEqual(vm.execute(new.get_script_pointer(actor, 1), stop=(old.get_script_pointer(actor, 1),)), old.get_script_pointer(actor, 1))

    def test_all_actual_native_boss_heals_operator_scripts_and_private_entry_bytes_preserved(self):
        old = AtelScript(parse_field(self.retail.read(1916)).parts[5].data)
        new = AtelScript(self.rooms[655].parts[5].data)
        for lo, hi in ((0x6D7, 0x6DE), (0x228, 0x23C), (0x23C, 0x27F), (0x7F7, 0x86A), (0x86F, 0x8FF)):
            self.assertEqual(new.bytecode[lo:hi], old.bytecode[lo:hi])
        self.assertEqual(new.bytecode[0x8F1:0x8FD], bytes.fromhex("FE840D80048090820080FE7F"))
        deus = AtelScript(parse_field(self.retail.read(1914)).parts[5].data)
        self.assertEqual(deus.bytecode[0x4F7B:0x4F80], bytes.fromhex("710C80FE7F"))
        self.assertEqual(deus.bytecode[0x4FAC:0x4FAF], bytes.fromhex("872281"))
        self.assertFalse(set(self.output) & {1910, 1914, 1918, 1592, 1840, 1920, 1844, 1152})

    def test_native_geometry_validates_interaction_approaches_and_rejects_actual_gap(self):
        campaign.room._ordinary_routes(self.rooms[653].parts[1].data, (0, -2200), [campaign.DESCENT])
        campaign.room._ordinary_routes(self.rooms[655].parts[1].data, (-216, 1885), [campaign.CITAN_POSITION, (-1300, 410)])
        self.assertLessEqual(abs(campaign.CITAN_POSITION[1] - 410), 24 * 2 + 16)
        self.assertLessEqual(abs(campaign.DESCENT[1] + 310), 30 * 2 + 16)
        with self.assertRaises(campaign.room.NisanCampaignError):
            campaign.room._ordinary_routes(self.rooms[653].parts[1].data, (0, -2200), [(0, 700)])

    def test_prior_replacements_are_preserved_and_own_or_protected_preimage_changes_rejected(self):
        prior = {47: b"independent selected battle fixes", 1840: b"existing campaign hook"}
        merged, _ = campaign.prepare_mahanon_campaign(self.retail.read, prior)
        self.assertEqual({i: merged[i] for i in prior}, prior)
        with self.assertRaises(campaign.MahanonCampaignError):
            campaign.prepare_mahanon_campaign(self.retail.read, {1912: self.retail.read(1912)})
        for resource in (1912, 1913, 1914, 1916, 1917):
            def altered(i):
                data = self.retail.read(i)
                return data[:-1] + bytes((data[-1] ^ 1,)) if i == resource else data
            with self.subTest(resource=resource), self.assertRaises(campaign.MahanonCampaignError):
                campaign.prepare_mahanon_campaign(altered)

    def test_new_local_words_are_absent_from_original_scripts_and_old_chapter_banks_are_disjoint(self):
        from modules.definitive import nisan_campaign, soylent_campaign, mass_driver_campaign
        self.assertLess(campaign.STATE, nisan_campaign.STATE)
        self.assertNotIn(campaign.STATE, soylent_campaign.INITIAL_WORDS)
        self.assertNotEqual(campaign.STATE, mass_driver_campaign.PHASE)
        for field in campaign.FIELDS:
            code = AtelScript(parse_field(self.retail.read(606 + field * 2)).parts[5].data).bytecode
            for operand in (campaign.FREE, campaign.REQUEST, 0x4A4):
                self.assertNotIn(struct.pack("<H", operand), code)

    def test_new_text_fits_native_font_grid_and_has_no_premature_private_revelations(self):
        from modules.soylent_system.build import _campaign_dialogue_layout_issues
        for field in campaign.FIELDS:
            old = parse_dialogue(parse_field(self.retail.read(606 + field * 2)).parts[7].data).blocks
            new = parse_dialogue(self.rooms[field].parts[7].data).blocks
            for block in new[len(old):]:
                self.assertFalse(_campaign_dialogue_layout_issues(block), (field, block.block_id))
        text = " ".join(t for rows in campaign.TEXT.values() for t in rows.values())
        self.assertFalse(any(word in text for word in ("Cain", "Miang", "Contact", "Antitype", "Noah", "Lacan", "Mother")))

    def test_legacy_razael_init_uses_safe_native_arrival_without_seeding_story_or_chapter_flags(self):
        vm = self.vm(655)
        old = AtelScript(parse_field(self.retail.read(1916)).parts[5].data)
        vm.word(2, 2)
        vm.word(0x54, 2)
        vm.word(campaign.FREE, 0)
        before = bytes(vm.state)
        vm.execute(vm.script.get_script_pointer(0, 0), stop=(old.get_script_pointer(0, 0) + 1,))
        self.assertEqual(vm.word(2), 0)
        self.assertEqual(vm.word(0x54), 0)
        self.assertEqual(vm.word(campaign.FREE), 1)
        self.assertEqual(vm.word(campaign.REQUEST), 0)
        self.assertEqual(vm.word(campaign.STATE), 0)
        self.assertEqual(vm.word(0), 0x122)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.state[0x1930 + 0x3D6:], before[0x1930 + 0x3D6:])

    def test_committed_continue_restores_native_capture_without_replaying_records_or_healing(self):
        vm = self.vm(655, state=(1 << campaign.ARRIVED) | (1 << campaign.CAPTURE))
        vm.execute(self.reports[655]["presentation_pc"], stop=(campaign.RZ_RESUME,))
        self.assertEqual(vm.dialogue, [])
        self.assertEqual(vm.heals, [])
        self.assertEqual(vm.entity_calls, [(2, 4), (0, 5)])

    def test_arrival_releases_exploration_before_the_player_earned_computer_identification(self):
        vm = self.vm(655, state=1 << campaign.ARRIVED)
        vm.execute(self.reports[655]["presentation_pc"])
        self.assertEqual(vm.dialogue, [self.reports[655]["blocks"]["retrieve"]])
        self.assertNotIn(self.reports[655]["blocks"]["computer"], vm.dialogue)
        self.assertFalse(set(range(11, 17)) & set(vm.dialogue))


@unittest.skipUnless(RETAIL.is_file() and (ROOT / "Xenogears (Disc 1).bin").is_file()
    and (ROOT / "work/noah-decomp/NoahLib/field/fieldDebugger/atelOpcodes.cpp").is_file(),
    "Both checked retail discs and local primary metadata required")
class MahanonStateAuditTests(unittest.TestCase):
    def test_both_discs_ordinary_and_native_packed_alias_audit_for_the_new_word(self):
        from shared.tools.xgatel import AtelScript as AuditScript, load_noah_metadata, reachable_instructions, decode_instruction
        basic, extended = load_noah_metadata(ROOT / "work/noah-decomp/NoahLib/field/fieldDebugger/atelOpcodes.cpp")
        for disc in (1, 2):
            reader = RetailDisc(ROOT / f"Xenogears (Disc {disc}).bin", disc)
            self.assertEqual(reader.read(2595)[0x1930 + 0x3D6:0x1932 + 0x3D6], bytes(2))
            count = 0
            for field in range(730):
                try:
                    a = AuditScript(parse_field(reader.read(606 + 2 * field)).parts[5].data)
                except Exception:
                    continue
                count += 1
                decoded, _ = reachable_instructions(a, basic, extended)
                for ins in decoded.values():
                    if not ins.info:
                        continue
                    prefix = 2 if ins.extended_opcode is not None else 1
                    flags = next((ins.raw[prefix + arg.offset - 1] for arg in ins.info.arguments if arg.method == "addSignControlByte"), None)
                    for arg in ins.info.arguments:
                        if arg.size != 2 or arg.method not in ("addArgumentVarIndex", "addArgumentU16OrVar", "addArgumentS16OrVar"):
                            continue
                        offset = prefix + arg.offset - 1
                        value = int.from_bytes(ins.raw[offset:offset + 2], "little")
                        if value in (0x3D6, 0x3D7):
                            self.assertTrue(arg.method == "addArgumentS16OrVar" and flags is not None and flags & (0x80 >> ((arg.offset - 1) // 2)), (disc, field, ins))
                for match in re.finditer(rb"\xFE[\x0A\x0B]|\xFB", a.bytecode):
                    pc, width = match.start(), len(match[0])
                    if pc + width + 2 <= len(a.bytecode):
                        encoded = int.from_bytes(a.bytecode[pc + width:pc + width + 2], "little")
                        self.assertNotEqual((encoded >> 4) & ~1, 0x3D6, (disc, field, pc, encoded))
                # Every raw ordinary-word/odd-alias occurrence has an actual
                # enclosing instruction; remaining unreachable cases are only
                # explicit JUMP/JUMP_IF destinations, not hidden variable ops.
                for match in re.finditer(rb"[\xD6\xD7]\x03", a.bytecode):
                    pos = match.start()
                    owner = next((ins for ins in decoded.values() if ins.pc <= pos and pos + 2 <= ins.pc + ins.size), None)
                    if owner is None and pos and a.bytecode[pos - 1] == 1:
                        owner = decode_instruction(a, pos - 1, basic, extended)
                    if owner is None and pos >= 6 and a.bytecode[pos - 6] == 2:
                        owner = decode_instruction(a, pos - 6, basic, extended)
                        self.assertEqual(owner.size, 8)
                    self.assertIsNotNone(owner, (disc, field, pos))
            self.assertEqual(count, 730 if disc == 1 else 205)


if __name__ == "__main__":
    unittest.main()
