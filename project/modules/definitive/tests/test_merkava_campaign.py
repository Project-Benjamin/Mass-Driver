"""Bounded source/state/route checks; native scene/save acceptance is separate."""
from collections import deque
from pathlib import Path
import json
import re
import struct
import unittest

from modules.definitive import merkava_campaign as campaign
from modules.definitive import nisan_campaign
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_nisan_campaign import NisanVM
from modules.mass_driver import build as md
from modules.soylent_system import base
from shared.tools.xgatel import AtelScript as AuditScript, load_native_metadata, reachable_instructions, variable_operands, decode_instruction
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript

ROOT = Path(__file__).resolve().parents[3]
DISCS = [ROOT / f"Xenogears (Disc {disc}).bin" for disc in (1, 2)]


class MerkavaVM(NisanVM):
    def execute(self, pc, *, stop=(), limit=2500):
        # NativeF4 closes a dialogue actor/window; it has no saved-state effect.
        decoded, _ = reachable_instructions(AuditScript(self.script), *load_native_metadata())
        ignored = {where: ins for where, ins in decoded.items()
                   if ins.opcode == 0xF4 or ins.opcode == 2 and ins.raw[5] == 0x41}
        while True:
            result = super().execute(pc, stop=(*stop, *ignored), limit=limit)
            if result in stop or result not in ignored:
                return result
            ins = ignored[result]
            if ins.opcode == 0xF4:
                pc = result + 2
            else:
                left, right, target = (int.from_bytes(ins.raw[p:p+2], "little") for p in (1, 3, 6))
                pc = result + 8 if self.word(left) != right else target


@unittest.skipUnless(all(p.is_file() for p in DISCS), "Both checked USA retail discs required")
class MerkavaCampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.donor, cls.retail = RetailDisc(DISCS[0], 1), RetailDisc(DISCS[1], 2)
        cls.output, cls.audit = campaign.prepare_merkava_campaign(cls.retail.read)
        cls.contract = json.loads(campaign.CONTRACT.read_text())
        cls.rooms = {f: parse_field(cls.output[606 + 2*t]) for f, t in campaign.SOURCE_TO_CLONE.items()}

    def vm(self, field=703):
        script = parse_field(self.output[1842]).parts[5].data if field == 618 else self.rooms[field].parts[5].data
        vm = MerkavaVM(script)
        vm.script = script
        for address in (*campaign.MIRRORS.values(), campaign.STATE):
            vm.word(address, 0)
        vm.word(0, 0x119)
        vm.word(2, 0)
        vm.writes.clear()
        return vm

    def test_only_six_dummy_pairs_and_composable_618_are_owned(self):
        self.assertEqual(set(self.output), {1842, *range(822, 834)})
        self.assertEqual(self.audit["allocated_resources"], [])
        self.assertEqual(self.audit["runtime_status"], "untested")
        for resource in range(822, 834):
            self.assertEqual(campaign._sha(self.retail.read(resource)), "aafefb97ceb8e4667c719b99c4250b286e03087315b61848d196300140a95a2c")
        self.assertTrue(self.audit["normal_combat"])

    def test_all_original_final_maps_bosses_private_scenes_and_player_data_are_excluded(self):
        for row in self.contract["protected_resources"]:
            self.assertNotIn(row["resource"], self.output)
        self.assertFalse({36, 38, 646, 1152, 1952, 2595, 3088, 4052} & self.output.keys())
        for field in range(702, 720):
            self.assertNotIn(606 + field*2, self.output)
            self.assertNotIn(607 + field*2, self.output)

    def test_native_models_walkmeshes_graphics_encounters_and_hazards_are_identical(self):
        for field, room in self.rooms.items():
            old = parse_field(self.retail.read(606 + field*2))
            self.assertEqual(room.header[:0x100], old.header[:0x100])
            self.assertEqual(room.header[0x154:], old.header[0x154:])
            for part in range(9):
                if part not in ({5, 7} if field == 703 else {5}):
                    self.assertEqual(room.parts[part].data, old.parts[part].data)
            target = campaign.SOURCE_TO_CLONE[field]
            self.assertEqual(self.output[607 + target*2], self.retail.read(607 + field*2))
            before, after = campaign._decode(old.parts[5].data)[1], campaign._decode(room.parts[5].data)[1]
            for pc, ins in before.items():
                if ins.extended_opcode == 0xAC or ins.opcode == 0xF7:
                    self.assertEqual(after[pc].raw, ins.raw)
        self.assertEqual(AtelScript(self.rooms[704].parts[5].data).bytecode[0x353:0x358], bytes.fromhex("FE AC 3C 00 81"))

    def test_story_preserves_actual_scenes_and_all_stored_dialogue(self):
        old = parse_field(self.retail.read(1842))
        new = parse_field(self.output[1842])
        a, b = AtelScript(old.parts[5].data), AtelScript(new.parts[5].data)
        expected = bytearray(a.bytecode)
        expected[0xA75:0xA7A] = md._jump(self.audit["story"]["entry_pc"]) + b"\x5B\x5B"
        expected[0x1EDB:0x1EDF] = b"\xF5" + md._u16(self.audit["story"]["hazard_block"]) + b"\x53"
        self.assertEqual(b.bytecode[:a.bytecode_size], bytes(expected))
        for part in range(9):
            if part not in (5, 7): self.assertEqual(new.parts[part].data, old.parts[part].data)
        before, after = parse_dialogue(old.parts[7].data).blocks, parse_dialogue(new.parts[7].data).blocks
        self.assertEqual([x.payload for x in after[:len(before)]], [x.payload for x in before])
        self.assertEqual(after[-1].text, campaign.TEXT["hazard"])
        self.assertNotIn("Ramsus", after[-1].text)
        # Native roster/Gear assignments and GP0119 immediately before entry.
        self.assertEqual(b.bytecode[0xA37:0xA75], a.bytecode[0xA37:0xA75])
        self.assertEqual(b.bytecode[0x1CBB:0x1EDB], a.bytecode[0x1CBB:0x1EDB])

    def test_story_initializes_only_private_mirrors_once_and_keeps_live_campaign(self):
        for started in (False, True):
            vm = self.vm(618)
            vm.word(campaign.STATE, 7 if started else 0)
            for addr in campaign.MIRRORS.values(): vm.word(addr, 0x5A5A)
            before = bytes(vm.state)
            vm.writes.clear()
            vm.execute(self.audit["story"]["entry_pc"])
            self.assertEqual(vm.field, (0x4000 | 108, 0))
            expected = bytearray(before)
            if not started:
                for addr, value in campaign.INITIAL_MIRRORS.items(): struct.pack_into("<H", expected, 0x1930 + addr, value)
                struct.pack_into("<H", expected, 0x1930 + campaign.STATE, 1)
            self.assertEqual(bytes(vm.state), bytes(expected))
            self.assertEqual(vm.word(0), 0x119)

    def test_landing_skips_the_entire_final_reward_and_gp_branch(self):
        room = self.rooms[703]
        old = AtelScript(parse_field(self.retail.read(2012)).parts[5].data)
        new = AtelScript(room.parts[5].data)
        reachable = campaign._decode(new.to_bytes())[1]
        self.assertEqual(old.bytecode[0x4360:0x4370], bytes.fromhex("84 5E 81 70 43 8C 62 80 D2 00 00 01 9C 87 5E 81"))
        self.assertFalse(any(pc in reachable for pc in (0x4365, 0x4368, 0x436D)))
        self.assertFalse(any(i.opcode in (0x87, 0x8C) for i in reachable.values()))
        vm = self.vm()
        before = bytes(vm.state)
        vm.execute(self.audit["rooms"][0]["landing_pc"], stop=(0x4372,))
        expected = bytearray(before)
        struct.pack_into("<H", expected, 0x1930 + campaign.STATE, 2)
        self.assertEqual(bytes(vm.state), bytes(expected))
        self.assertEqual(vm.dialogue, [self.audit["rooms"][0]["blocks"]["urgency"]])

    def test_member_reload0_and_legacy_zero_arrival_do_not_replay_landing_or_reset_state(self):
        report = self.audit["rooms"][0]
        old = AtelScript(parse_field(self.retail.read(2012)).parts[5].data)
        for bank in (0, 3, 7):
            for entity in range(4, 15):
                vm = self.vm()
                vm.word(campaign.STATE, bank)
                before = bytes(vm.state)
                destination = vm.execute(report["landing_wrappers"][entity], stop=(0x4372, old.get_script_pointer(entity, 1)))
                self.assertEqual(destination, 0x4372 if bank & 2 else old.get_script_pointer(entity, 1))
                self.assertEqual(bytes(vm.state), before)
            vm = self.vm()
            vm.word(campaign.STATE, bank)
            before = bytes(vm.state)
            destination = vm.execute(report["resume_camera_pc"], stop=(0x474E, 0x4759))
            self.assertEqual(destination, 0x4759 if bank & 2 else 0x474E)
            self.assertEqual(bytes(vm.state), before)
        a = AtelScript(self.rooms[703].parts[5].data)
        self.assertEqual(a.bytecode[0x58:0x5E], bytes.fromhex("35 54 00 02 00 40"))
        for entry in (0, 1, 2):
            self.assertEqual(md._read_field_entry(old.to_bytes(), entry), md._read_field_entry(a.to_bytes(), entry))
        self.assertEqual(md._read_field_entry(a.to_bytes(), 0).x, 0)
        self.assertEqual(md._read_field_entry(a.to_bytes(), 0).z, 0)

    def test_entrance_menu_and_member_choices_preserve_state_and_use_native_contexts(self):
        report = self.audit["rooms"][0]
        script = AtelScript(self.rooms[703].parts[5].data)
        native = AtelScript(parse_field(self.retail.read(2012)).parts[5].data)
        self.assertEqual(report["preparation_actor"], 20)
        self.assertEqual(native.get_script_pointer(20, 2), 0x4946)
        self.assertEqual(script.get_script_pointer(20, 2), report["preparation_pc"])
        self.assertEqual(script.get_script_pointer(20, 3), native.get_script_pointer(20, 3))
        for slot in (0, 2, 3):
            self.assertEqual(script.get_script_pointer(16, slot), native.get_script_pointer(16, slot))
        self.assertEqual(script.bytecode[0x4719:0x4736], native.bytecode[0x4719:0x4736])
        self.assertEqual(script.bytecode[0x46B9:0x4719], native.bytecode[0x46B9:0x4719])
        active = campaign._decode(script.to_bytes())[1]
        member_pc = next(pc for pc, ins in active.items() if pc >= report["preparation_pc"] and ins.extended_opcode == 0x56)
        self.assertEqual(active[member_pc].raw, bytes.fromhex("FE 56 00 80"))
        prep_code = script.bytecode[report["preparation_pc"]:]
        self.assertIn(bytes.fromhex("FE 99 01 FE 55 FE 87"), prep_code)
        self.assertNotIn(bytes.fromhex("FE 99 00 FE 55 FE 87"), prep_code)
        self.assertNotIn(bytes.fromhex("35 54 00"), prep_code)
        self.assertFalse(report["entrance_save_enabled"])
        native709 = AtelScript(parse_field(self.retail.read(2024)).parts[5].data)
        self.assertIn(bytes.fromhex("FE 99 00 FE 55 FE 87"), native709.bytecode)
        for choice in (0, 1, 2):
            vm = self.vm()
            vm.word(campaign.STATE, 3)
            vm.word(0x54, 2)
            vm.choice = choice
            before = bytes(vm.state)
            end = vm.execute(report["preparation_pc"], stop=(member_pc,) if choice == 1 else ())
            if choice == 1: self.assertEqual(end, member_pc)
            expected = bytearray(before)
            struct.pack_into("<H", expected, 0x1930 + 0x14, choice)
            self.assertEqual(bytes(vm.state), bytes(expected))
            self.assertIsNone(vm.field)
        self.assertFalse(any(i.opcode == 0x98 and (int.from_bytes(i.raw[1:3], "little") & 0x3FFF) == 702 for i in active.values()))

    def test_unique_chests_and_display_scratch_are_unreachable_but_native_repair_remains(self):
        old = AtelScript(parse_field(self.retail.read(2018)).parts[5].data)
        new = AtelScript(self.rooms[706].parts[5].data)
        active = campaign._decode(new.to_bytes())[1]
        self.assertFalse(any(i.opcode == 0x8C for i in active.values()))
        self.assertFalse(any((v & ~1) == 0x1C for i in active.values() for _, v in variable_operands(i)))
        for entity in (95, 96):
            self.assertEqual(new.bytecode[new.get_script_pointer(entity, 0):][:3], bytes.fromhex("BC2A00"))
            for slot in range(1, 32): self.assertEqual(new.bytecode[new.get_script_pointer(entity, slot)], 0)
        pc = old.get_script_pointer(94, 2)
        self.assertEqual(new.get_script_pointer(94, 2), pc)
        self.assertEqual(new.bytecode[pc:pc+25], old.bytecode[pc:pc+25])

    def test_all173_typed_mirror_operands_and_computed_model_arms_are_preserved(self):
        report = next(r for r in self.audit["rooms"] if r["source_field"] == 706)
        self.assertEqual(len(report["mirror_edits"]), 173)
        old = AtelScript(parse_field(self.retail.read(2018)).parts[5].data)
        new = AtelScript(self.rooms[706].parts[5].data)
        expected = bytearray(old.bytecode)
        for edit in report["mirror_edits"]:
            struct.pack_into("<H", expected, edit["pc"] + edit["offset"], edit["new"])
        for pc in campaign.ROUTES[706]: expected[pc:pc+5] = new.bytecode[pc:pc+5]
        self.assertEqual(new.bytecode[:old.bytecode_size], bytes(expected))
        active = campaign._decode(new.to_bytes())[1]
        self.assertEqual(next(i for i in active.values() if i.opcode == 0xA6).pc, 0x291)
        for pc in range(0x294, 0x294 + 52*3, 3): self.assertIn(pc, active)
        self.assertFalse(any((v & ~1) in campaign.MIRRORS for i in active.values() for _, v in variable_operands(i)))
        # Synthetic odd ordinary and packed aliases prove the remapper's format
        # handling even though the six retail source maps have no packed ops.
        header = bytearray(0xC4); struct.pack_into("<I", header, 0x80, 1)
        code = bytes.fromhex("35 E7 00 00 20 40 FE 0A 7F 0E FE 0B 8F 0E FB 8F 0E 14 00 00 00")
        isolated, edits = campaign._isolate(bytes(header) + code)
        self.assertEqual(isolated[0xC4:], bytes.fromhex("35 D1 03 00 20 40 FE 0A 1F 3D FE 0B 2F 3D FB 2F 3D 14 00 00 00"))
        self.assertEqual(len(edits), 4)

    def test_native_directed_drops_and_reciprocal_galleries_only_endpoint_commits_to_original709(self):
        edges = []
        for report in self.audit["rooms"]:
            source = report["source_field"]
            editor = AtelScript(self.rooms[source].parts[5].data)
            for route in report["routes"]:
                pc = route["pc"]
                if source == 705:
                    vm = self.vm(705); before = bytes(vm.state)
                    vm.execute(pc)
                    self.assertEqual(vm.field, (0x4000 | 709, 0))
                    expected = bytearray(before); struct.pack_into("<H", expected, 0x1930 + campaign.STATE, 4)
                    self.assertEqual(bytes(vm.state), bytes(expected))
                else:
                    native = AtelScript(parse_field(self.retail.read(606+2*source)).parts[5].data)
                    self.assertEqual(editor.bytecode[pc], 0x98)
                    self.assertEqual(editor.bytecode[pc+3:pc+5], native.bytecode[pc+3:pc+5])
                    word = struct.unpack_from("<H", editor.bytecode, pc+1)[0]
                    self.assertEqual(word & 0x3FFF, route["target"])
                    self.assertEqual(word & 0xC000, struct.unpack_from("<H", native.bytecode, pc+1)[0] & 0xC000)
                edges.append((source, route["source_target"]))
        for source, target in edges:
            if target in campaign.SOURCE_TO_CLONE and (source, target) not in ((704, 706), (706, 705)):
                self.assertIn((target, source), edges)

    def test_minimum_native_route_uses_real_downward_ramp_two_lifts_and_western_gallery(self):
        def geometry(field, layer, state=0x68):
            mesh = self.rooms[field].parts[1].data
            triangles = base._walkmesh_layer(mesh, layer)
            offset = struct.unpack_from("<I", mesh, 0x18 + layer*8)[0]
            rows = [struct.unpack_from("<7H", mesh, offset + i*14) for i in range(len(triangles))]
            materials = struct.unpack_from("<I", mesh, 0x14)[0]
            flags = [struct.unpack_from("<I", mesh, materials + 4*(row[6] & 255))[0] for row in rows]
            if field == 706:
                # Native update01DF..0243 actively blocks one A/B bridge
                # orientation. Raw material0 adjacency alone was insufficient.
                script = AtelScript(self.rooms[706].parts[5].data).bytecode
                for j, pc in enumerate((0x1DF, 0x1F4, 0x209, 0x21E, 0x233)):
                    self.assertEqual(script[pc:pc+8], b"\x02\xD0\x03" + struct.pack("<H", 1 << (j+3)) + b"\x46" + struct.pack("<H", pc+16))
                    self.assertEqual(script[pc+8:pc+13], bytes((0x80, 0xA0+j, 0, 0xF8, 0x80)))
                    self.assertEqual(script[pc+16:pc+21], bytes((0x80, 0xB0+j, 0, 0xF8, 0x80)))
                for i, row in enumerate(rows):
                    group = row[6] & 255
                    for j in range(5):
                        if group in (0xA0+j, 0xB0+j):
                            blocked = group == (0xA0+j if state & (1 << (3+j)) else 0xB0+j)
                            flags[i] = (flags[i] & ~255) | (0xF8 if blocked else 0)
            return triangles, rows, flags
        def connected(field, layer, start, end, state=0x68):
            triangles, rows, flags = geometry(field, layer, state)
            ordinary = {i for i, value in enumerate(flags) if value == 0}
            queue = deque(i for i in ordinary if base._point_inside_triangle(start, triangles[i]))
            goals = {i for i in ordinary if base._point_inside_triangle(end, triangles[i])}
            seen = set(queue)
            while queue:
                i = queue.popleft()
                if i in goals: return True
                for n in rows[i][3:6]:
                    if n in ordinary and n not in seen: seen.add(n); queue.append(n)
            return False
        # First706 arrival is a real cap and short downward material400022
        # ramp, not ordinary material0 throughout and not a new lift/teleport.
        triangles, rows, flags = geometry(706, 1)
        ramp = (1328, 1327, 1326, 1325, 1305, 1304, 1319, 1320, 1303, 1570)
        self.assertTrue(base._point_inside_triangle((0, 0), triangles[ramp[0]]))
        self.assertTrue(base._point_inside_triangle((0, -230), triangles[ramp[-1]]))
        for before, after in zip(ramp, ramp[1:]):
            self.assertIn(after, rows[before][3:6])
            self.assertIn(flags[after], (0, 0x00400022))
            if not flags[before] & 0x400000 and flags[after] & 0x400000:
                self.assertGreaterEqual(sum(v[1] for v in triangles[after]), sum(v[1] for v in triangles[before]))
        self.assertEqual({v[1] for v in triangles[ramp[0]]}, {-1152})
        self.assertEqual({v[1] for v in triangles[ramp[-1]]}, {-863})
        legs = [(1, (0, -230), (-2766, -264)), (0, (-2766, -264), (-4653, 0)),
                (1, (-3363, 5500), (-716, 1827)), (0, (-716, 1827), (-37, 2076))]
        self.assertEqual(campaign.INITIAL_MIRRORS, {0x3D0: 0x68, 0x3D2: 0})
        self.assertEqual([connected(706, layer, a, b, 0) for layer, a, b in legs], [False, True, False, False])
        self.assertTrue(all(connected(706, layer, a, b) for layer, a, b in legs))
        self.assertTrue(connected(708, 0, (3975, 1043), (4826, 6420)))
        script = AtelScript(self.rooms[706].parts[5].data).bytecode
        for pc, endpoint in ((0x7154, (-2766, -264, 0)), (0x71F7, (-2766, -264, 1)),
                             (0x6A0C, (-716, 1827, 0)), (0x6AB0, (-716, 1827, 1))):
            self.assertEqual(script[pc], 0x1B)
            self.assertEqual(struct.unpack_from("<hhB", script, pc+1), endpoint)
        # Native jump controller19; gate18's party choice invokes its slot4.
        self.assertEqual(script[0x5806:0x580D], bytes.fromhex("1B DB FF 1C 08 00 C0"))

    def test_native_bridge_models_and_lift_controllers_match_first_visit_configuration(self):
        try:
            import unicorn  # noqa: F401
        except ImportError:
            self.skipTest("Native bridge CPU proof requires optional Unicorn")
        from modules.definitive.cpu_audit import Machine
        from shared.tools.xgfield import decompress_lzss
        packed = self.retail.read(36)
        overlay = decompress_lzss(packed + bytes(64), int.from_bytes(packed[:4], "little")).data
        self.assertEqual(campaign._sha(overlay), "38a1ce829a6f094c505f67143d6ace2d328418c65425a7383991179467e1fdfc")
        script = AtelScript(self.rooms[706].parts[5].data)
        decoded = campaign._decode(script.to_bytes())[1]
        for bit, entities, clear_pitch, set_pitch in ((6, range(77, 81), 0, 1024),
                                                     (5, range(85, 88), 512, 0),
                                                     (3, range(88, 90), 1024, 0)):
            for entity in entities:
                for state, expected in ((0, clear_pitch), (0x68, set_pitch)):
                    with self.subTest(entity=entity, state=state):
                        m = Machine(overlay, 0x8006FAF0)
                        m.reg("sp", 0x801FF000)
                        for address, value in ((0x800B0078, 0x801A0000), (0x800ADC00, 0x801A1000),
                                               (0x800AFB10, 0x801B0000), (0x800AFD1C, entity)):
                            m.write(address, struct.pack("<I", value))
                        m.write(0x801A1000, script.bytecode)
                        m.write(0x800C3A68 + 0x3D0, struct.pack("<H", state))
                        m.write(0x801A00CC, struct.pack("<H", script.get_script_pointer(entity, 1)))
                        for _ in range(8):
                            pc = struct.unpack("<H", m.read(0x801A00CC, 2))[0]
                            ins = decoded[pc]
                            if ins.opcode == 0x5B: break
                            self.assertIn(ins.opcode, (1, 2, 0xBF))
                            handler = struct.unpack_from("<I", overlay, 0x3E7B0 + ins.opcode*4)[0]
                            m.reg("ra", 0x801BF000)
                            if ins.opcode == 0xBF:
                                # Real pitch store and PC advance; matrix/GPU
                                # helper80072254 is outside this CPU fixture.
                                m.run(handler, 0x80072254, max_instructions=2000)
                                m.run(0x80094B9C, 0x801BF000, max_instructions=2000)
                            else:
                                m.run(handler, 0x801BF000, max_instructions=2000)
                        else: self.fail("Native bridge initializer did not terminate")
                        self.assertEqual(struct.unpack("<H", m.read(0x801B0000 + entity*0x5C + 0x52, 2))[0], expected)
                # Exact original activation loops reach the same settled
                # orientation as the native set-bit initializer above.
                start = script.get_script_pointer(entity, 4)
                code = script.bytecode[start:start+40]
                count = 128 if bit == 5 else 256
                self.assertEqual(code[:6], b"\x35" + struct.pack("<H", 0x422 + (entity-77)*4 if bit == 6 else 0x442 + (entity-85)*2 if bit == 5 else 0x448 + (entity-88)*2) + b"\x00\x00\x40")
                self.assertEqual(int.from_bytes(code[9:11], "little"), count)
                self.assertIn(bytes((0xBF if bit == 6 else 0xC0, 4, 0x80)), code)
                self.assertEqual((clear_pitch + (4*count if bit == 6 else -4*count)) & 0xFFFF, set_pitch)
        for entity, bit in ((68, 7), (72, 11)):
            instructions = [ins for pc, ins in decoded.items() if script.get_script_pointer(entity, 1) <= pc < script.get_script_pointer(entity, 2)]
            self.assertEqual({v for ins in instructions for _, v in variable_operands(ins)}, {2, 0x22, 0x3D2})
            writes = [ins for ins in instructions if ins.opcode in (0x3A, 0x3B)]
            self.assertEqual({ins.opcode for ins in writes}, {0x3A, 0x3B})
            self.assertTrue(all(int.from_bytes(ins.raw[3:5], "little") == bit for ins in writes))

    def test_nisan_composes_and_unselected_prior_files_remain_exact(self):
        nisan, _ = nisan_campaign.prepare_nisan_campaign(self.retail.read, donor_disc=DISCS[0])
        result, _ = campaign.prepare_merkava_campaign(self.retail.read, replacements=nisan)
        for resource, data in nisan.items():
            if resource != 1842: self.assertEqual(result[resource], data)
        old = AtelScript(parse_field(nisan[1842]).parts[5].data)
        new = AtelScript(parse_field(result[1842]).parts[5].data)
        for start, stop in ((0x77C, 0x77F), (0x7AC, 0x7B1), (0xA7E, 0x1CBB)):
            self.assertEqual(new.bytecode[start:stop], old.bytecode[start:stop])
        self.assertEqual(new.bytecode[AtelScript(parse_field(self.retail.read(1842)).parts[5].data).bytecode_size:old.bytecode_size], old.bytecode[AtelScript(parse_field(self.retail.read(1842)).parts[5].data).bytecode_size:])

    def test_drift_and_overlapping_clone_resources_fail_closed(self):
        for target in (822, 833, 2012, 2019, 1842, 2024, 2595):
            def drift(resource): return b"changed" if resource == target else self.retail.read(resource)
            with self.subTest(resource=target), self.assertRaises(campaign.MerkavaCampaignError):
                campaign.prepare_merkava_campaign(drift)
        with self.assertRaises(campaign.MerkavaCampaignError):
            campaign.prepare_merkava_campaign(self.retail.read, replacements={822: b"conflict"})


@unittest.skipUnless(all(p.is_file() for p in DISCS), "Both checked USA retail discs required")
class MerkavaReservationTests(unittest.TestCase):
    def test_disc2_targets_have_no_incoming_native_transition_preload_or_worldmap_link(self):
        from shared.tools.xgworldmap import WorldmapData, decompress_worldmap
        targets = set(campaign.FIELDS)
        for disc in (1, 2):
            read = RetailDisc(DISCS[disc-1], disc).read
            world = WorldmapData(decompress_worldmap(read(4052)))
            for group in range(4):
                self.assertFalse([exit for exit in world.exits(group) if exit.destination_field & 0x3FFF in targets])
            if disc == 1:
                # These numbers are legitimate Bledavik subrooms on Disc1.
                # They must remain on Disc1, rather than global file imports.
                self.assertTrue(all(len(read(606+2*f)) > 24 for f in targets))
                continue
            count, incoming = 0, []
            for field in range(730):
                try: code = AuditScript(parse_field(read(606+2*field)).parts[5].data).bytecode
                except Exception: continue
                count += 1
                for pc in range(len(code)):
                    width = 2 if code[pc:pc+2] in (b"\xFE\x65", b"\xFE\x84") else 1
                    offset = {b"\x98": 1, b"\x12": 1, b"\x47": 2, b"\xFE\x65": 2, b"\xFE\x84": 6}.get(code[pc:pc+width])
                    if offset is None or pc+offset+4 > len(code): continue
                    target = struct.unpack_from("<H", code, pc+offset)[0]
                    if target & 0x8000 and target & 0x3FFF in targets: incoming.append((field, pc, target))
            self.assertEqual(count, 205)
            self.assertFalse(incoming)

    def test_complete_both_disc_typed_and_raw_word_audit_includes_odd_aliases(self):
        words = {0x3D0, 0x3D2, 0x3D4}
        basic, extended = load_native_metadata()
        for disc in (1, 2):
            read = RetailDisc(DISCS[disc-1], disc).read
            for word in words: self.assertEqual(read(2595)[0x1930+word:0x1932+word], bytes(2))
            fields, raw_count = 0, 0
            for field in range(730):
                try: script = AuditScript(parse_field(read(606+2*field)).parts[5].data)
                except Exception: continue
                fields += 1
                decoded, _ = reachable_instructions(script, basic, extended)
                for ins in decoded.values():
                    self.assertFalse(any((v & ~1) in words for _, v in variable_operands(ins)), (disc, field, ins))
                for match in re.finditer(rb"[\xD0-\xD5]\x03", script.bytecode):
                    pos = match.start(); code = script.bytecode; raw_count += 1
                    owner = next((i for i in decoded.values() if i.pc <= pos and pos+2 <= i.pc+i.size), None)
                    if owner is None:
                        starts = [(pos-1, 1), (pos-1, 5), (pos-6, 2), (pos-5, 0xFE), (pos-3, 0x31), (pos-3, 0xFB)]
                        for start, opcode in starts:
                            if start < 0 or code[start] != opcode: continue
                            try: candidate = decode_instruction(script, start, basic, extended)
                            except Exception: continue
                            if candidate.pc <= pos and pos+2 <= candidate.pc+candidate.size:
                                owner = candidate; break
                    if owner is not None:
                        self.assertNotIn(pos-owner.pc, [offset for offset, _ in variable_operands(owner)], (disc, field, pos, owner))
                    elif code[pos:pos+3] == bytes.fromhex("D2 03 00"):
                        self.assertEqual(decode_instruction(script, pos, basic, extended).size, 4)
                    elif code[pos:pos+2] == bytes.fromhex("D4 03"):
                        self.assertEqual(decode_instruction(script, pos, basic, extended).size, 5)
                    elif code[pos-1:pos+3] == bytes.fromhex("FE D2 03 80") or code[pos-1:pos+2] == bytes.fromhex("FE D4 03"):
                        pass  # exact cross-opcode boundary, never a word operand
                    elif code[0] == 255 and pos in (3, 10):
                        self.assertEqual(md._read_field_entry(script.data, (pos-3)//7).z, 981)
                    else: self.fail(f"Unclassified raw reservation alias{disc}/{field}/{pos:04X}")
            self.assertEqual(fields, 730 if disc == 1 else 205)
            self.assertEqual(raw_count, 566 if disc == 1 else 174)


if __name__ == "__main__":
    unittest.main()
