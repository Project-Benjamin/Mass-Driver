#!/usr/bin/env python3
"""Decode, disassemble, and encode Xenogears enemy battle-AI scripts.

Every enemy resource set has a stats/AI file (Disc 2 canonical ``2618 + 2 *
set``, Disc 1 ``2623 + 2 * set``).  Its first eight halfwords point at one AI
block per definition.  The interpreter lives in battle overlay 38; the
addresses below are the overlay's load addresses (base ``0x8006FAF0``) and
were read from the retail MIPS, not inferred from data.  See
``docs/research/xenogears-enemy-ai-format.md`` for the full write-up and for
the evidence behind each opcode.

Runtime model (overlay 38):

* The loader resolves a block's four section offsets into pointers at
  ``0x800D3400 + enemy * 0x40`` (+0, +4, +8, +0xC).
* Each enemy also owns variables in that 0x40-byte block: four u32 ``L[0..3]``
  at +0x10, eight u16 ``W[0..7]`` at +0x20 and sixteen u8 ``B[0..15]`` at
  +0x30.  ``B`` overlaps nothing; ``W[7]`` and ``B[9..14]`` are written by the
  engine before reaction scripts run.
* A runner walks 4-byte instructions ``[opcode][a][b][c]``.  Opcodes
  0x80-0x9B are conditions (``0x8007F8C0``); a false condition skips forward
  to the next opcode in 0x80-0xEF (``0x80079948``), which steps over any
  ``FD``/``FF`` words on the way.  Opcodes 0x01-0x74 are actions
  (``0x8007EF6C``).  ``FD`` stops the runner, so a rule is
  ``conditions, actions, FD`` and the first rule whose conditions hold wins.
  ``FF FF FF FF`` closes the block.  Because a failed final condition would
  skip past ``FF`` into the next block, retail sections end with an
  unconditional ``80`` rule.
* Actions build a command queue at ``0x800D2E5C``: 32 entries of 8 bytes.
  ``01 f v c`` writes field ``f`` of the current entry and commits it when
  ``f`` is 0.
"""

from __future__ import annotations

import argparse
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Iterable, Sequence

if __package__ in {None, ""}:
    _ROOT = Path(__file__).resolve().parents[2]
    if str(_ROOT) not in sys.path:
        sys.path.insert(0, str(_ROOT))


class BattleAiFormatError(ValueError):
    """The bytes do not form a valid enemy stats/AI file or AI block."""


DEFINITION_COUNT: Final = 8
AI_OFFSET_TABLE_OFFSET: Final = 0x00
NAME_TABLE_POINTER_OFFSET: Final = 0x30
DEFINITION_TABLE_OFFSET: Final = 0x32
DEFINITION_SIZE: Final = 0x170
SECTION_COUNT: Final = 4
BLOCK_HEADER_SIZE: Final = 8
INSTRUCTION_SIZE: Final = 4
NO_SECTION: Final = 0xFFFF

RULE_END: Final = 0xFD
SCRIPT_END: Final = 0xFF
RULE_END_WORD: Final = b"\xFD\xFF\xFF\xFF"
SCRIPT_END_WORD: Final = b"\xFF\xFF\xFF\xFF"
FIRST_ACTION: Final = 0x01
LAST_ACTION: Final = 0x74
FIRST_CONDITION: Final = 0x80
LAST_CONDITION: Final = 0x9B

DISC2_FIRST_STATS_CANONICAL: Final = 2618
DISC1_FIRST_STATS_CANONICAL: Final = 2623
ENEMY_SET_COUNT: Final = 76

SECTION_ROLES: Final = (
    "turn",            # 0x800799C8, called by the battle turn handler 0x80071CA8
    "unused",          # pointer stored at +4, no runner found in overlay 38
    "reaction",        # 0x80079AB0, gated by 0x800C3D18[enemy*4]; see docs
    "batch",           # 0x80079C24, enemies flagged by mask 0x800D2C94
)

# Battle-record offsets reached through stat accessors 0x80079ED8 (byte) and
# 0x8007A280 (halfword).  Battle records are 0x170 bytes at 0x800CCCE8 + slot
# * 0x170; an enemy's record is a byte-for-byte copy of its definition record
# (file offset 0x32 + definition * 0x170).
BYTE_STAT_OFFSETS: Final = (
    0x004, 0x056, 0x0E0, 0x0E3, 0x058, 0x059, 0x05A, 0x02D,
    0x05D, 0x05B, 0x05C, 0x05E, 0x05F, 0x060, 0x061, 0x064,
    0x065, 0x066, 0x067, 0x13C, 0x0B6, 0x140, 0x141, 0x142,
)
WORD_STAT_OFFSETS: Final = (
    0x04E, 0x04C, 0x07C, 0x07E, 0x080, 0x082, 0x084, 0x086,
    0x088, 0x08A, 0x08C, 0x08E, 0x110, 0x114, 0x116, 0x120,
    0x122, 0x124, 0x126, 0x128, 0x12A, 0x034, 0x036, 0x038,
)
GEAR_HP_CURRENT_OFFSET: Final = 0x104
GEAR_HP_MAX_OFFSET: Final = 0x108
ON_FOOT_HP_CURRENT_OFFSET: Final = 0x04C
ON_FOOT_HP_MAX_OFFSET: Final = 0x04E


# ---------------------------------------------------------------------------
# Opcode table.  Placeholders: {a} {b} {c} are bytes 1-3, {imm} is b | c << 8,
# {ab} is a | b << 8.  Confidence: "confirmed" means the handler was read and
# its effect is fully described; "partial" means the effect on AI state is
# known but an engine table it reads or writes is not yet named.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OpcodeInfo:
    mnemonic: str
    text: str
    confidence: str = "confirmed"


_ARITH_EXPRESSIONS: Final = {
    "add": "min({x} + {y}, {max})",
    "sub": "max({x} - {y}, 0)",
    "mul": "min({x} * {y}, {max})",
    "div": "{x} / {y}",
    "mod": "{x} % {y}",
    "and": "{x} & {y}",
    "or": "{x} | {y}",
    "xor": "{x} ^ {y}",
}


def _arith(name: str, target: str, x: str, y: str, maximum: str) -> str:
    # Operand strings keep their {a}/{b} placeholders; format() leaves values alone.
    return f"{target} = " + _ARITH_EXPRESSIONS[name].format(x=x, y=y, max=maximum)


_ARITH_NAMES: Final = ("add", "sub", "mul", "div", "mod", "and", "or", "xor")


def _build_actions() -> dict[int, OpcodeInfo]:
    table: dict[int, OpcodeInfo] = {
        0x01: OpcodeInfo("queue_set", "queue.cur[{a}] = 0x{b:02X}; byte_800C2048 = 0x{c:02X}"),
        0x02: OpcodeInfo("queue_set_b", "queue.cur[{a}] = B[{b}]"),
        0x03: OpcodeInfo("queue_copy", "queue[{b}] = queue[{a}] (8 bytes)"),
        0x04: OpcodeInfo("set_b", "B[{a}] = {b}"),
        0x05: OpcodeInfo("set_w", "W[{a}] = 0x{imm:04X}"),
        0x06: OpcodeInfo("set_l", "L[{a}] = 0x{imm:04X} << 4"),
        0x07: OpcodeInfo("set_global", "G[{a}] = {b}   (u16 table 0x8005A3A0)"),
    }
    for index, name in enumerate(_ARITH_NAMES):
        table[0x08 + index] = OpcodeInfo(
            f"{name}_b_imm", _arith(name, "B[{a}]", "B[{a}]", "{b}", "255"))
        table[0x10 + index] = OpcodeInfo(
            f"{name}_w_imm", _arith(name, "W[{a}]", "W[{a}]", "0x{imm:04X}", "0xFFFF"))
        table[0x18 + index] = OpcodeInfo(
            f"{name}_b_var", _arith(name, "B[{c}]", "B[{a}]", "B[{b}]", "255"))
        table[0x20 + index] = OpcodeInfo(
            f"{name}_w_var", _arith(name, "W[{c}]", "W[{a}]", "W[{b}]", "0xFFFF"))
    table.update({
        0x28: OpcodeInfo("self_byte_stat_set", "self.byte_stat[{a}] = {b}"),
        0x29: OpcodeInfo("self_word_stat_set", "self.word_stat[{a}] = 0x{imm:04X}"),
        0x2A: OpcodeInfo("byte_stat_get", "B[{a}] = slot(W[{c}]).byte_stat[{b}]"),
        0x2B: OpcodeInfo("byte_stat_put", "slot(W[{c}]).byte_stat[{b}] = B[{a}]   (party slot refused: command 0x20 written to queue entry 0)"),
        0x2C: OpcodeInfo("word_stat_get", "W[{a}] = slot(W[{c}]).word_stat[{b}]"),
        0x2D: OpcodeInfo("word_stat_put", "slot(W[{c}]).word_stat[{b}] = W[{a}]   (party slot refused: command 0x20 written to queue entry 0)"),
        0x2E: OpcodeInfo("long_get", "L[{a}] = {b}==1 ? slot(W[{c}]).gear_hp : {b}==2 ? u32[0x8006EF58] : unchanged"),
        0x2F: OpcodeInfo("gear_hp_put", "slot(W[{c}]).{b}==0 ? gear_hp_max : gear_hp = L[{a}]   (party slot refused: command 0x20 written to queue entry 0)"),
        0x30: OpcodeInfo("w_from_global", "W[{a}] = G[{b}]"),
        0x31: OpcodeInfo("global_from_w", "G[{b}] = W[{a}]"),
        0x32: OpcodeInfo("copy_b", "B[{b}] = B[{a}]"),
        0x33: OpcodeInfo("copy_w", "W[{b}] = W[{a}]"),
        0x34: OpcodeInfo("copy_l", "L[{b}] = L[{a}]"),
        0x35: OpcodeInfo("w_from_b", "W[{b}] = B[{a}]"),
        0x36: OpcodeInfo("l_from_w", "L[{b}] = W[{a}]"),
        0x37: OpcodeInfo("clear_b", "B[0..15] = 0"),
        0x38: OpcodeInfo("clear_w", "W[0..7] = 0"),
        0x39: OpcodeInfo("self_rec_14c", "self.record[0x14C] (u32) = 0x{ab:04X}", "partial"),
        0x3A: OpcodeInfo("self_rec_156", "self.record[0x156] (u16) = 0x{ab:04X}", "partial"),
        0x3B: OpcodeInfo("self_rec_odd", "self.record[0x155]={a} [0x153]={b} [0x151]={c}", "partial"),
        0x3C: OpcodeInfo("self_rec_even", "self.record[0x154]={a} [0x152]={b} [0x150]={c}", "partial"),
        0x3D: OpcodeInfo("queue_set_pair", "queue.cur[{a}] = 0x{b:02X}; queue.cur[{a}+1] = 0x{c:02X}"),
        0x3E: OpcodeInfo("rand_b", "B[{a}] = random(0..{b})"),
        0x3F: OpcodeInfo("rand_w", "W[{a}] = random(0..0x{imm:04X})"),
        0x40: OpcodeInfo("pick_party_foot", "W[{a}] = random on-foot party member, filter {b} (0 if none)"),
        0x41: OpcodeInfo("pick_party_foot_same_zone", "W[{a}] = random on-foot party member in own zone, filter {b}"),
        0x42: OpcodeInfo("pick_ally_foot_same_zone", "W[{a}] = random enemy-side slot (3-10) on foot in own zone, filter {b}"),
        0x43: OpcodeInfo("pick_party_foot_other_zone", "W[{a}] = random on-foot party member outside own zone, filter {b}"),
        0x44: OpcodeInfo("pick_ally_foot_other_zone", "W[{a}] = random enemy-side slot on foot outside own zone, filter {b}"),
        0x45: OpcodeInfo("pick_party_min_2e06", "W[{a}] = party member with lowest i16[0x800D2E06+slot*2], filter {b}", "partial"),
        0x46: OpcodeInfo("pick_ally_min_2e06", "W[{a}] = other enemy with lowest i16[0x800D2E06+slot*2], filter {b}", "partial"),
        0x47: OpcodeInfo("pick_party_lowest_hp", "W[{a}] = party member with lowest record+0x4C (on-foot HP), filter {b}"),
        0x48: OpcodeInfo("pick_ally_lowest_hp", "W[{a}] = other enemy with lowest record+0x4C, filter {b}", "partial"),
        0x49: OpcodeInfo("pick_party_gear_same_zone", "W[{a}] = random Gear-piloting party member in own zone, filter {b}"),
        0x4A: OpcodeInfo("pick_party_gear", "W[{a}] = random Gear-piloting party member, filter {b} (0 if none)"),
        0x4B: OpcodeInfo("pick_ally_variant_4b", "W[{a}] = random enemy-side slot (variant of 0x42), filter {b}", "partial"),
        0x4C: OpcodeInfo("count_party_in_zone", "B[{a}] = party members (filter 0) whose zone == {b}"),
        0x4D: OpcodeInfo("count_allies_in_zone", "B[{a}] = enemy-side slots (filter 0) whose zone == {b}"),
        0x4E: OpcodeInfo("zone_relation", "B[{a}] = arena[0x800D3364]->table[zone(self)][zone(slot(W[{b}]))]", "partial"),
        0x4F: OpcodeInfo("count_party_zone_of", "B[{a}] = party count in the zone of slot(W[...]) (operands unverified)", "partial"),
        0x50: OpcodeInfo("count_allies_zone_of", "B[{a}] = enemy-side count in the zone of slot(W[...]) (operands unverified)", "partial"),
        0x51: OpcodeInfo("lookup_2ce0", "B[{a}] = table_800D2CB0[i] where table_800D2CE0[i] == {b} (else 0)", "partial"),
        0x52: OpcodeInfo("queue_set_w", "queue.cur[{a}], queue.cur[{a}+1] = W[{b}] (little-endian)"),
        0x53: OpcodeInfo("l_from_clock", "L[{a}] = u32[0x8006EF58]", "partial"),
        0x54: OpcodeInfo("pick_party_variant_54", "W[{a}] = random party member (filter 0x8007A744 variant), {b}", "partial"),
        0x55: OpcodeInfo("l_from_state", "L[{a}] = byte_800D2C8B[self]", "partial"),
        0x56: OpcodeInfo("pick_ally_variant_56", "W[{a}] = random enemy-side slot (filter 0x8007A6C8 variant), {b}", "partial"),
        0x57: OpcodeInfo("pick_party_status_8000", "W[{a}] = random party member with status 0x8000 and not 0x4002"),
        0x58: OpcodeInfo("count_party_standing", "B[{a}] = party slots 0-2 without status 0xC000"),
        0x59: OpcodeInfo("count_allies_active", "B[{a}] = enemy-side slots present, without status 0xC000, targetable"),
        0x5A: OpcodeInfo("pick_party_variant_5a", "W[{a}] = deterministic party pick (variant of 0x45), {b}", "partial"),
        0x5B: OpcodeInfo("pick_ally_variant_5b", "W[{a}] = deterministic enemy-side pick (variant of 0x46), {b}", "partial"),
        0x5C: OpcodeInfo("pick_party_stat_bits", "W[{b}] = random party member whose word_stat[{a}] & W[{c}], filter 0"),
        0x5D: OpcodeInfo("pick_ally_stat_bits", "W[{b}] = random enemy-side slot whose word_stat[{a}] & W[{c}], filter 0"),
        0x5E: OpcodeInfo("pick_party_gear_stat_bits", "W[{b}] = random Gear pilot whose word_stat[{a}] & W[{c}], filter 0"),
        0x5F: OpcodeInfo("pick_ally_gear_stat_bits", "W[{b}] = random enemy-side Gear whose word_stat[{a}] & W[{c}], filter 0"),
        0x60: OpcodeInfo("pick_party_stat_bits_f1", "as 0x5C with filter 1"),
        0x61: OpcodeInfo("pick_party_gear_stat_bits_f1", "as 0x5E with filter 1"),
        0x62: OpcodeInfo("signal", "no-op; a reaction runner reports it to its caller"),
        0x63: OpcodeInfo("set_untargetable", "self.slot_flags = 0x{a:02X} (nonzero: cannot be targeted; bit 0x80 picks engine call)"),
        0x64: OpcodeInfo("w_self_mask", "W[{a}] = mask(self)"),
        0x65: OpcodeInfo("mask_party", "W[{a}] = all eligible party members (mode {b}: 1 Gear, 2 on foot, else all)"),
        0x66: OpcodeInfo("mask_allies", "W[{a}] = all eligible enemy-side slots (mode {b}: 1 Gear, 2 on foot, else all)"),
        0x67: OpcodeInfo("mask_party_variant_67", "W[{a}] = party mask variant of 0x65 (uses W operand)", "partial"),
        0x68: OpcodeInfo("mask_allies_variant_68", "W[{a}] = enemy-side mask variant of 0x66 (uses W operand)", "partial"),
        0x69: OpcodeInfo("reset_state_2c8b", "u32_800D2C60[self] = 0; byte_800D2C8B[self] = 4", "partial"),
        0x6A: OpcodeInfo("add_l_var", "L[{c}] = L[{a}] + L[{b}]"),
        0x6B: OpcodeInfo("sub_l_var", "L[{c}] = L[{a}] - L[{b}]"),
        0x6C: OpcodeInfo("mul_l_imm", "L[{a}] *= {b}"),
        0x6D: OpcodeInfo("div_l_imm", "L[{a}] /= {b}"),
        0x6E: OpcodeInfo("queue_raw", "queue raw command 0x80 + instruction bytes; advance queue"),
        0x6F: OpcodeInfo("queue_raw", "queue raw command 0x80 + instruction bytes; advance queue"),
        0x70: OpcodeInfo("engine_3278", "u16[(*0x800D3278) + 0x394 + {a}*2] = {b}", "partial"),
        0x71: OpcodeInfo("flag_all_7a", "every slot: record[0x7A] {b} ? |= : &= ~ mask({a}+7)", "partial"),
        0x72: OpcodeInfo("zone_relation_set", "arena[0x800D3364]->table[{a}][{b}] = {c}", "partial"),
        0x73: OpcodeInfo("set_2dc0", "byte_800D2DC0 = slot(W[{a}]) + 1", "partial"),
        0x74: OpcodeInfo("engine_78508", "call 0x80078508", "partial"),
    })
    return table


ACTIONS: Final[dict[int, OpcodeInfo]] = _build_actions()

CONDITIONS: Final[dict[int, OpcodeInfo]] = {
    0x80: OpcodeInfo("always", "true"),
    0x81: OpcodeInfo("eq_b_imm", "B[{a}] == {b}"),
    0x82: OpcodeInfo("eq_w_imm", "W[{a}] == 0x{imm:04X}"),
    0x83: OpcodeInfo("le_b_imm", "B[{a}] <= {b}"),
    0x84: OpcodeInfo("le_w_imm", "W[{a}] <= 0x{imm:04X}"),
    0x85: OpcodeInfo("ge_b_imm", "B[{a}] >= {b}"),
    0x86: OpcodeInfo("ge_w_imm", "W[{a}] >= 0x{imm:04X}"),
    0x87: OpcodeInfo("eq_b_var", "B[{a}] == B[{b}]"),
    0x88: OpcodeInfo("eq_w_var", "W[{a}] == W[{b}]"),
    0x89: OpcodeInfo("le_b_var", "B[{a}] <= B[{b}]"),
    0x8A: OpcodeInfo("le_w_var", "W[{a}] <= W[{b}]"),
    0x8B: OpcodeInfo("test_b_imm", "B[{a}] & {b}"),
    0x8C: OpcodeInfo("test_w_imm", "W[{a}] & 0x{imm:04X}"),
    0x8D: OpcodeInfo("test_b_var", "B[{a}] & B[{b}]"),
    0x8E: OpcodeInfo("test_w_var", "W[{a}] & W[{b}]"),
    0x8F: OpcodeInfo("ne_b_imm", "B[{a}] != {b}"),
    0x90: OpcodeInfo("ne_w_imm", "W[{a}] != 0x{imm:04X}"),
    0x91: OpcodeInfo("ne_b_var", "B[{a}] != B[{b}]"),
    0x92: OpcodeInfo("ne_w_var", "W[{a}] != W[{b}]"),
    0x93: OpcodeInfo("eq_l_var", "L[{a}] == L[{b}]"),
    0x94: OpcodeInfo("le_l_var", "L[{a}] <= L[{b}]"),
    0x95: OpcodeInfo("slot_status_8000", "slot {a} record[0x7C] & 0x8000"),
    0x96: OpcodeInfo("zero_301c", "byte_800D301C[{a}*4] == 0", "partial"),
    0x97: OpcodeInfo("battle_flags_low_clear", "(u16_800D39DC & 3) == 0", "partial"),
    0x98: OpcodeInfo("all_allies_untargetable", "u16_800D39DC >> 5 == 0 or every enemy slot has slot_flags & 0x80", "partial"),
    0x99: OpcodeInfo("or", "OR the following conditions until the next action"),
    0x9A: OpcodeInfo("always", "true"),
    0x9B: OpcodeInfo("self_untargetable", "self.slot_flags & 0x80"),
}


# ---------------------------------------------------------------------------
# Instructions and blocks.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AiInstruction:
    offset: int
    raw: bytes

    @property
    def opcode(self) -> int:
        return self.raw[0]

    @property
    def a(self) -> int:
        return self.raw[1]

    @property
    def b(self) -> int:
        return self.raw[2]

    @property
    def c(self) -> int:
        return self.raw[3]

    @property
    def imm(self) -> int:
        return self.raw[2] | self.raw[3] << 8

    @property
    def kind(self) -> str:
        if self.raw == SCRIPT_END_WORD:
            return "end"
        if self.opcode == RULE_END:
            return "rule_end"
        if FIRST_CONDITION <= self.opcode <= LAST_CONDITION:
            return "condition"
        if FIRST_ACTION <= self.opcode <= LAST_ACTION:
            return "action"
        if 0x75 <= self.opcode <= 0x7F:
            return "action"  # dispatcher fallback: queued raw like 0x6E
        return "invalid"

    @property
    def info(self) -> OpcodeInfo | None:
        if self.kind == "condition":
            return CONDITIONS.get(self.opcode)
        if self.kind == "action":
            return ACTIONS.get(self.opcode, ACTIONS[0x6E])
        return None

    def text(self) -> str:
        kind = self.kind
        if kind == "end":
            return "END"
        if kind == "rule_end":
            return "STOP"
        info = self.info
        if info is None:
            return f"INVALID 0x{self.opcode:02X}"
        body = info.text.format(a=self.a, b=self.b, c=self.c, imm=self.imm, ab=self.a | self.b << 8)
        if self.opcode == 0x01 and self.a == 0:
            body += "; COMMIT entry, queue advances"
        prefix = "if " if kind == "condition" and self.opcode != 0x99 else ""
        mark = "" if info.confidence == "confirmed" else "  [partial]"
        return f"{prefix}{body}{mark}"


def decode_instruction(raw: bytes, offset: int = 0) -> AiInstruction:
    if len(raw) != INSTRUCTION_SIZE:
        raise BattleAiFormatError(f"AI instruction must be 4 bytes, got {len(raw)}")
    return AiInstruction(offset, bytes(raw))


@dataclass(frozen=True)
class AiBlock:
    """One definition's AI block: header plus a flat instruction stream."""

    sections: tuple[int | None, ...]
    instructions: tuple[AiInstruction, ...]

    @property
    def size(self) -> int:
        return BLOCK_HEADER_SIZE + INSTRUCTION_SIZE * len(self.instructions)

    def to_bytes(self) -> bytes:
        header = struct.pack(
            "<4H", *(NO_SECTION if s is None else s for s in self.sections))
        return header + b"".join(i.raw for i in self.instructions)

    def section_entries(self) -> dict[int, int]:
        """Map instruction offset (block-relative) to section index."""

        return {offset: index for index, offset in enumerate(self.sections) if offset is not None}

    def rules(self, section: int) -> list[list[AiInstruction]]:
        """Split a section into FD-terminated runs, stopping at FF.

        This is a reading aid.  A false condition does not jump to the next
        run: it jumps to the next condition opcode, which may sit inside the
        same run (guarded groups) or in a later one.
        """

        start = self.sections[section]
        if start is None:
            return []
        later = [value for value in self.sections if value is not None and value > start]
        stop = min(later, default=None)
        rules: list[list[AiInstruction]] = []
        current: list[AiInstruction] = []
        for instruction in self.instructions:
            if instruction.offset < start:
                continue
            if instruction.kind == "end" or (stop is not None and instruction.offset >= stop):
                break
            current.append(instruction)
            if instruction.kind == "rule_end":
                rules.append(current)
                current = []
        if current:
            rules.append(current)
        return rules


def parse_ai_block(data: bytes | bytearray | memoryview, offset: int = 0,
                   limit: int | None = None) -> AiBlock:
    """Parse the AI block at ``offset``; ``limit`` bounds the search for FF."""

    data = bytes(data)
    end_bound = len(data) if limit is None else min(limit, len(data))
    if offset + BLOCK_HEADER_SIZE > end_bound:
        raise BattleAiFormatError(f"AI block at 0x{offset:X} has no room for its header")
    raw_sections = struct.unpack_from("<4H", data, offset)
    sections = tuple(None if value == NO_SECTION else value for value in raw_sections)
    present = [value for value in sections if value is not None]
    if not present:
        raise BattleAiFormatError(f"AI block at 0x{offset:X} declares no sections")
    for value in present:
        if value < BLOCK_HEADER_SIZE or value % INSTRUCTION_SIZE:
            raise BattleAiFormatError(
                f"AI block at 0x{offset:X} has section offset 0x{value:X} outside its body")
    last_section = max(present)
    instructions: list[AiInstruction] = []
    position = BLOCK_HEADER_SIZE
    while True:
        if offset + position + INSTRUCTION_SIZE > end_bound:
            raise BattleAiFormatError(f"AI block at 0x{offset:X} is not terminated by FF FF FF FF")
        raw = data[offset + position:offset + position + INSTRUCTION_SIZE]
        instruction = AiInstruction(position, raw)
        instructions.append(instruction)
        position += INSTRUCTION_SIZE
        if instruction.kind == "end" and instruction.offset >= last_section:
            break
    block = AiBlock(sections, tuple(instructions))
    starts = {i.offset for i in instructions}
    for value in present:
        if value not in starts:
            raise BattleAiFormatError(
                f"AI block at 0x{offset:X} section 0x{value:X} is past its END")
    return block


ALWAYS_TRUE_CONDITIONS: Final = frozenset({0x80, 0x9A})
OR_CONDITION: Final = 0x99


def skip_target(block: AiBlock, index: int) -> int | None:
    """Where a false condition at instruction ``index`` resumes (0x80079948).

    The skip first passes every opcode >= 0x80 (the rest of an AND chain, and
    any FD/FF words), then passes everything outside 0x80-0xEF.  ``None``
    means it ran past the block's END into whatever follows in memory.
    """

    opcodes = [instruction.opcode for instruction in block.instructions]
    position = index + 1
    while position < len(opcodes) and opcodes[position] >= 0x80:
        position += 1
    while position < len(opcodes) and not 0x80 <= opcodes[position] <= 0xEF:
        position += 1
    return position if position < len(opcodes) else None


def _condition_extent(block: AiBlock, index: int) -> tuple[int, bool]:
    """Return (next index, can be false) for the condition at ``index``.

    0x8007F8C0 evaluates one condition, or with 0x99 every following
    condition up to the next action, ORed together.
    """

    instructions = block.instructions
    opcode = instructions[index].opcode
    if opcode != OR_CONDITION:
        return index + 1, opcode not in ALWAYS_TRUE_CONDITIONS
    position = index + 1
    members: list[int] = []
    while position < len(instructions) and instructions[position].kind == "condition":
        members.append(instructions[position].opcode)
        position += 1
    return position, not (set(members) & ALWAYS_TRUE_CONDITIONS)


def reachable(block: AiBlock, section: int) -> tuple[set[int], bool]:
    """Instruction indexes a section can execute, and whether a path escapes.

    Every condition that can be false is followed both ways, so this is an
    over-approximation: values the script tests are not tracked.
    """

    entry_offset = block.sections[section]
    if entry_offset is None:
        return set(), False
    index_of = {instruction.offset: position for position, instruction in enumerate(block.instructions)}
    pending = [index_of[entry_offset]]
    seen: set[int] = set()
    escapes = False
    while pending:
        position = pending.pop()
        if position in seen:
            continue
        seen.add(position)
        instruction = block.instructions[position]
        if instruction.kind in {"end", "rule_end"}:
            continue
        if instruction.kind == "condition":
            following, can_fail = _condition_extent(block, position)
            pending.append(following)
            if can_fail:
                target = skip_target(block, following - 1)
                if target is None:
                    escapes = True
                else:
                    pending.append(target)
            continue
        pending.append(position + 1)
    return seen, escapes


def validate_block(block: AiBlock) -> list[str]:
    """Return human-readable warnings about runtime hazards in a block."""

    warnings: list[str] = []
    for instruction in block.instructions:
        if instruction.kind == "invalid":
            warnings.append(f"+0x{instruction.offset:03X}: invalid opcode 0x{instruction.opcode:02X}")
    for index, start in enumerate(block.sections):
        if start is None:
            continue
        _, escapes = reachable(block, index)
        if escapes:
            warnings.append(
                f"section {index}: a false condition can skip past END into the next block")
    return warnings


def encode(opcode: int, a: int = 0, b: int = 0, c: int = 0) -> bytes:
    """Encode one instruction from its four bytes."""

    values = (opcode, a, b, c)
    if any(not 0 <= value <= 0xFF for value in values):
        raise BattleAiFormatError(f"AI instruction bytes out of range: {values}")
    return bytes(values)


def encode_imm(opcode: int, a: int, imm: int) -> bytes:
    """Encode an instruction whose bytes 2-3 are one little-endian halfword."""

    if not 0 <= imm <= 0xFFFF:
        raise BattleAiFormatError(f"AI immediate out of range: {imm}")
    return encode(opcode, a, imm & 0xFF, imm >> 8)


def build_block(sections: Sequence[Sequence[bytes] | None]) -> bytes:
    """Lay out up to four sections and append ``FF FF FF FF``.

    Each section is a list of encoded instructions.  The caller is responsible
    for ending each rule with ``RULE_END_WORD`` and for making the final rule
    unconditional; ``validate_block`` reports either mistake.
    """

    if len(sections) > SECTION_COUNT:
        raise BattleAiFormatError("An AI block has at most four sections")
    padded = list(sections) + [None] * (SECTION_COUNT - len(sections))
    offsets: list[int] = []
    body = bytearray()
    for section in padded:
        if section is None:
            offsets.append(NO_SECTION)
            continue
        offsets.append(BLOCK_HEADER_SIZE + len(body))
        for word in section:
            if len(word) != INSTRUCTION_SIZE:
                raise BattleAiFormatError("Every AI instruction is four bytes")
            body += word
    body += SCRIPT_END_WORD
    return struct.pack("<4H", *offsets) + bytes(body)


# ---------------------------------------------------------------------------
# Stats/AI files.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EnemyStatsFile:
    data: bytes

    @property
    def ai_offsets(self) -> tuple[int, ...]:
        return struct.unpack_from("<8H", self.data, AI_OFFSET_TABLE_OFFSET)

    @property
    def name_table_offset(self) -> int:
        return struct.unpack_from("<H", self.data, NAME_TABLE_POINTER_OFFSET)[0]

    def definition(self, index: int) -> bytes:
        start = DEFINITION_TABLE_OFFSET + index * DEFINITION_SIZE
        return self.data[start:start + DEFINITION_SIZE]

    def name(self, index: int) -> str:
        from shared.tools.xgdialog import PLAIN_DECODE

        table = self.name_table_offset
        try:
            relative = struct.unpack_from("<H", self.data, table + 6 + 2 * index)[0]
        except struct.error:
            return ""
        raw = self.data[table + relative:].split(b"\x00", 1)[0]
        return "".join(PLAIN_DECODE.get(value, "?") for value in raw)

    def _limit_after(self, offset: int) -> int:
        later = [value for value in (*self.ai_offsets, self.name_table_offset) if value > offset]
        return min(later, default=len(self.data))

    def ai_block(self, index: int) -> AiBlock:
        offset = self.ai_offsets[index]
        return parse_ai_block(self.data, offset, self._limit_after(offset))

    def ai_blocks(self) -> dict[int, AiBlock | BattleAiFormatError]:
        """Parse every slot; unused slots point at non-AI data and fail."""

        result: dict[int, AiBlock | BattleAiFormatError] = {}
        for index in range(DEFINITION_COUNT):
            try:
                result[index] = self.ai_block(index)
            except BattleAiFormatError as error:
                result[index] = error
        return result


def parse_stats_file(data: bytes | bytearray | memoryview) -> EnemyStatsFile:
    data = bytes(data)
    if len(data) < DEFINITION_TABLE_OFFSET + DEFINITION_COUNT * DEFINITION_SIZE:
        raise BattleAiFormatError(f"Enemy stats file is too small: {len(data)} bytes")
    stats = EnemyStatsFile(data)
    if not stats.name_table_offset < len(data):
        raise BattleAiFormatError("Enemy stats file name table is outside the file")
    return stats


def disassemble_block(block: AiBlock, file_offset: int | None = None) -> list[str]:
    entries = block.section_entries()
    lines = [
        "sections: " + ", ".join(
            f"{index}:{SECTION_ROLES[index]}@+0x{value:03X}" if value is not None else f"{index}:-"
            for index, value in enumerate(block.sections))
    ]
    indent = "  "
    for instruction in block.instructions:
        if instruction.offset in entries:
            index = entries[instruction.offset]
            lines.append(f"section {index} ({SECTION_ROLES[index]}):")
        where = f"+0x{instruction.offset:03X}"
        if file_offset is not None:
            where += f" (0x{file_offset + instruction.offset:04X})"
        lines.append(f"{indent}{where}  {instruction.raw.hex(' ').upper()}  {instruction.text()}")
    for warning in validate_block(block):
        lines.append(f"warning: {warning}")
    return lines


def disassemble_stats_file(stats: EnemyStatsFile, only: Iterable[int] | None = None) -> list[str]:
    lines: list[str] = []
    wanted = set(range(DEFINITION_COUNT) if only is None else only)
    blocks = stats.ai_blocks()
    seen: dict[int, int] = {}
    for index in range(DEFINITION_COUNT):
        if index not in wanted:
            continue
        offset = stats.ai_offsets[index]
        name = stats.name(index)
        lines.append(f"== definition {index} '{name}' AI block at 0x{offset:04X}")
        block = blocks[index]
        if isinstance(block, BattleAiFormatError):
            lines.append(f"  (no AI: {block})")
            continue
        if offset in seen:
            lines.append(f"  (same block as definition {seen[offset]})")
            continue
        seen[offset] = index
        lines.extend("  " + line for line in disassemble_block(block, offset))
    return lines


def stats_canonical_id(enemy_set: int, disc: int = 2) -> int:
    if not 0 <= enemy_set < ENEMY_SET_COUNT:
        raise BattleAiFormatError(f"Enemy set must be 0..{ENEMY_SET_COUNT - 1}")
    first = {1: DISC1_FIRST_STATS_CANONICAL, 2: DISC2_FIRST_STATS_CANONICAL}[disc]
    return first + 2 * enemy_set


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--file", type=Path, help="extracted stats/AI file")
    source.add_argument("--disc", type=Path, help="Mode 2 disc image (read-only)")
    parser.add_argument("--set", type=lambda value: int(value, 0), help="enemy set with --disc")
    parser.add_argument("--disc-number", type=int, choices=(1, 2), default=2)
    parser.add_argument("--definition", type=int, action="append",
                        help="definition index to print (repeatable)")
    args = parser.parse_args(argv)
    if args.file is not None:
        data = args.file.read_bytes()
    else:
        if args.set is None:
            parser.error("--disc needs --set")
        from shared.tools.xgdisc import Mode2Image

        image = Mode2Image(args.disc)
        canonical = stats_canonical_id(args.set, args.disc_number)
        entry = next(e for e in image.read_index() if e.canonical_disc2_index == canonical)
        data = image.extract_entry(entry)
    stats = parse_stats_file(data)
    print("\n".join(disassemble_stats_file(stats, args.definition)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
