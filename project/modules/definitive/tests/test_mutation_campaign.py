"""Mutation source/control/native variable tests; no rendering acceptance claim."""
from importlib.util import find_spec
from pathlib import Path
import hashlib
import json
import re
import struct
import unittest
from unittest.mock import patch

from modules.definitive import mutation_campaign as campaign
from modules.definitive.build import RetailDisc
from modules.definitive.item_spell_audit import decode_member
from modules.definitive.tests.test_nisan_campaign import NisanVM
from modules.mass_driver import build as md
from modules.soylent_system import base as geometry
from shared.tools.xgatel import (AtelScript as AuditScript, load_native_metadata,
                                reachable_instructions, variable_operands)
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript

ROOT = Path(__file__).resolve().parents[3]
DISCS = [ROOT / f"Xenogears (Disc {n}).bin" for n in (1, 2)]


class MutationVM(NisanVM):
    """Canonical emitted-control model plus native door/call acknowledgments."""
    def execute(self, pc, *, stop=(), limit=2500):
        for _ in range(limit):
            try:
                return super().execute(pc, stop=stop, limit=limit)
            except AssertionError as error:
                match = re.fullmatch(r"Unexpected Nisan scene opcode([0-9A-F]{2}) at([0-9A-F]{4})", str(error))
                if match is None: raise
                op, pc = (int(v, 16) for v in match.groups())
                if op == 9:
                    actor, slot = self.code[pc+1], self.code[pc+2] & 31
                    if (actor, slot) != (campaign.PATIENT, 4):
                        raise AssertionError("Unexpected mutation call")
                    self.execute(self.script.get_script_pointer(actor, slot))
                    pc += 3
                elif op == 0x47:
                    self.field = tuple(v & 0x7FFF for v in struct.unpack_from("<HH", self.code, pc+2))
                    return pc
                elif op in (0x15, 0x1F, 0xC4, 0x4A):
                    pc += {0x15: 1, 0x1F: 2, 0xC4: 2, 0x4A: 6}[op]
                else: raise
        raise AssertionError("Mutation routine did not finish")


@unittest.skipUnless(all(p.is_file() for p in DISCS), "Checked USA retail discs required")
class MutationCampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.donor, cls.retail = RetailDisc(DISCS[0], 1), RetailDisc(DISCS[1], 2)
        cls.output, cls.audit = campaign.prepare_mutation_campaign(cls.retail.read, donor_disc=DISCS[0])
        cls.rooms = {f: parse_field(cls.output[606+2*f]) for f in (116, 117)}
        cls.story = parse_field(cls.output[1842]).parts[5].data
        cls.contract = json.loads(campaign.CONTRACT.read_text())

    def vm(self, field=618, phase=0):
        vm = MutationVM(self.story if field == 618 else self.rooms[field].parts[5].data)
        vm.word(campaign.STATE, phase)
        vm.word(0, 0x102); vm.word(0x0248, 0)
        vm.state[0x1D34:0x1D37] = bytes((0, 9, 1))
        vm.writes.clear()
        return vm

    def test_exact_dummy_ownership_and_all_original_asset_components_preserved(self):
        self.assertEqual(set(self.output), {838, 839, 840, 841, 1842})
        sectors = set()
        for cid in range(838, 842):
            self.assertEqual(self.retail.read(cid), b"It's CDMAKE Dummy !\r\n\r\n ")
            sectors.add(self.retail.entries[cid-5].sector)
        self.assertEqual(len(sectors), 4)
        for source, target in campaign.SOURCE_TO_CLONE.items():
            old, new = parse_field(self.donor.read(606+2*source)), self.rooms[target]
            self.assertEqual(old.header[:0x100], new.header[:0x100])
            self.assertEqual(old.header[0x154:], new.header[0x154:])
            for n in range(9):
                if n in (5, 7): continue
                a, b = old.parts[n], new.parts[n]
                self.assertEqual(a.data, b.data)
                self.assertEqual(old.source[a.offset:a.offset+a.compressed_size],
                                 new.source[b.offset:b.offset+b.compressed_size])
            old_text, new_text = parse_dialogue(old.parts[7].data).blocks, parse_dialogue(new.parts[7].data).blocks
            self.assertEqual([b.payload for b in new_text[:len(old_text)]], [b.payload for b in old_text])
            self.assertEqual(self.output[607+2*target], self.donor.read(607+2*source))
        self.assertEqual(self.audit["runtime_status"], "untested")

    def test_all_eight_exact_prior_variants_preserve_every_original_byte_except_hook(self):
        original = self.retail.read(1842)
        variants = campaign._prior_variants(original)
        self.assertEqual(len(variants), 8)
        for kind, old_bundle in variants.items():
            with self.subTest(kind=kind):
                result, audit = campaign._story(original, old_bundle, self.contract["story"])
                old, new = parse_field(old_bundle), parse_field(result)
                for n in range(9):
                    if n != 5: self.assertEqual(old.parts[n].data, new.parts[n].data)
                a, b = AtelScript(old.parts[5].data), AtelScript(new.parts[5].data)
                expected = bytearray(a.bytecode)
                expected[0x6D9:0x6DE] = md._jump(audit["gate_pc"]) + b"\x5B\x5B"
                self.assertEqual(b.bytecode[:a.bytecode_size], expected)
                self.assertEqual(a.to_bytes()[:a.bytecode_offset], b.to_bytes()[:b.bytecode_offset])
                self.assertEqual(b.bytecode[0x6A3:0x6A6], bytes.fromhex("091d25"))
                self.assertEqual(b.bytecode[0x22C6:0x22CC], bytes.fromhex("fea103800c80"))
        for foreign in (b"foreign", self.output[1842]):
            with self.assertRaises(campaign.MutationCampaignError):
                campaign._story(original, foreign, self.contract["story"])

    def test_qualified_cameras_change_only_the_inn_entry_camera_byte(self):
        for source, target, parameters, camera in ((93, 116, (0, 6), 4), (87, 117, (0,), 6)):
            data = self.rooms[target].parts[5].data
            for parameter in parameters:
                self.assertEqual(md._read_field_entry(data, parameter), campaign.ARRIVALS[source])
            report = next(q for q in self.audit["rooms"] if q["field"] == target)
            self.assertEqual(report["camera_byte"], camera)
            self.assertEqual(self.contract["design"]["camera"][str(target)], camera)
        with patch.dict(campaign.ARRIVALS, {87: md.FieldEntryAddition(164, 0, 0, 4, 6)}):
            old_bundle, _ = campaign._clone(self.donor.read(780), 87)
        old, new = parse_field(old_bundle), self.rooms[117]
        for n in range(9):
            if n != 5:
                self.assertEqual(old.parts[n].data, new.parts[n].data)
        a, b = old.parts[5].data, new.parts[5].data
        camera_at = AtelScript(a).bytecode_offset + 6
        self.assertEqual(len(a), len(b))
        self.assertEqual([n for n, (x, y) in enumerate(zip(a, b)) if x != y], [camera_at])
        self.assertEqual((a[camera_at], b[camera_at]), (4, 6))

    def test_story_gate_has_no_live_kernel_write_and_cannot_replay_native_cleanup(self):
        for phase in (*range(32), 0xA500, 0xA507, 0xFFFF):
            vm = self.vm(phase=phase); before = bytes(vm.state)
            vm.execute(campaign.STORY_HOOK)
            expected = (273, 9) if phase & 16 else ((117, 0) if phase & 4 else (116, 0))
            self.assertEqual(vm.field, expected)
            self.assertEqual(bytes(vm.state), before)
            self.assertEqual(vm.writes, [])

    def test_directors_unlock_once_then_keep_update_slot_in_wait_loop(self):
        basic, extended = load_native_metadata()
        for field, source, actor in ((116, 93, 1), (117, 87, 0)):
            data = self.rooms[field].parts[5].data
            script = AtelScript(data)
            decoded, warnings = reachable_instructions(AuditScript(data), basic, extended)
            self.assertEqual(warnings, [])
            start = script.get_script_pointer(actor, 1)
            roots = [pc for _, _, pc in AuditScript(data).entry_points() if pc > start]
            end = min(roots, default=len(script.bytecode))
            unlock = max(pc for pc, i in decoded.items()
                         if start <= pc < end and i.extended_opcode == 0x53)
            idle = unlock + 2
            self.assertEqual(decoded[idle].opcode, 0x26,
                             "STOP would restart slot1 and re-lock player controls")
            for phase in (*range(32), 0xA500, 0xA507, 0xFFFF):
                with self.subTest(field=field, phase=phase):
                    vm = self.vm(field, phase); before = bytes(vm.state)
                    self.assertEqual(vm.execute(start, stop=(idle,)), idle)
                    expected = bytearray(before)
                    struct.pack_into("<H", expected, 0x1930 + campaign.STATE,
                                     phase | 1 if source == 93 else phase)
                    self.assertEqual(vm.state, expected)
                    self.assertEqual(len(vm.dialogue), 4 if source == 93 and not phase & 1 else 0)
                    snapshot, dialogue, writes = bytes(vm.state), list(vm.dialogue), list(vm.writes)
                    pc = idle
                    for _ in range(4096):
                        instruction = decoded[pc]
                        self.assertNotIn(instruction.opcode, (0, 0x5B),
                                         "Idle must never terminate and restart slot1")
                        self.assertNotEqual(instruction.extended_opcode, 0x54,
                                            "Idle must never re-lock controls")
                        self.assertNotEqual(pc, start)
                        if instruction.opcode == 0x26:
                            pc += instruction.size
                        elif instruction.opcode == 1:
                            pc = struct.unpack_from("<H", instruction.raw, 1)[0]
                        else:
                            self.fail(f"Unexpected idle side effect at {pc:04X}: {instruction.raw.hex()}")
                    self.assertEqual(bytes(vm.state), snapshot)
                    self.assertEqual(vm.dialogue, dialogue)
                    self.assertEqual(vm.writes, writes)

    def test_one_patient_transport_then_repeatable_return_and_handoff(self):
        street = AtelScript(self.rooms[116].parts[5].data)
        inn = AtelScript(self.rooms[117].parts[5].data)
        for choice in (1, 2):
            vm = self.vm(116, 0xA501); vm.choice = choice
            before = bytes(vm.state)
            vm.execute(street.get_script_pointer(campaign.PATIENT, 2))
            expected = bytearray(before)
            struct.pack_into("<H", expected, 0x1944, choice)
            if choice == 1: struct.pack_into("<H", expected, 0x1930+campaign.STATE, 0xA503)
            self.assertEqual(vm.state, expected)
            vm.execute(street.get_script_pointer(campaign.INN_DOOR, 2))
            self.assertEqual(vm.field, (117, 0) if choice == 1 else None)
            self.assertEqual(vm.word(campaign.STATE), 0xA507 if choice == 1 else 0xA501)
        for phase, count in ((0xA507, 3), (0xA50F, 1)):
            vm = self.vm(117, phase); before = bytes(vm.state)
            vm.execute(inn.get_script_pointer(campaign.ATTENDANT, 2))
            expected = bytearray(before)
            struct.pack_into("<H", expected, 0x1930+campaign.STATE, phase | 8)
            self.assertEqual(vm.state, expected)
            self.assertEqual(len(vm.dialogue), count)
            self.assertIsNone(vm.field)

    def test_pending_exit_cancel_depart_and_optional_patient_preserve_whole_records(self):
        script = AtelScript(self.rooms[117].parts[5].data)
        for phase in (0xA507, 0xA50F):
            for choice in (1, 2):
                vm = self.vm(117, phase); vm.choice = choice; before = bytes(vm.state)
                vm.execute(script.get_script_pointer(campaign.STREET_DOOR, 2))
                expected = bytearray(before)
                if phase & 8:
                    struct.pack_into("<H", expected, 0x1944, choice)
                    if choice == 1: struct.pack_into("<H", expected, 0x1930+campaign.STATE, phase | 16)
                self.assertEqual(vm.state, expected)
                self.assertEqual(vm.field, (273, 9) if phase & 8 and choice == 1 else (116, 6))
        vm = self.vm(117, 0xA507); before = bytes(vm.state)
        vm.execute(script.get_script_pointer(campaign.INN_PATIENT, 2))
        self.assertEqual(vm.state, before)
        self.assertEqual(len(vm.dialogue), 3)

    def test_routes_cast_and_source_patient_packet_use_no_unqualified_pose_or_lore(self):
        basic, extended = load_native_metadata(); routes = set()
        forbidden = {0x18, 0x19, 0x1A, 0x3A, 0x3B, 0x41, 0x42, 0x7F, 0x84, 0x9F, 0xA1, 0xDE}
        for field, parsed in self.rooms.items():
            ins, warnings = reachable_instructions(AuditScript(parsed.parts[5].data), basic, extended)
            self.assertEqual(warnings, [])
            self.assertEqual({v & ~1 for i in ins.values() for _, v in variable_operands(i) if v < 0x400}, {campaign.STATE, 0x14})
            self.assertFalse(any(i.opcode in (0x79, 0x7A, 0x87, 0x8C, 0x8D) for i in ins.values()))
            self.assertFalse(any(i.extended_opcode in forbidden for i in ins.values()))
            self.assertEqual([i.raw for i in ins.values() if i.opcode == 0xF7], [campaign.NO_ENCOUNTERS])
            self.assertEqual({i.raw for i in ins.values() if i.opcode == 0x16},
                             {bytes.fromhex(v) for v in ("160080", "160180", "160980")})
            for i in ins.values():
                if i.opcode in (0x47, 0x98):
                    routes.add((field, *(v & 0x7FFF for v in struct.unpack_from("<HH", i.raw, 2 if i.opcode == 0x47 else 1))))
        self.assertEqual(routes, {(116, 117, 0), (117, 116, 6), (117, 273, 9)})
        exterior, interior = (parse_field(self.donor.read(c)) for c in (792, 780))
        self.assertEqual(md._indexed_bundle_entry(exterior.parts[3].data, 2), md._indexed_bundle_entry(interior.parts[3].data, 0))
        for p, bank in ((exterior, 2), (interior, 0)):
            self.assertEqual(struct.unpack_from("<H", p.header, bank*8+6)[0], 1)
        text = " ".join(campaign.TEXT.values()).lower()
        self.assertFalse(any(term in text for term in ("krelian", "virus", "limiter", "assembler", "sophia", "ministry", "cured")))
        self.assertIn("they'd heard", text)

    def test_transport_samples_are_ordinary_and_keep_clear_of_the_door_approach(self):
        w = parse_field(self.donor.read(792)).parts[1].data
        triangles = geometry._walkmesh_layer(w, 1)
        a, b = campaign.POINTS[93]["patient"], campaign.POINTS[93]["transport_stage"]
        for step in range(41):
            point = tuple((x*(40-step)+y*step)/40 for x, y in zip(a, b))
            self.assertTrue(any(geometry._point_inside_triangle(point, triangles[t]) for t in (300, 301, 302)))
        door = campaign.POINTS[93]["door_approach"]
        self.assertGreater(sum((x-y)**2 for x, y in zip(b, door)), 48**2)

    def test_changed_sources_targets_runtime_and_unknown_compositions_fail_closed(self):
        for cid in (838, 841, 36, 492, 1842):
            def changed(n): return b"foreign" if n == cid else self.retail.read(n)
            with self.subTest(resource=cid), self.assertRaises(campaign.MutationCampaignError):
                campaign.prepare_mutation_campaign(changed, donor_disc=DISCS[0])
        for prior in ({838: b"overlap"}, {1842: b"unknown"}, self.output):
            with self.assertRaises(campaign.MutationCampaignError):
                campaign.prepare_mutation_campaign(self.retail.read, donor_disc=DISCS[0], replacements=prior)
        with self.assertRaises(campaign.MutationCampaignError):
            campaign.prepare_mutation_campaign(self.retail.read, donor_disc=DISCS[1])


@unittest.skipUnless(find_spec("unicorn") and all(p.is_file() for p in DISCS), "Native CPU test requires local media and Unicorn")
class MutationNativeConsumers(unittest.TestCase):
    def machine(self, disc, code):
        from modules.definitive.cpu_audit import Machine
        d = RetailDisc(DISCS[disc-1], disc); native = decode_member(d.read(36))
        m = Machine(native, 0x8006FAF0)
        exe = d.read(22); address, size = struct.unpack_from("<II", exe, 0x18)
        m.write(address, exe[0x800:0x800+size])
        kernel = bytearray((i*37+13)&255 for i in range(0x2358))
        variables = bytearray((i*17+3)&255 for i in range(0x800))
        m.write(0x80110000, kernel); m.write(0x800C3A68, variables)
        m.write(0x8005A39C, struct.pack("<I", 0x80110000))
        m.write(0x800B0078, struct.pack("<I", 0x80100000))
        m.write(0x800ADC00, struct.pack("<I", 0x80120000)); m.write(0x80120000, code)
        m.write(0x80062590, struct.pack("<III", 0, 9, 1))
        return m, native, kernel, variables

    def test_actual_name_lookup_and_native_portrait_handler_preserve_full_kernel_and_variables(self):
        for disc in (1, 2):
            for operand, expected in ((0, 0), (1, 1), (2, 2), (9, 9), (0xFD, 0), (0xFE, 9), (0xFF, 1)):
                m, native, kernel, variables = self.machine(disc, b"\xFE\x0D" + md._immediate(operand))
                self.assertEqual(native[0x800AE1E0-0x8006FAF0:0x800AE1F6-0x8006FAF0], bytes.fromhex("00000606111113141515171718181c1c1b1b11111919"))
                m.write(0x801000CC, b"\x01\0")
                m.reg("sp", 0x801FF000); m.reg("ra", 0x801FF100)
                m.run(0x8008CF9C, 0x801FF100)
                self.assertEqual(m.read(0x80100080, 1), bytes((expected,)))
                self.assertEqual(m.read(0x801000CC, 2), b"\x04\0")
                self.assertEqual(m.read(0x80110000, len(kernel)), kernel)
                self.assertEqual(m.read(0x800C3A68, len(variables)), variables)

    def test_real_bit_consumer_writes_only_qualified_ce_word_for_all_five_bits_and_states(self):
        for disc in (1, 2):
            for before in (0, 1, 7, 0xA500, 0xFFFF):
                for bit in range(5):
                    encoded = bytes((0x3A,)) + struct.pack("<HHB", campaign.STATE, bit, 0x40)
                    m, native, kernel, variables = self.machine(disc, encoded)
                    struct.pack_into("<H", kernel, 0x1930+campaign.STATE, before)
                    # Field variables are authoritative live storage. Ordinary
                    # native save synchronization owns kernel persistence.
                    struct.pack_into("<H", variables, campaign.STATE, before)
                    m.write(0x80110000, kernel); m.write(0x800C3A68, variables)
                    m.write(0x801000CC, bytes(2))
                    m.reg("sp", 0x801FF000); m.reg("ra", 0x801FF100)
                    handler = struct.unpack_from("<I", native, 0x3E7B0+0x3A*4)[0]
                    m.run(handler, 0x801FF100)
                    after = before | 1 << bit
                    struct.pack_into("<H", variables, campaign.STATE, after)
                    # Native ordinary field-variable writes update live storage;
                    # save synchronization is owned by the original engine.
                    self.assertEqual(m.read(0x80110000, len(kernel)), kernel)
                    self.assertEqual(m.read(0x800C3A68, len(variables)), variables)
                    self.assertEqual(m.read(0x801000CC, 2), b"\x06\0")

