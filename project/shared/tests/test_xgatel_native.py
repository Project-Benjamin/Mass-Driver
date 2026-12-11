"""Retail handler boundaries and conservative computed dispatch coverage."""
from pathlib import Path
import hashlib
import json
import struct
import unittest

from shared.tools.xgatel import (
    AtelFormatError, AtelScript, decode_instruction, load_native_metadata,
    reachable_instructions, variable_operands,
)
from shared.tools.xgfield import decompress_lzss

ROOT = Path(__file__).resolve().parents[2]
RETAIL = ROOT / "Xenogears (Disc 2).bin"
BASE = 0x8006FAF0


class NativeAtelMetadataTests(unittest.TestCase):
    @staticmethod
    def script(body):
        header = bytearray(0xC4)
        struct.pack_into("<I", header, 0x80, 1)
        return AtelScript(bytes(header) + body)

    def test_native_movement_and_buffer_modes_keep_following_instruction_boundaries(self):
        basic, extended = load_native_metadata()
        for mode in (0, 1, 2, 0x82):
            body = bytes((0x57, mode)) + bytes(9) + b"\x00"
            decoded, warnings = reachable_instructions(self.script(body), basic, extended)
            self.assertFalse(warnings)
            self.assertEqual(decoded[0].size, 11)
            self.assertEqual(decoded[11].opcode, 0)
        for mode, size in ((0, 7), (1, 7), (2, 3), (3, 3)):
            body = bytes((0xFE, 0xDD, mode)) + bytes(size - 3) + b"\x00"
            decoded, warnings = reachable_instructions(self.script(body), basic, extended)
            self.assertFalse(warnings)
            self.assertEqual(decoded[0].size, size)
            self.assertEqual(decoded[size].opcode, 0)
        decoded, warnings = reachable_instructions(
            self.script(bytes.fromhex("57 8F 00")), basic, extended)
        self.assertFalse(warnings)
        self.assertEqual(decoded[2].opcode, 0)
        for body in (bytes.fromhex("FE DD 04 00 00 00 00"), bytes.fromhex("FE DD 00 01 80")):
            with self.assertRaises(AtelFormatError):
                decode_instruction(self.script(body), 0, basic, extended)

    def test_native_zero_argument_extended_opcode_needs_no_spurious_mode_byte(self):
        basic, extended = load_native_metadata()
        for opcode in (0x53, 0x7F, 0xC3, 0xDA):
            ins = decode_instruction(self.script(bytes((0xFE, opcode))), 0, basic, extended)
            self.assertEqual(ins.size, 2)

    def test_native_visibility_branch_discovers_its_otherwise_hidden_target(self):
        basic, extended = load_native_metadata()
        body = bytes.fromhex("8A 0D 06 00 00 00 35 E6 00 01 00 40 00")
        decoded, warnings = reachable_instructions(self.script(body), basic, extended)
        self.assertFalse(warnings)
        self.assertEqual(decoded[4].opcode, 0)
        self.assertEqual(decoded[6].opcode, 0x35)
        self.assertEqual(variable_operands(decoded[6]), [(1, 0xE6)])

    def test_recovered_variable_operands_distinguish_literals_and_targets(self):
        basic, extended = load_native_metadata()
        cases = (
            ("DE 22 04 0A 00 40", [(1, 0x422)]),
            ("DE E6 00 E8 00 00", [(1, 0xE6), (3, 0xE8)]),
            ("FE BB E6 00", [(2, 0xE6)]),
            ("FE BC E8 00 00", [(2, 0xE8)]),
            ("FE BC E8 00 80", []),
            ("FE 84 08 80 03 00 6A 82 00 80", []),
            ("FE CF E6 00 E8 00", [(2, 0xE6), (4, 0xE8)]),
        )
        for body, expected in cases:
            ins = decode_instruction(self.script(bytes.fromhex(body)), 0, basic, extended)
            self.assertEqual(variable_operands(ins), expected, body)

    def test_native_character_gear_read_has_six_bytes_and_both_typed_operands(self):
        basic, extended = load_native_metadata()
        cases = (
            ("FE C7 03 80 F0 04 00", [(4, 0x04F0)]),
            ("FE C7 C6 03 F0 04 00", [(2, 0x03C6), (4, 0x04F0)]),
            ("FE C7 03 80 C7 03 00", [(4, 0x03C7)]),
        )
        for body, operands in cases:
            decoded, warnings = reachable_instructions(self.script(bytes.fromhex(body)), basic, extended)
            self.assertFalse(warnings)
            self.assertEqual(decoded[0].size, 6)
            self.assertEqual(decoded[6].opcode, 0)
            self.assertEqual(variable_operands(decoded[0]), operands)

    def test_all_computed_dispatch_arms_are_decoded(self):
        basic, extended = load_native_metadata()
        header = bytearray(0xC4)
        struct.pack_into("<I", header, 0x80, 1)
        # All52 arms target distinct routines which the old linear decoder
        # missed after the first JUMP. The final arm owns a persistent write.
        table_end = 3 + 52 * 3
        body = b"\xA6\x04\x04" + b"".join(b"\x01" + struct.pack("<H", table_end + i*7) for i in range(52))
        body += b"".join(b"\x35" + struct.pack("<HH", 0x00E6, i) + b"\x40\x00" for i in range(52))
        decoded, warnings = reachable_instructions(AtelScript(bytes(header) + body), basic, extended)
        self.assertFalse(warnings)
        self.assertEqual(sum(i.opcode == 0x35 for i in decoded.values()), 52)
        self.assertEqual(variable_operands(decoded[table_end + 51*7]), [(1, 0xE6)])


@unittest.skipUnless(RETAIL.is_file(), "Checked USA retailDisc2 required")
class NativeAtelHandlerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from modules.definitive.build import RetailDisc
        cls.disc = RetailDisc(RETAIL, 2)
        packed = cls.disc.read(36)
        cls.decoded = decompress_lzss(packed + bytes(64), int.from_bytes(packed[:4], "little")).data
        cls.metadata = json.loads((ROOT / "shared/data/atel_opcodes.json").read_text())
        assert hashlib.sha256(cls.decoded).hexdigest() == cls.metadata["provenance"]["native_overlay_sha256"]

    def machine(self):
        try:
            import unicorn  # noqa: F401
        except ImportError:
            self.skipTest("Native CPU audit requires optional Unicorn")
        from modules.definitive.cpu_audit import Machine
        m = Machine(self.decoded, BASE)
        m.reg("sp", 0x801FF000)
        m.write(0x800B0078, struct.pack("<I", 0x801A0000))
        m.write(0x800ADC00, struct.pack("<I", 0x801A1000))
        m.reg("ra", 0x801BF000)
        return m

    def test_native_dispatch_and_pc_advance_bind_every_recovered_length(self):
        basic, extended = load_native_metadata()
        for row in self.metadata["native_corrections"]:
            with self.subTest(kind=row["kind"], opcode=row["opcode"]):
                table, info = (0x3E7B0, basic) if row["kind"] == "basic" else (0x3EBB0, extended)
                self.assertEqual(struct.unpack_from("<I", self.decoded, table + row["opcode"]*4)[0], row["handler"])
                start = row["handler"] - BASE
                self.assertEqual(hashlib.sha256(self.decoded[start:start + row["handler_size"]]).hexdigest(), row["handler_sha256"])
                self.assertEqual(info[row["opcode"]].size + (row["kind"] == "extended"), row["encoded_size"])
                self.assertTrue(row["pc_advance"])
                for instruction in row["pc_advance"]:
                    word = struct.unpack_from("<I", self.decoded, instruction["pc"] - BASE)[0]
                    self.assertEqual(word, instruction["word"])
                    self.assertEqual(word >> 26, 9)  # actual ADDIU instruction
                    self.assertEqual(word & 0xFFFF, info[row["opcode"]].size)
                for instruction in row.get("dynamic_pc_advance", ()):
                    word = struct.unpack_from("<I", self.decoded, instruction["pc"] - BASE)[0]
                    self.assertEqual(word, instruction["word"])
                    self.assertEqual(word >> 26, 9)
                    self.assertEqual((word & 0xFFFF) + 1, instruction["encoded_size"])

    def test_original_recovery_ignas_and_private_story_fields_decode_without_gaps(self):
        from shared.tools.xgfield import parse_field
        basic, extended = load_native_metadata()
        expected = {198: 1269, 273: 3117, 612: 719, 614: 586, 615: 650,
                    616: 840, 617: 2465, 618: 2876, 673: 536}
        for field, count in expected.items():
            with self.subTest(field=field):
                raw = parse_field(self.disc.read(606 + 2*field)).parts[5].data
                decoded, warnings = reachable_instructions(AtelScript(raw), basic, extended)
                self.assertFalse(warnings)
                self.assertEqual(len(decoded), count)
                # Conditional8A reaches the original wake-up continuation;
                # FE84 retains the complete original battle-return operands.
                if field == 616:
                    self.assertIn(0x49A, decoded)
                    self.assertIn(0x4E4, decoded)
                if field == 198:
                    self.assertEqual(decoded[0x141].raw, bytes.fromhex("FE84088003806A820080"))

    def test_native_recovered_dispatch_and_handlers_match_both_retail_discs(self):
        from modules.definitive.build import RetailDisc
        first = ROOT / "Xenogears (Disc 1).bin"
        if not first.is_file():
            self.skipTest("Checked USA retailDisc1 required")
        packed = RetailDisc(first, 1).read(36)
        other = decompress_lzss(packed + bytes(64), int.from_bytes(packed[:4], "little")).data
        for row in self.metadata["native_corrections"]:
            table = 0x3E7B0 if row["kind"] == "basic" else 0x3EBB0
            self.assertEqual(struct.unpack_from("<I", other, table + row["opcode"]*4)[0], row["handler"])
            start = row["handler"] - BASE
            self.assertEqual(hashlib.sha256(other[start:start + row["handler_size"]]).hexdigest(),
                             row["handler_sha256"])

    def test_native_FEC7_literal_character_read_preserves_records_and_handles_odd_alias(self):
        from modules.definitive.build import RetailDisc
        from modules.definitive.cpu_audit import Machine
        for disc in (1, 2):
            source = RetailDisc(ROOT / f"Xenogears (Disc {disc}).bin", disc)
            packed = source.read(36)
            code = decompress_lzss(packed + bytes(64), int.from_bytes(packed[:4], "little")).data
            for gear in (4, 12, 255):
                for destination in (0x04F0, 0x03C6, 0x03C7):
                    kernel = bytearray((i * 17 + 13) & 255 for i in range(0x2358))
                    kernel[0x26C + 3 * 0xA4 + 0xA0] = gear
                    variables = bytes((i * 29 + 7) & 255 for i in range(0x800))
                    m = Machine(code, BASE)
                    for address, value in ((0x8005A39C, 0x80110000), (0x800B0078, 0x801A0000), (0x800ADC00, 0x801A1000)):
                        m.write(address, struct.pack("<I", value))
                    m.write(0x80110000, kernel)
                    m.write(0x800C3A68, variables)
                    m.write(0x801A1000, bytes.fromhex("FE C7 03 80") + struct.pack("<H", destination))
                    m.write(0x801A00CC, struct.pack("<H", 1))
                    m.reg("sp", 0x801FF000)
                    m.reg("ra", 0x801BF000)
                    m.run(0x800882B8, 0x801BF000, max_instructions=2500)
                    self.assertEqual(m.read(0x80110000, len(kernel)), kernel)
                    expected = bytearray(variables)
                    struct.pack_into("<H", expected, destination & ~1, gear)
                    self.assertEqual(m.read(0x800C3A68, len(variables)), expected)
                    self.assertEqual(m.read(0x801A00CC, 2), struct.pack("<H", 6))

    def test_native_recovered_handler_advances_and_battle_wait_retry(self):
        cases = (
            (0x80090300, "AB", 0, 1),
            (0x8009D6D8, "DE22040A0040", 0, 6),
            (0x8008FF04, "6200", 0, 2),
            (0x8008752C, "FED20080", 1, 3),
            (0x80093790, "FEDA", 1, 1),
            (0x8009E014, "FEC3", 1, 1),
            (0x8008F394, "FE8D0380", 1, 3),
            (0x80087148, "FEDE008000C0", 1, 5),
        )
        for address, body, initial, advance in cases:
            m = self.machine()
            m.write(0x8005A39C, struct.pack("<I", 0x80100000))
            m.write(0x800AFB10, struct.pack("<I", 0x80180000))
            m.write(0x8018004C, struct.pack("<I", 0x801A0000))
            m.write(0x801A1000, bytes.fromhex(body))
            m.write(0x801A00CC, struct.pack("<H", initial))
            m.run(address, 0x801BF000, max_instructions=4000)
            self.assertEqual(m.read(0x801A00CC, 2), struct.pack("<H", initial + advance))
        for busy, expected in ((0, 2), (1, 0)):
            m = self.machine()
            m.write(0x800ADB88, struct.pack("<I", busy))
            m.write(0x801A1000, bytes.fromhex("FE7F"))
            m.write(0x801A00CC, struct.pack("<H", 1))
            m.run(0x8008A244, 0x801BF000)
            self.assertEqual(m.read(0x801A00CC, 2), struct.pack("<H", expected))

    def test_native_visibility_branch_after_projection_selects_actual_destination(self):
        # Run the real branch/operand consumer after the separate projection
        # helper; this does not pretend Unicorn models the PS1 GTE or GPU.
        for x, y, expected in ((160, 112, 4), (0, 112, 0x123), (160, 0, 0x123)):
            m = self.machine()
            m.write(0x801A1000, bytes.fromhex("8A0D2301"))
            m.write(0x801A00CC, bytes(2))
            m.write(0x801FF010, struct.pack("<ii", x, y))
            m.write(0x801FF018, struct.pack("<I", 0x801BF000))
            m.run(0x80095C14, 0x801BF000)
            self.assertEqual(m.read(0x801A00CC, 2), struct.pack("<H", expected))

    def test_native_indexed_jump_selects_all_52_three_byte_arms(self):
        m = self.machine()
        for selector in range(52):
            m.write(0x801A1000, b"\xA6" + struct.pack("<H", 0x8000 | selector))
            m.write(0x801A00CC, bytes(2))
            m.reg("ra", 0x801BF000)
            m.run(0x80097410, 0x801BF000)
            self.assertEqual(struct.unpack("<H", m.read(0x801A00CC, 2))[0], 3 + 3*selector)

    def test_native_member_menu_zero_selects_physical_entrance_without_record_reset(self):
        m = self.machine()
        # Exact native FE56 consumes immediate0, rather than a Mahanon local1.
        # Its writes choose the subsequent field reload; they do not reseed
        # the live roster, stats, inventory, Gear equipment or story bank.
        original = bytes((i*29 + 7) & 255 for i in range(0x2400))
        kernel = 0x80100000
        m.write(kernel, original)
        m.write(0x8005A39C, struct.pack("<I", kernel))
        m.write(0x800C3A68, bytes.fromhex("1901A55A"))
        m.write(0x801A1000, bytes.fromhex("FE 56 00 80"))
        m.write(0x801A00CC, struct.pack("<H", 1))
        m.run(0x80093930, 0x801BF000)
        expected = bytearray(original)
        for offset in (0x1932, 0x2320):
            expected[offset:offset + 2] = bytes(2)
        self.assertEqual(m.read(kernel, len(original)), bytes(expected))
        self.assertEqual(m.read(0x800C3A68, 4), bytes.fromhex("19010000"))
        self.assertEqual(m.read(0x801A00CC, 2), struct.pack("<H", 4))

    def test_native_portrait_zero_is_fei_character_not_field_director_zero(self):
        m = self.machine()
        m.write(0x801A1000, bytes.fromhex("FE 0D 00 80"))
        m.write(0x801A00CC, struct.pack("<H", 1))
        m.write(0x801A0080, b"\xFF")
        m.run(0x8008CF9C, 0x801BF000)
        # Real handler calls character resolver8008CF3C. Ordinary0 is returned
        # directly; onlyFD/FE/FF resolve current party-slot selectors.
        self.assertEqual(m.read(0x801A0080, 1), b"\0")
        self.assertEqual(m.read(0x801A00CC, 2), struct.pack("<H", 4))

    def test_native_falling_camera_actor_assignment_is_distinct_from_player_and_portrait(self):
        m = self.machine()
        m.write(0x800B226C, struct.pack("<I", 4))
        for actor in (17, 4):
            m.write(0x801A1000, bytes((0xFE, 0xAA, actor)))
            m.write(0x801A00CC, struct.pack("<H", 1))
            m.reg("ra", 0x801BF000)
            m.run(0x8008DB2C, 0x801BF000)
            self.assertEqual(m.read(0x800B233E, 2), struct.pack("<H", actor))
            self.assertEqual(m.read(0x800B226C, 4), struct.pack("<I", 4))
            self.assertEqual(m.read(0x801A00CC, 2), struct.pack("<H", 3))

    def test_native_field_initialization_clears_fall_callbacks_before_resume_scripts(self):
        # Actual field and scene initialization reset these flags/pointers.
        # A LANDED return never starts FE43, so inserting FE44's unrelated
        # callback-update loop into ordinary resumed movement is unnecessary.
        instructions = {
            0x80070738: 0xA02021CE, 0x80070788: 0xA02021CC,
            0x80070790: 0xA02021CF, 0x800774F0: 0xAC202368,
            0x800774F8: 0xAC202364, 0x80077500: 0xAC202360,
        }
        for pc, word in instructions.items():
            self.assertEqual(struct.unpack_from("<I", self.decoded, pc - BASE)[0], word)


if __name__ == "__main__":
    unittest.main()
