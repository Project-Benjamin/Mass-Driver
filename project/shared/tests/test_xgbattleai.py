from __future__ import annotations

import struct
import unittest

from shared.tools.xgbattleai import (
    ACTIONS,
    BYTE_STAT_OFFSETS,
    CONDITIONS,
    DEFINITION_COUNT,
    DEFINITION_SIZE,
    DEFINITION_TABLE_OFFSET,
    RULE_END_WORD,
    SCRIPT_END_WORD,
    WORD_STAT_OFFSETS,
    BattleAiFormatError,
    build_block,
    decode_instruction,
    disassemble_stats_file,
    encode,
    encode_imm,
    parse_ai_block,
    parse_stats_file,
    reachable,
    skip_target,
    stats_canonical_id,
    validate_block,
)
from shared.tools.xgdialog import PLAIN_ENCODE

ALWAYS = encode(0x80)
STOP = RULE_END_WORD


def _attack_rule(condition: bytes, ability: int) -> list[bytes]:
    """A retail-shaped rule: target a Gear pilot, queue ability, commit, stop."""

    return [
        condition,
        encode(0x4A, 1, 0),           # W[1] = random Gear pilot
        encode(0x52, 6, 1),           # queue.cur[6..7] = W[1]
        encode(0x01, 1, ability),     # queue.cur[1] = ability
        encode(0x01, 0, 1),           # queue.cur[0] = 1, commit
        STOP,
    ]


def _stats_file(block: bytes, name: str) -> bytes:
    """Build a minimal stats/AI file: one AI block, then a name table."""

    ai_offset = DEFINITION_TABLE_OFFSET + DEFINITION_COUNT * DEFINITION_SIZE
    names_offset = ai_offset + len(block)
    encoded = bytes(PLAIN_ENCODE[character] for character in name) + b"\x00"
    name_table = bytes(6) + struct.pack("<8H", *([22] * DEFINITION_COUNT)) + encoded
    header = struct.pack("<8H", *([ai_offset] * DEFINITION_COUNT))
    header += bytes(0x30 - len(header)) + struct.pack("<H", names_offset)
    definitions = bytearray(DEFINITION_COUNT * DEFINITION_SIZE)
    struct.pack_into("<II", definitions, 0x104, 36000, 36000)  # Gear HP
    return header + bytes(definitions) + block + name_table


class InstructionTests(unittest.TestCase):
    def test_kinds_and_operands(self) -> None:
        condition = decode_instruction(bytes.fromhex("82 03 34 12"))
        self.assertEqual(condition.kind, "condition")
        self.assertEqual((condition.a, condition.imm), (3, 0x1234))
        self.assertEqual(condition.text(), "if W[3] == 0x1234")
        self.assertEqual(decode_instruction(RULE_END_WORD).kind, "rule_end")
        self.assertEqual(decode_instruction(SCRIPT_END_WORD).kind, "end")
        self.assertEqual(decode_instruction(bytes.fromhex("A0 00 00 00")).kind, "invalid")
        self.assertEqual(decode_instruction(bytes.fromhex("00 00 00 00")).kind, "invalid")

    def test_commit_and_arithmetic_text(self) -> None:
        self.assertIn("COMMIT", decode_instruction(encode(0x01, 0, 1)).text())
        self.assertNotIn("COMMIT", decode_instruction(encode(0x01, 2, 0x1D)).text())
        self.assertEqual(decode_instruction(encode(0x08, 1, 2)).text(), "B[1] = min(B[1] + 2, 255)")
        self.assertEqual(decode_instruction(encode(0x1D, 1, 2, 3)).text(), "B[3] = B[1] & B[2]")
        self.assertEqual(decode_instruction(encode(0x3E, 0, 0xFF)).text(), "B[0] = random(0..255)")

    def test_fallback_actions_use_raw_queue(self) -> None:
        self.assertEqual(decode_instruction(encode(0x77)).kind, "action")
        self.assertIn("queue raw", decode_instruction(encode(0x77)).text())

    def test_tables_cover_every_dispatch_entry(self) -> None:
        self.assertEqual(set(ACTIONS), set(range(0x01, 0x75)))
        self.assertEqual(set(CONDITIONS), set(range(0x80, 0x9C)))
        self.assertEqual(len(BYTE_STAT_OFFSETS), 0x18)
        self.assertEqual(len(WORD_STAT_OFFSETS), 0x18)

    def test_encode_rejects_out_of_range(self) -> None:
        with self.assertRaises(BattleAiFormatError):
            encode(0x100)
        with self.assertRaises(BattleAiFormatError):
            encode_imm(0x05, 0, 0x10000)
        self.assertEqual(encode_imm(0x05, 2, 0xBEEF), bytes.fromhex("05 02 EF BE"))


class BlockTests(unittest.TestCase):
    def _block(self) -> bytes:
        turn = _attack_rule(encode(0x81, 0, 0), 0x33) + _attack_rule(ALWAYS, 0x34)
        reaction = [ALWAYS, encode(0x62), STOP]
        return build_block([turn, None, reaction])

    def test_build_parse_round_trip(self) -> None:
        raw = self._block()
        block = parse_ai_block(raw)
        self.assertEqual(block.sections, (8, None, 8 + 4 * 12, None))
        self.assertEqual(block.to_bytes(), raw)
        self.assertEqual(block.instructions[-1].raw, SCRIPT_END_WORD)
        self.assertEqual(len(block.rules(0)), 2)
        self.assertEqual(len(block.rules(2)), 1)
        self.assertEqual(validate_block(block), [])

    def test_skip_passes_chain_and_stop_words(self) -> None:
        raw = build_block([[
            encode(0x81, 0, 1), encode(0x85, 1, 2), encode(0x04, 0, 0), STOP,
            ALWAYS, encode(0x04, 1, 1), STOP,
        ]])
        block = parse_ai_block(raw)
        # A false first test skips the AND partner, the action and FD.
        self.assertEqual(skip_target(block, 0), 4)
        self.assertIsNone(skip_target(block, 4))

    def test_validator_flags_escaping_skip(self) -> None:
        unsafe = parse_ai_block(build_block([_attack_rule(encode(0x81, 0, 0), 0x33)]))
        self.assertTrue(any("skip past END" in w for w in validate_block(unsafe)))
        _, escapes = reachable(unsafe, 0)
        self.assertTrue(escapes)

    def test_or_chain_with_always_member_cannot_fail(self) -> None:
        raw = build_block([[encode(0x99), encode(0x81, 0, 1), ALWAYS, encode(0x04, 0, 0), STOP]])
        self.assertEqual(validate_block(parse_ai_block(raw)), [])

    def test_dead_code_is_not_reachable(self) -> None:
        raw = build_block([[ALWAYS, encode(0x04, 0, 0), STOP, encode(0x81, 0, 1), STOP]])
        block = parse_ai_block(raw)
        live, escapes = reachable(block, 0)
        self.assertEqual(live, {0, 1, 2})
        self.assertFalse(escapes)

    def test_parse_errors(self) -> None:
        with self.assertRaises(BattleAiFormatError):
            parse_ai_block(struct.pack("<4H", 0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF) + SCRIPT_END_WORD)
        with self.assertRaises(BattleAiFormatError):
            parse_ai_block(struct.pack("<4H", 0, 0, 0xBB, 0) + SCRIPT_END_WORD)
        with self.assertRaises(BattleAiFormatError):
            parse_ai_block(struct.pack("<4H", 8, 0xFFFF, 0xFFFF, 0xFFFF) + ALWAYS + STOP)


class StatsFileTests(unittest.TestCase):
    def test_parses_names_definitions_and_blocks(self) -> None:
        block = build_block([_attack_rule(ALWAYS, 0x33)])
        stats = parse_stats_file(_stats_file(block, "Guardian"))
        self.assertEqual(stats.name(0), "Guardian")
        self.assertEqual(struct.unpack_from("<I", stats.definition(0), 0x104)[0], 36000)
        self.assertEqual(stats.ai_block(0).to_bytes(), block)
        listing = "\n".join(disassemble_stats_file(stats, [0, 1]))
        self.assertIn("definition 0 'Guardian'", listing)
        self.assertIn("(same block as definition 0)", listing)

    def test_rejects_short_file(self) -> None:
        with self.assertRaises(BattleAiFormatError):
            parse_stats_file(bytes(64))

    def test_canonical_ids(self) -> None:
        self.assertEqual(stats_canonical_id(0x41), 2748)
        self.assertEqual(stats_canonical_id(0x41, disc=1), 2753)
        with self.assertRaises(BattleAiFormatError):
            stats_canonical_id(76)


if __name__ == "__main__":
    unittest.main()
