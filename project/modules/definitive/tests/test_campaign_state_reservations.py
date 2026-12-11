"""Audit persistent reservations against the actual retail packed-flag format.

FE0A, FE0B and FB decode a packed operand as byte_address=encoded>>4,
bit=encoded&15. The real getVariable/setVar then alias odd byte addresses
with the preceding even address. CPU tests exercise unmodified retail code;
they do not establish complete emulator, scene or memory-card acceptance.
"""
from pathlib import Path
import re
import struct
import unittest

from modules.definitive.build import RetailDisc
from shared.tools.xgfield import parse_field, decompress_lzss
from shared.tools.xgscript import AtelScript


ROOT = Path(__file__).resolve().parents[3]
RETAIL = [ROOT / f"Xenogears (Disc {disc}).bin" for disc in (1, 2)]
# Campaign: Merkava03D0..D4, Mahanon03D6, Nisan03D8, Soylent03DA..E6,
# and MD03E8..FE. Odd encoded byte addresses alias these same words.
RESERVED = frozenset(range(0x03D0, 0x0400, 2))
OVERLAY_SHA256 = "38a1ce829a6f094c505f67143d6ace2d328418c65425a7383991179467e1fdfc"
BASE = 0x8006FAF0
VARS = 0x800C3A68


@unittest.skipUnless(all(path.is_file() for path in RETAIL), "Both checked USA retail discs are required")
class CampaignStateReservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.discs = [RetailDisc(path, disc) for disc, path in enumerate(RETAIL, start=1)]

    def test_both_initial_states_leave_all_reserved_words_zero(self):
        for disc in self.discs:
            state = disc.read(2595)
            for operand in RESERVED:
                with self.subTest(disc=disc.disc, operand=f"{operand:04X}"):
                    self.assertEqual(state[0x1930 + operand:0x1932 + operand], b"\0\0")

    def test_full_packed_scan_includes_odd_aliases_and_rejects_known_character_bytes(self):
        branches = [(2, 0x29F0, 0x3D2, 0x3D29), (133, 0xBE9, 0x3D0, 0x3D0B),
                    (197, 0xDE4, 0x3D0, 0x3D0D), (321, 0x5BAE, 0x3D4, 0x3D5B),
                    (527, 0x3E4, 0x3D0, 0x3D03), (534, 0xE4, 0x3D0, 0x3D00)]
        expected = {1: sorted(branches + [(124, pc, 0x03F0, 0x3F19) for pc in (0x249, 0x274, 0x29C, 0x2C7)]),
                    2: [branches[3]]}
        for disc in self.discs:
            candidates = []
            field_count = 0
            for field in range(730):
                try:
                    script = AtelScript(parse_field(disc.read(606 + 2 * field)).parts[5].data)
                except Exception:
                    continue
                field_count += 1
                code = script.bytecode
                for match in re.finditer(rb"\xFE[\x0A\x0B]|\xFB", code):
                    pc, width = match.start(), len(match[0])
                    if pc + width + 2 > len(code):
                        continue
                    encoded = struct.unpack_from("<H", code, pc + width)[0]
                    operand = (encoded >> 4) & ~1
                    if operand in RESERVED:
                        candidates.append((field, pc, operand, encoded))
                        if field == 124:
                            # DELETE_ENTITY29 FB, followed by POSITION19.
                            # FB is the character selector, not an opcode.
                            self.assertEqual(code[pc - 1:pc + 7], bytes.fromhex("29 FB 19 3F 02 84 00 C0"))
                        else:
                            # FB is the low byte of a complete eight-byte
                            # JUMP_IF destination.3D is the following DEC,
                            # not the high byte of a packed flag operand.
                            self.assertEqual(code[pc - 6], 2)
                            self.assertEqual(code[pc + 2], 0x3D)
                            from shared.tools.xgatel import AtelScript as AuditScript, decode_instruction, load_native_metadata
                            owner = decode_instruction(AuditScript(script.to_bytes() if hasattr(script, "to_bytes") else script.data), pc - 6, *load_native_metadata())
                            self.assertEqual(owner.size, 8)
                            self.assertEqual(owner.raw[6], 0xFB)
            self.assertEqual(field_count, 730 if disc.disc == 1 else 205)
            self.assertEqual(candidates, expected[disc.disc])

    def test_unmodified_native_set_clear_and_read_confirm_packing_and_aliases(self):
        try:
            from modules.definitive.cpu_audit import Machine
            import unicorn  # noqa: F401
        except ImportError:
            self.skipTest("Native CPU audit requires optional Unicorn")
        packed = self.discs[1].read(36)
        decoded = decompress_lzss(packed + bytes(64), int.from_bytes(packed[:4], "little")).data
        import hashlib
        self.assertEqual(hashlib.sha256(decoded).hexdigest(), OVERLAY_SHA256)
        set_pc, clear_pc, read_pc = 0x8008D684, 0x8008D700, 0x8008D780
        self.assertEqual(struct.unpack_from("<I", decoded, 0x3EBB0 + 0x0A * 4)[0], set_pc)
        self.assertEqual(struct.unpack_from("<I", decoded, 0x3EBB0 + 0x0B * 4)[0], clear_pc)
        self.assertEqual(struct.unpack_from("<I", decoded, 0x3E7B0 + 0xFB * 4)[0], read_pc)
        machine = Machine(decoded, BASE)
        machine.reg("sp", 0x801FF000)
        machine.write(0x800B0078, struct.pack("<I", 0x801A0000))
        machine.write(0x800ADC00, struct.pack("<I", 0x801A1000))
        machine.write(0x800ADBF8, struct.pack("<I", 0x801A2000))
        machine.write(0x801A2000, bytes(128))
        initial = bytearray((index * 37 + 11) & 255 for index in range(0x800))
        for operand in sorted(RESERVED):
            for odd_alias in (0, 1):
                for bit in (0, 7, 15):
                    encoded = ((operand + odd_alias) << 4) | bit
                    self.assertEqual((encoded >> 4) & ~1, operand)
                    for opcode, entry in ((0x0A, set_pc), (0x0B, clear_pc)):
                        with self.subTest(operand=f"{operand:04X}", alias=odd_alias, bit=bit, opcode=opcode):
                            before = initial.copy()
                            struct.pack_into("<H", before, operand, 0xA55A)
                            expected = before.copy()
                            value = (0xA55A | (1 << bit)) if opcode == 0x0A else (0xA55A & ~(1 << bit))
                            struct.pack_into("<H", expected, operand, value)
                            machine.write(VARS, before)
                            machine.write(0x801A1000, bytes((0xFE, opcode)) + struct.pack("<H", encoded))
                            machine.write(0x801A00CC, struct.pack("<H", 1))
                            machine.reg("ra", 0x801BF000)
                            machine.run(entry, 0x801BF000)
                            self.assertEqual(machine.read(VARS, 0x800), bytes(expected))
                            self.assertEqual(machine.read(0x801A00CC, 2), struct.pack("<H", 4))
                    for is_set in (False, True):
                        with self.subTest(operand=f"{operand:04X}", alias=odd_alias, bit=bit, read=is_set):
                            before = initial.copy()
                            struct.pack_into("<H", before, operand, (1 << bit) if is_set else 0)
                            machine.write(VARS, before)
                            machine.write(0x801A1000, b"\xFB" + struct.pack("<HH", encoded, 0x1234))
                            machine.write(0x801A00CC, bytes(2))
                            machine.reg("ra", 0x801BF000)
                            machine.run(read_pc, 0x801BF000)
                            self.assertEqual(machine.read(VARS, 0x800), bytes(before))
                            self.assertEqual(machine.read(0x801A00CC, 2), struct.pack("<H", 5 if is_set else 0x1234))


if __name__ == "__main__":
    unittest.main()
