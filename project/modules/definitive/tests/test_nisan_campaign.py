"""Checked map/door/story composition and live state, without GPU claims."""
from pathlib import Path
import json
import struct
import unittest

from modules.definitive import nisan_campaign as campaign
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_soylent_campaign import CampaignVM
from modules.mass_driver import build as md
from modules.soylent_system import base
from modules.soylent_system import build as soylent
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


ROOT = Path(__file__).resolve().parents[3]
DISC1, DISC2 = (ROOT / f"Xenogears (Disc {disc}).bin" for disc in (1, 2))


class NisanVM(CampaignVM):
    """Emitted scene/control model; native presentation and I/O are not simulated."""
    def __init__(self, script):
        super().__init__(script)
        self.dialogue = []
        self.choice = 1
        self.trigger = None

    def execute(self, pc, *, stop=(), limit=2500):
        for _ in range(limit):
            if pc in stop:
                return pc
            c, opcode = self.code, self.code[pc]
            if opcode in (0, 0x5B):
                return pc
            if opcode == 1:
                pc = int.from_bytes(c[pc + 1:pc + 3], "little")
            elif opcode == 2:
                left, right, target = (int.from_bytes(c[pc + a:pc + a + 2], "little") for a in (1, 3, 6))
                mode = c[pc + 5]
                self.assert_mode(mode)
                yes = self.word(left) == right if mode == 0x40 else bool(self.word(left) & right)
                pc = pc + 8 if yes else target
            elif opcode in (0x3A, 0x3B):
                operand, bit = struct.unpack_from("<HH", c, pc + 1)
                self.word(operand, self.word(operand) | (1 << bit) if opcode == 0x3A else self.word(operand) & ~(1 << bit))
                pc += 6
            elif opcode == 0x35:
                operand, value = struct.unpack_from("<HH", c, pc + 1)
                self.word(operand, value)
                pc += 6
            elif opcode == 0x98:
                self.field = tuple(value & 0x7FFF for value in struct.unpack_from("<HH", c, pc + 1))
                return pc
            elif opcode == 0x31:
                # All modeled text interactions release Cross deliberately.
                pc = int.from_bytes(c[pc + 3:pc + 5], "little")
            elif opcode in (0x26, 0x75, 0xB4):
                pc += 3
            elif opcode in (0xF5, 0xD2):
                self.dialogue.append(int.from_bytes(c[pc + 1:pc + 3], "little"))
                pc += 4
            elif opcode == 0xFC:
                self.dialogue.append(int.from_bytes(c[pc + 2:pc + 4], "little"))
                pc += 5
            elif opcode == 0xA9:
                struct.pack_into("<H", self.state, 0x1930 + 0x14, self.choice)
                pc += 2
            elif opcode == 0xF1:
                pc += 11
            elif opcode == 0x6F:
                pc += 2
            elif opcode == 0xC9:
                pc = pc + 4 if self.trigger == c[pc + 1] else int.from_bytes(c[pc + 2:pc + 4], "little")
            elif opcode == 0xFE and c[pc + 1] in (0x53, 0x54, 0x24, 0x55, 0x87):
                pc += 2
            elif opcode == 0xFE and c[pc + 1] == 0x0D:
                pc += 4
            elif opcode == 0xFE and c[pc + 1] == 0x99:
                pc += 3
            elif opcode == 0xFE and c[pc + 1] in (0x3A, 0x3B, 0x9F):
                extension = c[pc + 1]
                slot = 2 if extension in (0x3A, 0x3B) else 3
                character = int.from_bytes(c[pc + slot:pc + slot + 2], "little") & 0x7FFF
                offset = 0x1D32 if extension in (0x3A, 0x3B) else 0x2318
                value = int.from_bytes(self.state[offset:offset + 2], "little")
                enable = extension == 0x3A or extension == 0x9F and c[pc + 2] == 0
                value = value | 1 << character if enable else value & ~(1 << character)
                struct.pack_into("<H", self.state, offset, value)
                pc += 4 if slot == 2 else 5
            elif opcode in (0xBC, 0x2A, 0x14, 0x33, 0x9C, 0x5A):
                pc += 1
            else:
                raise AssertionError(f"Unexpected Nisan scene opcode{opcode:02X} at{pc:04X}")
        raise AssertionError("Nisan routine did not finish")


@unittest.skipUnless(DISC1.is_file() and DISC2.is_file(), "Checked retail discs required")
class NisanCampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.donor, cls.retail = RetailDisc(DISC1, 1), RetailDisc(DISC2, 2)
        cls.output, cls.audit = campaign.prepare_nisan_campaign(cls.retail.read, donor_disc=DISC1)
        cls.contract = json.loads(campaign.CONTRACT.read_text())
        cls.story = parse_field(cls.output[1842]).parts[5].data
        cls.entry = cls.audit["story"]["entry_pc"]
        cls.rooms = {field: parse_field(cls.output[606 + 2 * field]) for field in campaign.FIELDS}

    def vm(self, field=95):
        vm = NisanVM(self.story if field == 618 else self.rooms[field].parts[5].data)
        vm.word(campaign.STATE, 0)
        vm.word(0, 0x107)
        vm.state[0x1D34:0x1D37] = bytes((0, 9, 1))
        struct.pack_into("<H", vm.state, 0x1D32, 0x7FF)
        struct.pack_into("<H", vm.state, 0x2318, 0)
        vm.writes.clear()
        return vm

    def test_only_five_map_pairs_and_original_story_are_owned(self):
        self.assertEqual(set(self.output), {796, 797, 800, 801, 802, 803, 804, 805, 806, 807, 1842})
        for field in campaign.FIELDS:
            for resource in (606 + 2 * field, 607 + 2 * field):
                self.assertEqual(len(self.retail.read(resource)), 24)
                self.assertEqual(campaign._sha(self.retail.read(resource)), "aafefb97ceb8e4667c719b99c4250b286e03087315b61848d196300140a95a2c")
        self.assertEqual(self.audit["allocated_resources"], [])
        self.assertEqual(self.audit["runtime_status"], "untested")

    def test_story_retires_only_recap_call_and_preserves_native_party_and_text(self):
        before, after = parse_field(self.retail.read(1842)), parse_field(self.output[1842])
        for i in range(9):
            if i != 5:
                self.assertEqual(before.parts[i].data, after.parts[i].data)
        old, new = AtelScript(before.parts[5].data), AtelScript(after.parts[5].data)
        expected = bytearray(old.bytecode)
        expected[0x77C:0x77F] = md._jump(0x77F)
        expected[0x7AC:0x7B1] = md._jump(self.entry) + b"\x5B\x5B"
        self.assertEqual(new.bytecode[:old.bytecode_size], bytes(expected))
        self.assertEqual(new.to_bytes()[:old.bytecode_offset], old.to_bytes()[:old.bytecode_offset])
        self.assertEqual(new.bytecode[0x64:0x68], bytes.fromhex("797AFEA4"))
        # Original Gazel private scene is not imported or replaced.
        self.assertNotIn(1152, self.output)

    def test_entry_preserves_records_world_flags_chapter_banks_and_gp(self):
        vm = self.vm(618)
        before = bytes(vm.state)
        vm.execute(self.entry)
        self.assertEqual(vm.field, (95, 0))
        self.assertEqual(vm.word(campaign.STATE), 1)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.state[0x1930:0x1930 + campaign.STATE], before[0x1930:0x1930 + campaign.STATE])
        self.assertEqual(vm.state[0x1930 + 0x3DA:0x1930 + 0x400], before[0x1930 + 0x3DA:0x1930 + 0x400])
        self.assertEqual(vm.state[0x1D34:0x1D37], bytes((0, 9, 1)))
        self.assertEqual(int.from_bytes(vm.state[0x1D32:0x1D34], "little"), 0x203)
        self.assertEqual(int.from_bytes(vm.state[0x2318:0x231A], "little"), 0x203)
        self.assertEqual(set(vm.writes), {campaign.STATE})

    def test_completed_entry_resumes_original_private_handoff(self):
        vm = self.vm(618)
        vm.word(campaign.STATE, 15)
        vm.execute(self.entry)
        self.assertEqual(vm.field, (273, 10))
        self.assertEqual(vm.word(0), 0x107)
        self.assertEqual(int.from_bytes(vm.state[0x1D32:0x1D34], "little"), 0x7FF)

    def test_map_geometry_graphics_and_headers_are_exact_retail(self):
        for field, room in self.rooms.items():
            before = parse_field(self.donor.read(606 + 2 * field))
            # Only stream lengths/compressed offsets100..153 are rebuilt.
            self.assertEqual(before.header[:0x100], room.header[:0x100])
            self.assertEqual(before.header[0x154:], room.header[0x154:])
            self.assertEqual(self.output[607 + 2 * field], self.donor.read(607 + 2 * field))
            for i in range(9):
                if i != 5 and not (field == 95 and i in (3, 4, 7)):
                    self.assertEqual(before.parts[i].data, room.parts[i].data)

    def test_real_cube_reuses_same_vram_slot_palette_sheet_and_native_menu(self):
        before = parse_field(self.donor.read(796))
        cube = parse_field(self.donor.read(1376))
        room = self.rooms[95]
        self.assertEqual(struct.unpack_from("<4H", room.header, 8), (896, 0, 0, 0))
        self.assertEqual(room.header[8:16], cube.header[8:16])
        for component in (3, 4):
            original = md._indexed_bundle_entries(before.parts[component].data)
            adapted = md._indexed_bundle_entries(room.parts[component].data)
            self.assertEqual(len(original), len(adapted))
            self.assertEqual(adapted[1], md._indexed_bundle_entry(cube.parts[component].data, 1))
            self.assertEqual(original[:1] + original[2:], adapted[:1] + adapted[2:])
        a = AtelScript(room.parts[5].data)
        p = a.get_script_pointer(campaign.CUBE_ACTOR, 2)
        self.assertEqual(a.bytecode[p:p + 8], bytes.fromhex("FE9900FE55FE8700"))
        # Retained nun0 uses only sheet0: all300 native frame-piece references
        # select its own page and stay inside256x207 pixels. The replaced sheet1
        # therefore does not supply any visible care-worker/patient pixels.
        frames = md._indexed_bundle_entry(md._indexed_bundle_entry(room.parts[3].data, 0), 1)
        count = struct.unpack_from("<H", frames)[0] & 0x1FF
        references = [struct.unpack_from("<H", frames, pc + 4 + piece * 2)[0]
                      for frame in range(1, count + 1)
                      for pc in (struct.unpack_from("<H", frames, frame * 2)[0],)
                      for piece in range(frames[pc] & 0x3F)]
        self.assertEqual(len(references), 300)
        for p in references:
            self.assertEqual(frames[p], 0)
            self.assertLessEqual(frames[p + 1] + frames[p + 3], 256)
            self.assertLessEqual(frames[p + 2] + frames[p + 4], 207)

    def test_care_cube_and_library_actions_have_connected_native_floor_approaches(self):
        campaign._ordinary_routes(self.rooms[95].parts[1].data, (0, -1335),
            [*campaign.NAVE_POSITIONS.values(), *campaign.NAVE_APPROACHES.values()])
        campaign._ordinary_routes(self.rooms[97].parts[1].data, (180, 140),
            [(-98, 469), (82, 237), (-139, -141)])
        with self.assertRaises(campaign.NisanCampaignError):
            campaign._ordinary_routes(self.rooms[95].parts[1].data, (0, -1335), [(30000, 30000)])

    @unittest.skipUnless((ROOT / "work/noah-decomp/NoahLib/field/fieldDebugger/atelOpcodes.cpp").is_file(), "Local primary opcode metadata required")
    def test_all_active_scripts_retire_disc1_plot_flags_and_other_chapter_words(self):
        from shared.tools.xgatel import (AtelScript as AuditScript, OpcodeInfo, OpcodeArgument,
                                         load_noah_metadata, reachable_instructions)
        basic, extended = load_noah_metadata(ROOT / "work/noah-decomp/NoahLib/field/fieldDebugger/atelOpcodes.cpp")
        basic[0xC9] = OpcodeInfo(0xC9, "NATIVE_TRIGGER_BRANCH", 4, (
            OpcodeArgument("addArgumentTriggerIndex", 1, 1, None),
            OpcodeArgument("addArgumentJumpLocation", 2, 2, None)), False)
        for field, room in self.rooms.items():
            active, warnings = reachable_instructions(AuditScript(room.parts[5].data), basic, extended)
            self.assertFalse(warnings)
            writes = {struct.unpack_from("<H", ins.raw, 1)[0] for ins in active.values()
                      if ins.opcode in (0x35, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E)}
            self.assertEqual(writes, {0x54, campaign.STATE, 0x408, 0x416, 0x418} if field == 95 else set())
            self.assertFalse(any(ins.opcode in (0x87, 0xFB) or ins.extended_opcode in (0x0A, 0x0B)
                                 for ins in active.values()))
            npc_banks = {struct.unpack_from("<H", ins.raw, 1)[0] for ins in active.values() if ins.opcode == 0x0B}
            self.assertEqual(npc_banks, {0x8000, 0x8001} if field == 95 else {0x8000} if field == 97 else set())

    def test_live_cast_has_no_duplicate_elly_and_no_captured_records(self):
        for field, room in self.rooms.items():
            a = AtelScript(room.parts[5].data)
            for entity, character in campaign.CAST[field].items():
                pc = a.get_script_pointer(entity, 0)
                self.assertEqual(a.bytecode[pc:pc + 3], b"\x16" + md._immediate(character))
                self.assertEqual(a.bytecode[a.get_script_pointer(entity, 1):][:2], b"\xA7\x00")
        self.assertEqual(list(campaign.CAST[95].values()).count(1), 1)

    def test_care_and_patient_are_short_once_actions_without_cure_or_stat_write(self):
        vm = self.vm()
        a = AtelScript(self.rooms[95].parts[5].data)
        blocks = next(row["blocks"] for row in self.audit["rooms"] if row["field"] == 95)
        before = bytes(vm.state)
        vm.execute(a.get_script_pointer(campaign.CARE_ACTOR, 2))
        vm.execute(a.get_script_pointer(campaign.PATIENT_ACTOR, 2))
        self.assertEqual(vm.word(campaign.STATE), 6)
        self.assertEqual(vm.dialogue, [blocks[key] for key in ("care", "patient", "elly", "stay", "answer")])
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.state[0x1930 + 0x3DA:0x1930 + 0x400], before[0x1930 + 0x3DA:0x1930 + 0x400])
        vm.dialogue.clear()
        vm.execute(a.get_script_pointer(campaign.PATIENT_ACTOR, 2))
        self.assertEqual(vm.dialogue, [blocks["thanks"]])

    def test_departure_waits_for_care_and_aid_and_restores_original_selection(self):
        a = AtelScript(self.rooms[95].parts[5].data)
        leave = a.get_script_pointer(39, 2)
        for flags in (0, 2, 4):
            vm = self.vm()
            vm.word(campaign.STATE, flags)
            vm.execute(leave)
            self.assertIsNone(vm.field)
        vm = self.vm()
        vm.word(campaign.STATE, 7)
        vm.choice = 2
        vm.execute(leave)
        self.assertIsNone(vm.field)
        vm.choice = 1
        before = bytes(vm.state)
        vm.execute(leave)
        self.assertEqual(vm.field, (273, 10))
        self.assertEqual(vm.word(campaign.STATE), 15)
        self.assertEqual(vm.word(0), 0x107)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.state[0x1D34:0x1D37], bytes((0, 9, 1)))
        self.assertEqual(int.from_bytes(vm.state[0x1D32:0x1D34], "little"), 0x7FF)
        self.assertEqual(int.from_bytes(vm.state[0x2318:0x231A], "little"), 0)

    def test_patient_first_still_delivers_unique_treatment_facts_before_departure(self):
        vm = self.vm()
        editor = AtelScript(self.rooms[95].parts[5].data)
        blocks = next(row["blocks"] for row in self.audit["rooms"] if row["field"] == 95)
        before = bytes(vm.state)
        vm.execute(editor.get_script_pointer(campaign.PATIENT_ACTOR, 2))
        self.assertEqual(vm.word(campaign.STATE), 1 << campaign.AIDED)
        vm.dialogue.clear()
        vm.execute(editor.get_script_pointer(campaign.CARE_ACTOR, 2))
        self.assertEqual(vm.dialogue, [blocks["care"], blocks["together"]])
        self.assertEqual(vm.word(campaign.STATE), 6)
        vm.dialogue.clear()
        vm.execute(editor.get_script_pointer(campaign.CARE_ACTOR, 2))
        self.assertEqual(vm.dialogue, [blocks["together"]])
        self.assertEqual(vm.state[:0x1930], before[:0x1930])
        self.assertEqual(vm.state[0x1930 + 0x3DA:0x1930 + 0x400], before[0x1930 + 0x3DA:0x1930 + 0x400])

    def test_native_stairs_keep_both_connections_and_real_entry_layers(self):
        expected = {95: {1: (-500, -800, 1), 2: (480, 66, 0), 3: (500, 500, 1), 4: (-500, 500, 1)}}
        for field, entries in expected.items():
            a = AtelScript(self.rooms[field].parts[5].data)
            for parameter, entry in entries.items():
                self.assertEqual(struct.unpack_from("<hhB", a.bytecode, 1 + parameter * 7), entry)
        for field, entity, trigger, result in ((99, 14, 1, (95, 2)), (99, 15, 0, (95, 3)), (100, 14, 0, (95, 4))):
            a = AtelScript(self.rooms[field].parts[5].data)
            vm = self.vm(field)
            vm.trigger = trigger
            before = bytes(vm.state)
            vm.execute(a.get_script_pointer(entity, 1))
            self.assertEqual(vm.field, result)
            self.assertEqual(bytes(vm.state), before)

    def test_ground_arrival_and_save_resume_change_only_the_inherited_camera_byte(self):
        source = parse_field(self.donor.read(796)).parts[5].data
        old, new = AtelScript(source), AtelScript(self.rooms[95].parts[5].data)
        self.assertEqual(md._read_field_entry(source, 0), campaign.NAVE_NATIVE_ENTRY)
        self.assertEqual(md._read_field_entry(new.to_bytes(), 0), campaign.NAVE_VISIBLE_ENTRY)
        expected = bytearray(old.bytecode)
        expected[6] = 4
        self.assertEqual(new.bytecode[:old.bytecode_size], bytes(expected))
        # Save uses0054=0, so ordinary arrival and native cold Continue resolve
        # to the same ground entry. The camera changes no placement or state.
        self.assertEqual(struct.unpack_from("<hhB", new.bytecode, 1), (0, -1335, 0))
        self.assertEqual(new.bytecode[7], old.bytecode[7])
        self.assertEqual(new.bytecode[8:36], old.bytecode[8:36])
        self.assertEqual(((new.bytecode[6] + 4) & 7) << 9, 0)
        for field in campaign.FIELDS - {95}:
            original = AtelScript(parse_field(self.donor.read(606 + 2 * field)).parts[5].data)
            result = AtelScript(self.rooms[field].parts[5].data)
            self.assertEqual(result.bytecode[:original.bytecode_size], original.bytecode)
        # Even direct room composition rejects a changed native arrival.
        parts = [part.data for part in parse_field(self.donor.read(796)).parts]
        altered = bytearray(parts[5])
        altered[old.bytecode_offset + 6] = 3
        parts[5] = bytes(altered)
        bad = campaign._rebuild(self.donor.read(796), parts, (5,))
        with self.assertRaisesRegex(campaign.NisanCampaignError, "native ground arrival"):
            campaign._room(bad, 95, [], {})

    def test_native_entry_camera_writes_orbit_not_the_measured_view_angle(self):
        # r6's native0 orbit2048/view0 hides the care area; ordinary R1x4
        # reaches orbit0/view-2048 and clears it. Do not confuse those globals
        # again. Exercise the actual entry-handler instructions, not a copy.
        try:
            from modules.definitive.cpu_audit import Machine
        except ImportError:
            self.skipTest("Native CPU audit requires optional Unicorn")
        try:
            import unicorn  # noqa: F401
        except ImportError:
            self.skipTest("Native CPU audit requires optional Unicorn")
        from shared.tools.xgfield import decompress_lzss
        from modules.definitive.tests.test_campaign_state_reservations import BASE, OVERLAY_SHA256
        packed = self.retail.read(36)
        decoded = decompress_lzss(packed + bytes(64), int.from_bytes(packed[:4], "little")).data
        self.assertEqual(campaign._sha(decoded), OVERLAY_SHA256)
        machine = Machine(decoded, BASE)
        entry = 0x801A0000
        machine.write(0x800ADC00, struct.pack("<I", entry))
        for camera in range(8):
            machine.write(entry, bytes(6) + bytes((camera, 0)))
            machine.write(0x800AF98C, bytes.fromhex("5AA5"))
            machine.reg("v0", entry)
            machine.reg("s1", 0)
            machine.reg("s2", 0xFF)
            machine.run(0x8009FAD4, 0x8009FB28)
            self.assertEqual(struct.unpack("<H", machine.read(0x800AF9E6, 2))[0], ((camera + 4) & 7) << 9)
            self.assertEqual(machine.read(0x800AF98C, 2), bytes.fromhex("5AA5"))
        # The separate frame routine calls native atan2, subtracts0x400 and
        # writes the view at AF98C. Entry setup did not write this location.
        self.assertEqual(struct.unpack_from("<I", decoded, 0x80073A64 - BASE)[0], 0x0C012CCB)
        self.assertEqual(struct.unpack_from("<I", decoded, 0x80073A78 - BASE)[0], 0x2442FC00)
        self.assertEqual(struct.unpack_from("<I", decoded, 0x80073A80 - BASE)[0], 0xA422F98C)
        self.assertEqual(campaign.NAVE_VISIBLE_ENTRY.camera_direction, 4)

    def test_native_animated_doors_remain_reciprocal(self):
        routes = ((95, 42, 97, 0), (97, 20, 95, 1), (98, 35, 100, 1), (100, 15, 98, 0))
        for field, entity, target, parameter in routes:
            a = AtelScript(self.rooms[field].parts[5].data)
            p = a.get_script_pointer(entity, 2)
            raw = a.bytecode[p:p + 12]
            self.assertEqual(raw, campaign._door_exit(target, parameter))

    def test_portrait_returns_from_native_fixed_camera_to_party_tracking(self):
        source = AtelScript(parse_field(self.donor.read(802)).parts[5].data)
        result = AtelScript(self.rooms[98].parts[5].data)
        helper = source.bytecode[0x735:0x795]
        self.assertEqual(source.get_script_pointer(36, 4), 0x735)
        self.assertEqual(helper[:6], bytes.fromhex("99 9B 0C 80 0C 80"))
        self.assertEqual(helper[-4:], bytes.fromhex("EF 03 80 00"))
        # All helper instructions are camera constants/interpolation and waits;
        # no9A release or nested call returns tracking to normal by itself.
        from shared.tools.xgatel import AtelScript as AuditScript, load_noah_metadata, reachable_instructions
        basic, extended = load_noah_metadata(ROOT / "work/noah-decomp/NoahLib/field/fieldDebugger/atelOpcodes.cpp")
        active, _ = reachable_instructions(AuditScript(source.to_bytes()), basic, extended)
        self.assertFalse(any(ins.opcode in (5, 7, 8, 9, 0x9A) for pc, ins in active.items() if 0x735 <= pc < 0x795))
        expected = (bytes.fromhex("33 FE 54 09 24 24") + md._wait(90)
                    + md._historical_camera_release_body() + bytes.fromhex("FE 24 FE 53 00"))
        p = result.get_script_pointer(34, 2)
        self.assertEqual(result.bytecode[p:p + len(expected)], expected)
        self.assertEqual(result.bytecode[0x735:0x795], helper)

    def test_save_resume_does_not_repeat_chapter_entry_or_clear_progress(self):
        a = AtelScript(self.rooms[95].parts[5].data)
        native = AtelScript(parse_field(self.donor.read(796)).parts[5].data).get_script_pointer(0, 0)
        vm = self.vm()
        vm.word(campaign.STATE, 7)
        before = bytes(vm.state)
        vm.execute(a.get_script_pointer(0, 0), stop=(native + 1,))
        self.assertEqual(vm.word(0x54), 0)
        self.assertEqual(vm.word(campaign.STATE), 7)
        self.assertEqual(vm.state[:0x1930], before[:0x1930])

    def test_old_text_stays_stored_and_new_windows_fit_original_font_grid(self):
        for field in (95, 97, 98):
            old = parse_dialogue(parse_field(self.donor.read(606 + 2 * field)).parts[7].data).blocks
            new = parse_dialogue(self.rooms[field].parts[7].data).blocks
            self.assertEqual([block.payload for block in new[:len(old)]], [block.payload for block in old])
            for block in new[len(old):]:
                self.assertFalse(soylent._campaign_dialogue_layout_issues(block))
        self.assertFalse(any(word in " ".join(campaign.TEXT.values()) for word in ("Anima", "Deus", "Krelian", "Miang")))

    def test_source_and_destination_drift_and_overlap_fail_closed(self):
        with self.assertRaises(campaign.NisanCampaignError):
            campaign.prepare_nisan_campaign(self.retail.read, donor_disc=DISC1, replacements={1842: b"conflict"})
        def drift(resource):
            return b"changed" if resource == 796 else self.retail.read(resource)
        with self.assertRaises(campaign.NisanCampaignError):
            campaign.prepare_nisan_campaign(drift, donor_disc=DISC1)


if __name__ == "__main__":
    unittest.main()
