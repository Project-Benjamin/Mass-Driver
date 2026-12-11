"""Story-boundary and live-state regressions; these do not emulate the GPU."""
from pathlib import Path
import struct
import unittest

from modules.definitive import mass_driver_campaign as campaign
from modules.definitive.build import RetailDisc
from modules.definitive.item_spell_audit import archive_members, decode_member, indexed_strings
from modules.definitive.restoration import build_restoration_replacements
from modules.mass_driver import build as md
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgfield import parse_field, decompress_lzss
from shared.tools.xgscript import AtelScript

ROOT = Path(__file__).resolve().parents[3]
RETAIL = ROOT / "Xenogears (Disc 2).bin"


class BoundaryVM:
    """Execute the emitted boundary's native variable/roster instructions.

    Character and Gear record buffers are real sentinel bytes. Only the ATEL
    words, current party/frame and gear-presence bytes can be written here.
    CD character loading is acknowledged, without simulating rendering/timing.
    """
    def __init__(self, script, state=None):
        self.script = AtelScript(script)
        self.code = self.script.bytecode
        self.state = bytearray(state if state is not None else bytes((i * 37 + 11) & 255 for i in range(0x2358)))
        self.locals = {}
        self.writes = []
        self.field = None

    def word(self, operand, value=None):
        if operand >= 0x0400:
            if value is not None:
                self.locals[operand] = value & 0xFFFF
            return self.locals.get(operand, 0)
        if value is not None:
            struct.pack_into("<H", self.state, 0x1930 + operand, value & 0xFFFF)
            self.writes.append(operand)
        return struct.unpack_from("<H", self.state, 0x1930 + operand)[0]

    def run(self, pc, *, stop=(), limit=1000):
        code = self.code
        for _ in range(limit):
            if pc in stop:
                return pc
            op = code[pc]
            if op in (0, 0x5B):
                return pc
            if op == 1:
                pc = int.from_bytes(code[pc + 1:pc + 3], "little")
                continue
            if op == 2:
                left, right, target = (int.from_bytes(code[pc + a:pc + a + 2], "little") for a in (1, 3, 6))
                mode = code[pc + 5]
                self.assert_mode(mode)
                value = self.word(left)
                succeeds = value == right if mode == 0x40 else bool(value & right)
                pc = pc + 8 if succeeds else target
                continue
            if op == 0x35:
                operand, value = struct.unpack_from("<HH", code, pc + 1)
                if code[pc + 5] != 0x40:
                    raise AssertionError("Unexpected nonliteral boundary assignment")
                self.word(operand, value)
                pc += 6
                continue
            if op == 0x36:
                self.word(int.from_bytes(code[pc + 1:pc + 3], "little"), 1)
                pc += 3
                continue
            if op == 0x98:
                self.field = tuple(value & 0x7FFF for value in struct.unpack_from("<HH", code, pc + 1))
                return pc
            if op == 9:
                entity, slot = code[pc + 1], code[pc + 2] & 0x1F
                if (entity, slot) != (32, 4):
                    raise AssertionError("Only the native roster-cleanup call is modeled")
                self.run(self.script.get_script_pointer(entity, slot))
                pc += 3
                continue
            if op == 0xFE:
                ext = code[pc + 1]
                if ext in (0x18, 0x19):
                    character = code[pc + 2]
                    party = [x for x in self.state[0x1D34:0x1D37] if x != 0xFF]
                    if ext == 0x18 and character not in party and len(party) < 3:
                        party.append(character)
                    elif ext == 0x19 and character in party:
                        party.remove(character)
                    self.state[0x1D34:0x1D37] = bytes(party + [0xFF] * (3 - len(party)))
                    pc += 3
                elif ext in (0x3A, 0x3B):
                    character = int.from_bytes(code[pc + 2:pc + 4], "little") & 0x7FFF
                    mask = int.from_bytes(self.state[0x1D32:0x1D34], "little")
                    mask = mask | 1 << character if ext == 0x3A else mask & ~(1 << character)
                    self.state[0x1D32:0x1D34] = mask.to_bytes(2, "little")
                    pc += 4
                elif ext == 0x9F:
                    character = int.from_bytes(code[pc + 3:pc + 5], "little") & 0x7FFF
                    locks = int.from_bytes(self.state[0x2318:0x231A], "little")
                    locks = locks | 1 << character if code[pc + 2] == 0 else locks & ~(1 << character)
                    self.state[0x2318:0x231A] = locks.to_bytes(2, "little")
                    pc += 5
                elif ext in (0x1A, 0x53, 0x54):
                    pc += 2
                else:
                    raise AssertionError(f"Unexpected boundary extended opcode {ext:02X}")
                continue
            if op == 0xA0:
                pc += 7
                continue
            if op in (0xBC, 0x2A, 0x14, 0x33, 0xC6):
                pc += 1
                continue
            raise AssertionError(f"Unexpected boundary instruction {op:02X} at {pc:04X}")
        raise AssertionError("Boundary did not reach a finite exit")

    @staticmethod
    def assert_mode(mode):
        if mode not in (0x40, 0x46):
            raise AssertionError(f"Unsupported boundary condition {mode:02X}")


@unittest.skipUnless(RETAIL.is_file() and (ROOT / "work/audit_zeboim_cd1").is_dir(), "Local audited discs and chapter donors are required")
class CampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = RetailDisc(RETAIL, 2)
        cls.repairs, _ = build_restoration_replacements(cls.source.read)
        cls.output, cls.report = campaign.prepare_mass_driver_campaign(
            cls.source.read, input_root=ROOT / "work", dialogue_root=ROOT / "modules/mass_driver/content",
            replacements=cls.repairs)
        cls.story = parse_field(cls.output[1840]).parts[5].data
        cls.story_editor = AtelScript(cls.story)

    def vm(self, phase=0, parameter=2, return_bit=False, launched=False):
        vm = BoundaryVM(self.story)
        vm.word(campaign.PHASE, phase)
        vm.word(2, parameter)
        vm.word(0x0248, 4 if return_bit else 0)
        vm.word(0x03FE, 64 if launched else 0)
        vm.state[0x1D34:0x1D37] = b"\x01\xFF\xFF"
        vm.state[0x2318:0x231A] = b"\x00\x00"
        vm.writes.clear()
        return vm

    def test_entry_uses_live_stats_inventory_and_original_progress(self):
        vm = self.vm()
        vm.word(0, 0xFC)
        originals = {operand: vm.word(operand) for operand in (0, 0x014C, 0x0162, 0x0164, 0x0248)}
        live_records = bytes(vm.state[:0x1930])
        vm.run(self.report["story"]["entry_routine_pc"])
        self.assertEqual(vm.field, (729, 0))
        self.assertEqual(vm.state[0x1D34:0x1D37], b"\x01\x06\xFF")
        self.assertEqual(bytes(vm.state[:0x1930]), live_records)
        self.assertEqual({operand: vm.word(operand) for operand in originals}, originals)
        self.assertEqual(vm.word(campaign.PHASE), 1)
        self.assertEqual(int.from_bytes(vm.state[0x1D32:0x1D34], "little") & 0x07FF, 0x42)
        self.assertEqual(int.from_bytes(vm.state[0x2318:0x231A], "little"), 0x42)
        self.assertEqual(set(vm.writes) - set(originals), set(range(0x03E8, 0x0400, 2)))

    def test_resuming_mission_does_not_reset_treasures_scores_or_interlocks(self):
        vm = self.vm(phase=1)
        saved = {operand: vm.word(operand) for operand in range(0x03EA, 0x0400, 2)}
        vm.run(self.report["story"]["entry_routine_pc"])
        self.assertEqual(vm.field, (729, 0))
        self.assertEqual({operand: vm.word(operand) for operand in saved}, saved)

    def test_launch_return_recovers_gears_once_then_rejoins_native_story(self):
        vm = self.vm(phase=1, return_bit=True, launched=True)
        vm.state[0x1D34:0x1D37] = b"\x01\x06\x02"
        records = bytes(vm.state[:0x1930])
        vm.run(self.story_editor.get_script_pointer(9, 1), stop=(campaign.STORY_DIRECTOR,))
        self.assertEqual(vm.field, (384, 1))
        self.assertEqual(vm.word(campaign.PHASE), 2)
        self.assertEqual(vm.word(0x0248), 4)
        self.assertEqual(vm.state[0x1D34:0x1D37], b"\x01\x06\xFF")
        self.assertEqual(bytes(vm.state[:0x1930]), records)
        vm.field = None
        end = vm.run(self.story_editor.get_script_pointer(9, 1), stop=(campaign.STORY_DIRECTOR,))
        self.assertEqual(end, campaign.STORY_DIRECTOR)
        self.assertIsNone(vm.field)
        self.assertEqual(vm.word(campaign.PHASE), 3)

    def test_unrelated_retail_arrivals_do_not_take_the_dungeon_return(self):
        for parameter, bit, launch, phase in ((0, True, True, 1), (1, True, True, 1),
                                             (2, False, True, 1), (2, True, False, 1),
                                             (2, True, True, 0), (2, True, True, 3)):
            with self.subTest(parameter=parameter, bit=bit, launch=launch, phase=phase):
                vm = self.vm(phase, parameter, bit, launch)
                before = bytes(vm.state)
                self.assertEqual(vm.run(self.story_editor.get_script_pointer(9, 1), stop=(campaign.STORY_DIRECTOR,)), campaign.STORY_DIRECTOR)
                self.assertIsNone(vm.field)
                self.assertEqual(bytes(vm.state), before)

    def test_completed_entry_cannot_reset_or_replay_the_dungeon(self):
        vm = self.vm(phase=3)
        before = bytes(vm.state)
        self.assertEqual(vm.run(self.report["story"]["entry_routine_pc"], stop=(campaign.STORY_POSTLAUNCH,)), campaign.STORY_POSTLAUNCH)
        self.assertEqual(bytes(vm.state), before)

    def test_native_postlaunch_clears_mission_locks_and_restores_original_roster(self):
        vm = self.vm(phase=3, return_bit=True, launched=True)
        vm.state[0x1D34:0x1D37] = b"\x01\x06\x02"
        vm.state[0x1D32:0x1D34] = b"\x42\x00"
        vm.state[0x2318:0x231A] = b"\x42\x00"
        records = bytes(vm.state[:0x1930])
        self.assertEqual(vm.run(campaign.STORY_POSTLAUNCH, stop=(0x07B5,)), 0x07B5)
        self.assertEqual(vm.state[0x1D34:0x1D37], b"\x01\xFF\xFF")
        self.assertEqual(int.from_bytes(vm.state[0x1D32:0x1D34], "little") & 0x07FF, 0x07FF)
        self.assertEqual(vm.state[0x2318:0x231A], b"\x00\x00")
        self.assertEqual(bytes(vm.state[:0x1930]), records)

    def test_retail_story_payloads_and_postlaunch_outcome_are_preserved(self):
        before = parse_field(self.source.read(1840))
        after = parse_field(self.output[1840])
        for index in range(9):
            if index != 5:
                self.assertEqual(before.parts[index].data, after.parts[index].data)
        old, new = AtelScript(before.parts[5].data).bytecode, self.story_editor.bytecode
        self.assertEqual(old[:campaign.STORY_ENTRY_HOOK], new[:campaign.STORY_ENTRY_HOOK])
        self.assertEqual(old[campaign.STORY_ENTRY_HOOK + 3:], new[campaign.STORY_ENTRY_HOOK + 3:len(old)])
        self.assertEqual(new[0x07EA:0x07F7], bytes.fromhex("3B48020200405A986A8200805B"))

    def test_central_control_normal_arrival_does_not_run_bootstrap_or_reset_state(self):
        spec = next(spec for spec in md.CLONES if spec.target_field == 728)
        standalone = md._prepare_clone(spec, ROOT / "work", ROOT / "modules/mass_driver/content")
        self.assertEqual(self.output[standalone.bundle_id], standalone.bundle)
        script = parse_field(self.output[standalone.bundle_id]).parts[5].data
        vm = BoundaryVM(script)
        vm.word(4, 383)
        before = bytes(vm.state)
        vm.run(AtelScript(script).get_script_pointer(0, 0))
        self.assertIsNone(vm.field)
        self.assertEqual(bytes(vm.state), before)
        self.assertTrue(vm.locals)

    def test_optional_media_relocation_preserves_retail_story_images(self):
        owned = set(self.report["campaign_resources"])
        self.assertFalse(owned & campaign.FORBIDDEN_RESOURCES)
        self.assertFalse(owned & set(range(2468, 2477)))
        self.assertEqual(owned & set(range(2553, 2593)), campaign.ALLOCATED_RESOURCES)
        for canonical in campaign.ALLOCATED_RESOURCES:
            self.assertEqual(self.source.read(canonical), b"")
            self.assertEqual(self.output[canonical][:4], b"\x10\x00\x00\x00")
        archive = next(row for row in self.report["rooms"] if row["field"] == 376)
        self.assertEqual(archive["tim_selectors_relocated"], 9)

    def test_video_disk_composes_with_food_descriptions(self):
        before = archive_members(self.repairs[2594], 56)
        after = archive_members(self.output[2594], 56)
        for index in range(56):
            if index != 14:
                self.assertEqual(before[index], after[index])
        strings = indexed_strings(decode_member(after[14]))
        self.assertEqual(strings[58]["text"], "Restores HP (100) Non-battle")
        self.assertEqual(strings[59]["text"], "Restores HP (150) Non-battle")
        self.assertEqual(strings[109]["text"], md.FACILITY_VIDEO_ITEM_DESCRIPTION)
        accessories = indexed_strings(decode_member(after[40]))
        self.assertEqual(accessories[32]["text"], "Ether / Eth Def values + 10")
        self.assertEqual(accessories[112]["text"], "Doubles battle HP recovery")
        self.assertEqual(accessories[140]["text"], "Ether and Eth Def values +10")
        self.assertEqual(int.from_bytes(decode_member(after[0])[0xEA:0xEC], "little"), 0x3000)
        battle_items = decode_member(archive_members(self.output[2614], 38)[2])
        self.assertEqual(int.from_bytes(battle_items[0xEA:0xEC], "little"), 0x3000)
        for item, mask in ((23, 0x20), (24, 0x10)):
            self.assertEqual(int.from_bytes(decode_member(after[0])[item*16+10:item*16+12], "little"), mask)
            self.assertEqual(int.from_bytes(battle_items[item*16+10:item*16+12], "little"), mask)

    def test_all_prior_item_description_repairs_survive_composition(self):
        before = indexed_strings(decode_member(archive_members(self.repairs[2594], 56)[14]))
        after = indexed_strings(decode_member(archive_members(self.output[2594], 56)[14]))
        self.assertEqual(len(before), len(after))
        for item, (old, new) in enumerate(zip(before, after, strict=True)):
            if item != 109:
                with self.subTest(item=item):
                    self.assertEqual((old["raw_hex"], old["width"], old["height"]),
                                     (new["raw_hex"], new["width"], new["height"]))

    def test_legacy_story_flag_operands_are_isolated_at_every_audited_site(self):
        contract = campaign._load_contract()
        total = 0
        for room in contract["fields"]:
            script = AtelScript(parse_field(self.output[room["bundle_id"]]).parts[5].data).bytecode
            for edit in room["legacy_variable_edits"]:
                with self.subTest(field=room["field"], pc=edit["pc"]):
                    old = bytes.fromhex(edit["before"])
                    expected = old[:1] + edit["new_variable"].to_bytes(2, "little") + old[3:]
                    self.assertEqual(script[edit["pc"]:edit["pc"] + len(expected)], expected)
                    total += 1
        self.assertEqual(total, 98)

    def test_surface_response_is_appended_without_rewriting_existing_dialogue(self):
        spec = next(spec for spec in md.CLONES if spec.target_field == 729)
        before = md._prepare_clone(spec, ROOT / "work", ROOT / "modules/mass_driver/content")
        old = parse_dialogue(before.components[7]).blocks
        new = parse_dialogue(parse_field(self.output[before.bundle_id]).parts[7].data).blocks
        self.assertEqual(len(new), len(old) + 1)
        for a, b in zip(old, new):
            self.assertEqual((a.width, a.height, a.payload), (b.width, b.height, b.payload))
        self.assertEqual(new[-1].text, campaign.SURFACE_RETURN_TEXT)

    def test_native_tim_loader_accepts_old_and_relocated_selectors(self):
        try:
            from modules.definitive.cpu_audit import Machine
            import unicorn  # noqa: F401
        except ImportError:
            self.skipTest("Optional native CPU audit requires Unicorn")
        packed = self.source.read(36)
        decoded = decompress_lzss(packed + bytes(64), int.from_bytes(packed[:4], "little")).data
        self.assertEqual(campaign._sha(decoded), md.FIELD_OVERLAY_RETAIL_SHA256)
        machine = Machine(decoded, 0x8006FAF0)
        for function in (0x800286CC, 0x80028A60, 0x80028470):
            machine.write(function, struct.pack("<2I", 0x03E00008, 0x00001021))
        machine.reg("sp", 0x801FF000)
        machine.write(0x800B0078, struct.pack("<I", 0x801A0000))
        machine.write(0x800ADC00, struct.pack("<I", 0x801A1000))
        machine.write(0x800ADB2C, struct.pack("<I", 0))
        for selector in (*range(3, 12), *range(88, 97)):
            with self.subTest(selector=selector):
                machine.write(0x801A00CC, struct.pack("<H", 1))
                machine.write(0x801A1000, md._facility_video_image_transaction(selector, sound_id=249))
                machine.run(0x8008A2E8, 0x800288EC, max_instructions=1000)
                self.assertEqual(machine.reg("a0"), selector + 0x07FB)


if __name__ == "__main__":
    unittest.main()
