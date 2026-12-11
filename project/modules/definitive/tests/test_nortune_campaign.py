"""Nortune story/record guards and native CPU paths; no GPU/playthrough claim."""
from importlib.util import find_spec
from pathlib import Path
import json
import re
import struct
import tempfile
import unittest

from modules.definitive import nortune_campaign as campaign
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_nisan_campaign import NisanVM
from modules.mass_driver import build as md
from shared.tools.xgatel import (AtelScript as AuditScript, decode_instruction,
    load_native_metadata, reachable_instructions, variable_operands)
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgfield import parse_field, decompress_lzss
from shared.tools.xgscript import AtelScript

ROOT = Path(__file__).resolve().parents[3]
DISCS = [ROOT / f"Xenogears (Disc {n}).bin" for n in (1, 2)]


@unittest.skipUnless(all(p.is_file() for p in DISCS), "Both checked retail discs required")
class NortuneCampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retail = RetailDisc(DISCS[1], 2)
        cls.donor = RetailDisc(DISCS[0], 1)
        cls.output, cls.audit = campaign.prepare_nortune_campaign(cls.retail.read, donor_disc=DISCS[0])
        cls.rooms = {f: parse_field(cls.output[606 + 2*f]) for f in (114, 115)}
        cls.story = parse_field(cls.output[1842]).parts[5].data
        cls.contract = json.loads(campaign.CONTRACT.read_text())

    def vm(self, field=618, bank=0):
        vm = NisanVM(self.story if field == 618 else self.rooms[field].parts[5].data)
        vm.word(campaign.STATE, bank)
        vm.word(0, 0xFC)
        vm.word(0x0248, 4)
        vm.state[0x1D34:0x1D37] = bytes((0, 0xFF, 0xFF))
        vm.writes.clear()
        return vm

    def test_only_four_unique_dummy_targets_and_composable_story_are_owned(self):
        self.assertEqual(set(self.output), {834, 835, 836, 837, 1842})
        sectors = set()
        for resource in range(834, 838):
            self.assertEqual(self.retail.read(resource), b"It's CDMAKE Dummy !\r\n\r\n ")
            sectors.add(self.retail.entries[resource-5].sector)
        self.assertEqual(len(sectors), 4)
        self.assertFalse(set(self.output) & campaign.PROTECTED_RESOURCES)
        self.assertFalse(set(self.output) & {36, 38, 2595, 4052, 1840, 1952})
        self.assertEqual(self.audit["runtime_status"], "untested")
        self.assertEqual(self.audit["allocated_resources"], [])

    def test_original_models_assets_walkmesh_encounters_and_stored_dialogue_preserved(self):
        for source, target in campaign.SOURCE_TO_CLONE.items():
            source_read = self.donor.read if source == 195 else self.retail.read
            before = parse_field(source_read(606 + 2*source))
            after = self.rooms[target]
            self.assertEqual(after.header[:0x100], before.header[:0x100])
            self.assertEqual(after.header[0x154:], before.header[0x154:])
            for part in range(9):
                if part in (5, 7): continue
                a, b = before.parts[part], after.parts[part]
                self.assertEqual(a.data, b.data)
                self.assertEqual(before.source[a.offset:a.offset+a.compressed_size],
                                 after.source[b.offset:b.offset+b.compressed_size])
            old = parse_dialogue(before.parts[7].data).blocks
            new = parse_dialogue(after.parts[7].data).blocks
            self.assertEqual([b.payload for b in new[:len(old)]], [b.payload for b in old])
            self.assertEqual(self.output[607 + 2*target], source_read(607 + 2*source))

    def test_exact_finite_prior_variants_keep_every_previous_chapter_appendage(self):
        variants = campaign._prior_variants(self.retail.read(1842))
        self.assertEqual(set(variants), {"native", "nisan", "merkava", "nisan_merkava"})
        for kind, original in variants.items():
            with self.subTest(kind=kind):
                other = {1842: original, 3999: b"unrelated"}
                result, audit = campaign.prepare_nortune_campaign(self.retail.read, other, donor_disc=DISCS[0])
                self.assertEqual(result[3999], b"unrelated")
                self.assertEqual(other[1842], original)
                self.assertEqual(audit["story"]["prior_variant"], kind)
                a, b = parse_field(original), parse_field(result[1842])
                for i in range(9):
                    if i != 5: self.assertEqual(a.parts[i].data, b.parts[i].data)
                old, new = AtelScript(a.parts[5].data), AtelScript(b.parts[5].data)
                expected = bytearray(old.bytecode)
                for pc in campaign.STORY_HOOKS:
                    self.assertEqual(expected[pc:pc+5], bytes.fromhex("98c6800880"))
                    expected[pc:pc+5] = md._jump(audit["story"]["gate_pc"]) + b"\x5B\x5B"
                self.assertEqual(new.bytecode[:old.bytecode_size], expected)
                self.assertEqual(new.to_bytes()[:old.bytecode_offset], old.to_bytes()[:old.bytecode_offset])

    def test_both_first_story_and_real_save11_hooks_preserve_full_live_state(self):
        for pc in campaign.STORY_HOOKS:
            for phase in (*range(8), 0xA500, 0xA503, 0xA504):
                vm = self.vm(bank=phase)
                before = bytes(vm.state)
                vm.execute(pc)
                expected = bytearray(before)
                if phase & 4:
                    destination = (198, 8)
                else:
                    destination = (115 if phase & 2 else 114, 0)
                    struct.pack_into("<H", expected, 0x1930 + campaign.STATE, phase | 1)
                self.assertEqual(vm.field, destination)
                self.assertEqual(bytes(vm.state), expected)
                self.assertFalse(set(vm.writes) - {campaign.STATE})
                self.assertEqual(vm.word(0), 0xFC)
                self.assertEqual(vm.word(0x0248), 4)
        # Both native preparation helpers/0054=11 and the ensuing aftermath
        # are included in the exact-prefix comparison above, not reconstructed.

    def test_board_begin_and_cancellation_only_change_private_phase_and_choice_scratch(self):
        for field, actor, bit, destination in ((114, 3, 1, (115, 0)), (115, 12, 2, (198, 8))):
            for choice in (1, 2):
                vm = self.vm(field, bank=0xA501 if field == 114 else 0xA503)
                before = bytes(vm.state)
                vm.choice = choice
                pc = AtelScript(self.rooms[field].parts[5].data).get_script_pointer(actor, 2)
                vm.execute(pc)
                expected = bytearray(before)
                struct.pack_into("<H", expected, 0x1930 + 0x14, choice)
                if choice == 1:
                    struct.pack_into("<H", expected, 0x1930 + campaign.STATE,
                                     struct.unpack_from("<H", before, 0x1930 + campaign.STATE)[0] | 1 << bit)
                self.assertEqual(vm.field, destination if choice == 1 else None)
                self.assertEqual(bytes(vm.state), expected)
                self.assertEqual(len(vm.dialogue), 2)

    def test_bridge_return_keeps_boarded_state_and_uses_safe_city_arrival(self):
        vm = self.vm(115, bank=3)
        before = bytes(vm.state)
        vm.execute(AtelScript(self.rooms[115].parts[5].data).get_script_pointer(40, 2))
        self.assertEqual(vm.field, (114, 1))
        self.assertEqual(bytes(vm.state), before)
        self.assertEqual(md._read_field_entry(self.rooms[114].parts[5].data, 1),
                         md.FieldEntryAddition(-25, -1810, 0, 4, 0))

    def test_reachable_graph_has_only_new_routes_cast_and_explicit_private_state(self):
        basic, extended = load_native_metadata()
        routes = set()
        for field, parsed in self.rooms.items():
            decoded, warnings = reachable_instructions(AuditScript(parsed.parts[5].data), basic, extended)
            self.assertEqual(warnings, [])
            globals_ = {v & ~1 for ins in decoded.values() for _, v in variable_operands(ins) if v < 0x400}
            self.assertEqual(globals_, {0x14, campaign.STATE})
            self.assertFalse(any(i.opcode in (0x87, 0x8C, 0x8D) for i in decoded.values()))
            forbidden = {0x18, 0x19, 0x1A, 0x3A, 0x3B, 0x7F, 0x84, 0x9F, 0xA1, 0xDE}
            self.assertFalse(any(i.extended_opcode in forbidden for i in decoded.values()))
            self.assertEqual([i.raw for i in decoded.values() if i.opcode == 0x16], [bytes.fromhex("160080")])
            self.assertEqual([i.raw for i in decoded.values() if i.extended_opcode == 0x42], [bytes.fromhex("fe420080")])
            self.assertEqual([i.raw for i in decoded.values() if i.opcode == 0xF7], [campaign.NO_ENCOUNTERS])
            self.assertEqual([i.raw for i in decoded.values() if i.opcode == 0x75], [bytes.fromhex("753a80")])
            if field == 114:
                self.assertTrue(all(pc >= AtelScript(parse_field(self.donor.read(996)).parts[5].data).bytecode_size
                                    for pc in decoded))  # No source195 plot remains reachable.
            for ins in decoded.values():
                if ins.opcode == 0x98:
                    routes.add((field, *(v & 0x7FFF for v in struct.unpack_from("<HH", ins.raw, 1))))
        self.assertEqual(routes, {(114, 115, 0), (115, 114, 1), (115, 198, 8)})

    def test_genuine_native198_battle_party_gear_and_return_are_never_reimplemented(self):
        self.assertFalse(campaign.PROTECTED_RESOURCES & self.output.keys())
        original = AtelScript(parse_field(self.retail.read(1002)).parts[5].data).bytecode
        self.assertEqual(original[0x7D:0x80], bytes.fromhex("753a80"))
        self.assertEqual(original[0x123:0x129], bytes.fromhex("fea103801280"))
        self.assertEqual(original[0x12D:0x133], bytes.fromhex("fede03800004"))
        self.assertEqual(original[0x141:0x14B], bytes.fromhex("fe84088003806a820080"))
        self.assertEqual(original[0x14B:0x14D], bytes.fromhex("fe7f"))
        self.assertEqual(self.audit["story"]["native_event"], [198, 8])
        self.assertTrue(self.audit["story"]["committed_is_not_victory"])

    def test_city_uses_unchanged_native_human_scale_street_camera_and_foot_init(self):
        original = AtelScript(parse_field(self.donor.read(996)).parts[5].data)
        clone = AtelScript(self.rooms[114].parts[5].data)
        self.assertEqual(original.bytecode[0x5C:0x60], campaign.NATIVE_CITY_CAMERA)
        self.assertEqual(original.bytecode[0x55:0x5C], bytes.fromhex("a0018023800084"))
        start = clone.get_script_pointer(0, 0)
        init = clone.bytecode[start:start+40]
        self.assertIn(bytes.fromhex("a0018023800084 9d009600 00"), init)
        self.assertEqual(campaign.CITY_CAMERA_DISTANCE, 0x1600)
        self.assertEqual(self.contract["city_camera"]["source_hex"], "9d009600")
        self.assertEqual(self.audit["rooms"][0]["native_street_camera_distance"], 0x1600)
        pc = clone.get_script_pointer(1, 0)
        self.assertEqual(clone.bytecode[pc:pc+11], original.bytecode[0xD7:0xE2])

    def test_short_street_arrivals_guard_banks_and_escort_fade_are_checked(self):
        from modules.soylent_system.base import _walkmesh_layer, _point_inside_triangle
        original = parse_field(self.donor.read(996))
        guard = md._indexed_bundle_entry(original.parts[3].data, 5)
        import hashlib
        self.assertEqual(hashlib.sha256(guard).hexdigest(),
                         "77ba12d66f7165fc5c2d5f4862351e8e8190de1d15e8c2770526e31d20687f3f")
        self.assertEqual(struct.unpack_from("<4H", original.header, 40), (448,256,0,1))
        script = AtelScript(self.rooms[114].parts[5].data)
        self.assertEqual(md._read_field_entry(script.to_bytes(), 0), md.FieldEntryAddition(-25,-1160,0,4,0))
        self.assertEqual(md._read_field_entry(script.to_bytes(), 1), md.FieldEntryAddition(-25,-1810,0,4,0))
        walkmesh = self.rooms[114].parts[1].data
        triangles = _walkmesh_layer(walkmesh, 0)
        material_offset = struct.unpack_from("<I", walkmesh, 0x14)[0]
        triangle_offset = struct.unpack_from("<I", walkmesh, 0x18)[0]
        for point in ((-25,-1160),(-25,-1810),(-25,-2062),(-25,-1970),(-140,-1130),(-60,-1130)):
            containing = [i for i,t in enumerate(triangles) if _point_inside_triangle(point,t)]
            self.assertTrue(containing, point)
            for i in containing:
                material = struct.unpack_from("<H",walkmesh,triangle_offset+14*i+12)[0]
                self.assertEqual(struct.unpack_from("<I",walkmesh,material_offset+4*material)[0],0)
        for actor, x, z in ((3,-25,-2062),(6,-140,-1130)):
            pc = script.get_script_pointer(actor,0)
            self.assertEqual(script.bytecode[pc:pc+9], bytes.fromhex("0b058019")+struct.pack("<hh",x,z)+b"\xC0")
        pc = script.get_script_pointer(3,2)
        basic, extended = load_native_metadata()
        decoded, warnings = reachable_instructions(AuditScript(self.rooms[114].parts[5].data), basic, extended)
        self.assertEqual(warnings,[])
        fade = next(i for i in decoded.values() if i.opcode==0xB4)
        self.assertGreater(fade.pc,pc)
        self.assertEqual(script.bytecode[fade.pc:fade.pc+11],bytes.fromhex("b40180261e809873800080"))
        self.assertEqual(self.audit["rooms"][0]["active_script_actors"],[0,1,2,3,6])

    def test_whole_clean_disc1_donor_is_required_and_disc2_source_slots_remain_dummy(self):
        self.assertEqual(self.audit["disc1_donor_sha256"],
                         "39c547a9afc6da15d847ef81a2c6cea1a6516bdfa562cf13b0999b04e8598bda")
        for resource in (996,997):
            self.assertEqual(self.retail.read(resource),b"It's CDMAKE Dummy !\r\n\r\n ")
            self.assertNotIn(resource,self.output)
        with tempfile.TemporaryDirectory(prefix="nortune-donor-", dir=ROOT/"work") as folder:
            path = Path(folder)/"foreign.bin"
            path.write_bytes(b"foreign")
            with self.assertRaisesRegex(campaign.NortuneCampaignError,"clean USA Disc1"):
                campaign.prepare_nortune_campaign(self.retail.read,donor_disc=path)

    def test_foreign_inputs_and_unknown_prior_compositions_fail_closed(self):
        for resource in (834, 837, 996, 997, 1002, 1003, 1186, 1187, 1842):
            def changed(cid): return b"foreign" if cid == resource else self.retail.read(cid)
            with self.subTest(resource=resource), self.assertRaises(campaign.NortuneCampaignError):
                campaign.prepare_nortune_campaign(changed, donor_disc=DISCS[0])
        for replacement in ({834: b"overlap"}, {1002: b"overlap"}, {1842: b"unknown"}, self.output):
            with self.assertRaises(campaign.NortuneCampaignError):
                campaign.prepare_nortune_campaign(self.retail.read, replacement, donor_disc=DISCS[0])
        with self.assertRaises(campaign.NortuneCampaignError):
            campaign.prepare_nortune_campaign(RetailDisc(DISCS[0], 1).read, donor_disc=DISCS[0])


@unittest.skipUnless(find_spec("unicorn") and all(p.is_file() for p in DISCS), "Native CPU audit needs local discs and Unicorn")
class NortuneNativeConsumerTests(unittest.TestCase):
    def machine(self, disc, encoded, *, extended=False):
        from modules.definitive.cpu_audit import Machine
        packed = RetailDisc(DISCS[disc-1], disc).read(36)
        data = decompress_lzss(packed + bytes(64), int.from_bytes(packed[:4], "little")).data
        m = Machine(data, 0x8006FAF0)
        for address, value, width in ((0x800B0078, 0x80100000, 4), (0x800ADC00, 0x80102000, 4),
                                      (0x801000CC, 0x10 + int(extended), 2)):
            m.write(address, value.to_bytes(width, "little"))
        m.write(0x80102010, encoded)
        m.reg("sp", 0x801FF000); m.reg("ra", 0x801FF100)
        table = 0x3EBB0 if extended else 0x3E7B0
        handler = struct.unpack_from("<I", data, table + 4*encoded[int(extended)])[0]
        return m, handler

    def test_native_street_camera_writes_only_transient_interpolation_and_pc(self):
        for disc in (1, 2):
            m, handler = self.machine(disc, bytes.fromhex("9d009600"))
            self.assertEqual(handler, 0x8009A34C)
            kernel = bytes((i*37+13)&255 for i in range(0x2358))
            variables = bytes((i*17+3)&255 for i in range(0x800))
            m.write(0x80110000, kernel); m.write(0x800C3A68, variables)
            m.write(0x8005A39C, struct.pack("<I", 0x80110000))
            m.write(0x800AF9FE, struct.pack("<H", 0x3200))
            m.write(0x800AF9D8, bytes(4)); m.write(0x800B21D8, struct.pack("<I", 5))
            from unicorn import UC_HOOK_MEM_WRITE
            writes = set()
            def write(cpu, access, address, size, value, data):
                if not 0x1FEF00 <= address < 0x1FF100: writes.add((address, size))
            hook = m.cpu.hook_add(UC_HOOK_MEM_WRITE, write)
            m.run(handler, 0x801FF100); m.cpu.hook_del(hook)
            self.assertEqual(writes, {(0x1000CC,2),(0xAFA1C,2),(0xB21D8,4),
                                     (0xAFA20,4),(0xAF9D8,4),(0xAFA24,4)})
            self.assertEqual(m.read(0x800AFA24,4), struct.pack("<i", -0x1C000000))
            self.assertEqual(m.read(0x800AFA20,4), struct.pack("<I", 0x32000000))
            self.assertEqual(m.read(0x80110000,len(kernel)), kernel)
            self.assertEqual(m.read(0x800C3A68,len(variables)), variables)

    def test_actual_fe42_preserves_full_records_and_names_exact_representation_writes(self):
        for disc in (1, 2):
            for field in (114, 115):
                for old_flag in (0, 1, 3):
                    m, handler = self.machine(disc, bytes.fromhex("fe420080"), extended=True)
                    self.assertEqual(handler, 0x8009FCAC)
                    kernel = bytearray((i*37+13) & 255 for i in range(0x2358)); kernel[0x22B1] = old_flag
                    variables = bytearray((i*17+3) & 255 for i in range(0x800))
                    m.write(0x80110000, kernel); m.write(0x800C3A68, variables)
                    m.write(0x8005A39C, struct.pack("<I", 0x80110000))
                    m.write(0x8004F34C, struct.pack("<I", field))
                    m.run(handler, 0x801FF100)
                    kernel[0x22B1] = 0
                    for at, value in ((0x2A, field), (0x2C, 0), (0x2E, 0)):
                        struct.pack_into("<H", variables, at, value)
                    self.assertEqual(m.read(0x80110000, len(kernel)), kernel)
                    self.assertEqual(m.read(0x800C3A68, len(variables)), variables)
                    self.assertEqual(m.read(0x801000CC, 2), b"\x14\0")

    def test_native_f7_zero_timer_exits_real_scheduler_before_selection_or_writes(self):
        from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
        for disc in (1, 2):
            m, handler = self.machine(disc, campaign.NO_ENCOUNTERS)
            self.assertEqual(handler, 0x8008E85C)
            for a in (0x800B2294, 0x800B2298, 0x800B229C):
                m.write(a, struct.pack("<I", 0x1234))
            m.run(handler, 0x801FF100)
            for a in (0x800B2294, 0x800B2298, 0x800B229C):
                self.assertEqual(m.read(a, 4), bytes(4))
            self.assertEqual(m.read(0x801000CC, 2), b"\x15\0")
            for a, v, n in ((0x800ADBDC,1,4), (0x800ADBE4,1,4), (0x800ADBEC,1,4),
                            (0x8004F308,0,4), (0x800B2176,0,2), (0x800ADB2C,0,4), (0x800ADB04,1,1)):
                m.write(a, v.to_bytes(n, "little"))
            visited, writes = set(), []
            def seen(cpu, pc, size, data): visited.add(pc)
            def write(cpu, access, address, size, value, data):
                if not 0x1FEF00 <= address < 0x1FF100: writes.append((address, size, value))
            hp = m.cpu.hook_add(UC_HOOK_CODE, seen)
            hw = m.cpu.hook_add(UC_HOOK_MEM_WRITE, write)
            for _ in range(64):
                m.reg("sp", 0x801FF000); m.reg("ra", 0x801FF100)
                m.run(0x80079288, 0x801FF100)
            m.cpu.hook_del(hp); m.cpu.hook_del(hw)
            self.assertIn(0x800792F4, visited)
            self.assertFalse(any(0x800792FC <= pc < 0x80079530 for pc in visited))
            self.assertEqual(writes, [])


@unittest.skipUnless(all(p.is_file() for p in DISCS), "Both checked retail discs required")
class NortuneReservationTests(unittest.TestCase):
    def test_both_disc_literal_odd_packed_and_worldmap_reservations(self):
        from shared.tools.xgworldmap import WorldmapData, decompress_worldmap
        basic, extended = load_native_metadata()
        for disc in (1, 2):
            retail = RetailDisc(DISCS[disc-1], disc)
            self.assertEqual(retail.read(2595)[0x1930+campaign.STATE:0x1932+campaign.STATE], b"\0\0")
            aliases, count, incoming = 0, 0, []
            for field in range(730):
                try: script = AuditScript(parse_field(retail.read(606 + 2*field)).parts[5].data)
                except Exception: continue
                count += 1
                code = script.bytecode
                decoded, _ = reachable_instructions(script, basic, extended)
                self.assertFalse([v for ins in decoded.values() for _,v in variable_operands(ins) if v & ~1 == campaign.STATE])
                for match in re.finditer(rb"[\xCC\xCD]\x03", code):
                    pos = match.start()
                    owner = next((i for i in decoded.values() if i.pc <= pos and pos+2 <= i.pc+i.size), None)
                    if owner is None:
                        owner = decode_instruction(script, pos-1 if code[pos-1] == 1 else pos-6, basic, extended)
                    self.assertTrue(owner.pc <= pos and pos+2 <= owner.pc+owner.size)
                    self.assertNotIn(pos-owner.pc, [at for at,_ in variable_operands(owner)])
                    aliases += 1
                for match in re.finditer(rb"\xFE[\x0A\x0B]|\xFB", code):
                    pos = match.end()
                    if pos+2 <= len(code):
                        self.assertNotEqual((struct.unpack_from("<H", code, pos)[0] >> 4) & ~1, campaign.STATE)
                if disc == 2:
                    for pc in range(len(code)):
                        width = 2 if code[pc:pc+2] in (b"\xFE\x65", b"\xFE\x84") else 1
                        at = {b"\x98":1, b"\x12":1, b"\x47":2, b"\xFE\x65":2, b"\xFE\x84":6}.get(code[pc:pc+width])
                        if at is not None and pc+at+4 <= len(code):
                            target = struct.unpack_from("<H", code, pc+at)[0]
                            if target & 0x8000 and target & 0x3FFF in (114,115): incoming.append((field,pc))
            self.assertEqual((count,aliases), (730,33) if disc == 1 else (205,11))
            self.assertEqual(incoming, [])
            world = WorldmapData(decompress_worldmap(retail.read(4052)))
            for group in range(4):
                self.assertFalse([x for x in world.exits(group) if x.destination_field & 0x3FFF in (114,115)])


if __name__ == "__main__":
    unittest.main()
