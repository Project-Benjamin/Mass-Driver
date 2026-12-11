"""Authored, per-character body-weight tradeoff for the retail campaign.

Native weight items, food, display and saves already store body weight. This
optional design connects those existing bytes to physical Attack and ATB on
foot. Every character's retail starting weight remains neutral. This is new
balance design, not a recovered or claimed original developer formula.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
import hashlib
import struct

from modules.definitive import deus_fix, mechanics, weight_fix
from shared.tools import xgbattle_weight as native
from shared.tools.xgfield import compress_lzss_retail, decompress_lzss


BASELINE_MUTABLE = (50, 20, 50, 50, 30, 80, 75, 10, 10, 50, 75)
BASELINE_FIXED = (26, 22, 22, 24, 24, 43, 21, 12, 18, 22, 21)
DELTA_CAP_TENTHS = 200
ATTACK_DENOMINATOR = 1000
ATB_TENTHS_PER_TICK = 20
BATTLE_CHARACTER_IDS = 0x800D2D24
BASE = native.BATTLE_OVERLAY_LOAD_BASE
CAVE_START = native.CLEAN_CODE_CAVE_OFFSET
CAVE_SIZE = native.CLEAN_CODE_CAVE_SIZE
HELPER_ADDRESS = BASE + CAVE_START
DAMAGE_RETURN = BASE + native.DAMAGE_HOOK_OFFSET + 8
ATB_RETURN = BASE + native.ATB_HOOK_OFFSET + 8
# The only two exact-preimage call sites have distinct return-address bit 2.
# It selects the input pointer and physical/ATB continuation without another
# call, a saved register, stack scratch, or an extra persistent state byte.
RETURN_MODE_BIT = 4
assert DAMAGE_RETURN & RETURN_MODE_BIT == 0 and ATB_RETURN & RETURN_MODE_BIT


class BodyWeightError(ValueError):
    pass


def delta_tenths(character: int, record: bytes) -> int:
    if type(character) is not int or not 0 <= character < len(BASELINE_MUTABLE):
        raise BodyWeightError('Body-weight character ID must be in 0..10')
    if len(record) < 0x7A:
        raise BodyWeightError('Character record is too short for native weight')
    delta = 10 * (record[0x78] - BASELINE_MUTABLE[character]) + record[0x79]
    return max(-DELTA_CAP_TENTHS, min(DELTA_CAP_TENTHS, delta))


def scale_physical_attack(attack: int, character: int, record: bytes) -> int:
    if type(attack) is not int or not 0 <= attack <= 255:
        raise BodyWeightError('The native physical Attack input must be an unsigned byte')
    return attack * (ATTACK_DENOMINATOR + delta_tenths(character, record)) // ATTACK_DENOMINATOR


def adjust_atb_ticks(base_ticks: int, character: int, record: bytes) -> int:
    if type(base_ticks) is not int or not 0 <= base_ticks <= 165:
        raise BodyWeightError('Native pre-jitter ATB input must be in 0..165')
    delta = delta_tenths(character, record)
    ticks = abs(delta) // ATB_TENTHS_PER_TICK * (-1 if delta < 0 else 1)
    return max(native.MIN_PRE_JITTER_ATB_TICKS, base_ticks + ticks)


class _Code:
    def __init__(self):
        self.words = []
        self.labels = {}
        self.branches = []

    def emit(self, *words):
        self.words.extend(words)

    def label(self, name):
        self.labels[name] = len(self.words)

    def branch(self, opcode, left, right, label):
        self.branches.append((len(self.words), opcode, left, right, label))
        self.emit(0)

    def packed(self):
        for index, opcode, left, right, label in self.branches:
            self.words[index] = native._branch(opcode, left, right, self.labels[label] - index - 1)
        return struct.pack(f'<{len(self.words)}I', *self.words)


def _make_helper() -> tuple[bytes, int]:
    c = _Code()
    # Exactly 62 instructions leave twelve bytes for the eleven native baselines.
    table = HELPER_ADDRESS + 62 * 4
    table_high = (table + 0x8000) >> 16  # LBU's low half is sign-extended
    c.emit(native._andi('t0', 'ra', RETURN_MODE_BIT))
    c.branch(4, 't0', 'zero', 'common')
    c.emit(native._addu('t2', 'v0', 'zero'), native._addu('t2', 'a2', 'zero'))
    c.label('common')
    c.emit(native._lui('t0', 0x800C), native._lw('t0', 0x34B0, 't0'),
           native._lbu('t1', 0x15A, 't2'), native._subu('t0', 't2', 't0'),
           native._andi('t1', 't1', 0x80))
    c.branch(5, 't1', 'zero', 'exit')
    c.emit(native._sltiu('t1', 't0', 0x450))
    c.branch(4, 't1', 'zero', 'exit')
    c.emit(native._ori('t1', 'zero', 0x170), native._divu('t0', 't1'), native._mflo('t0'),
           native._lui('t1', 0x800D), native._addu('t1', 't1', 't0'),
           native._lbu('t0', 0x2D24, 't1'), native._lui('t1', table_high),
           native._sltiu('t1', 't0', 11))
    c.branch(4, 't1', 'zero', 'exit')
    c.emit(native._lui('t1', table_high), native._addu('t1', 't1', 't0'),
           native._lbu('t0', table & 0xFFFF, 't1'), native._lbu('t1', 0x78, 't2'),
           native._lbu('t2', 0x79, 't2'), native._subu('t0', 't1', 't0'),
           native._sll('t1', 't0', 1), native._sll('t0', 't0', 3),
           native._addu('t0', 't0', 't1'), native._addu('t0', 't0', 't2'),
           native._slti('t1', 't0', -DELTA_CAP_TENTHS))
    c.branch(4, 't1', 'zero', 'upper')
    c.emit(native._ori('t2', 'zero', DELTA_CAP_TENTHS),
           native._addiu('t0', 'zero', -DELTA_CAP_TENTHS))
    c.label('upper')
    c.emit(native._slti('t1', 't0', DELTA_CAP_TENTHS + 1))
    c.branch(5, 't1', 'zero', 'dispatch')
    c.emit(native._andi('t1', 'ra', RETURN_MODE_BIT), native._addu('t0', 't2', 'zero'))
    c.label('dispatch')
    c.branch(5, 't1', 'zero', 'atb')
    c.emit(native._ori('t1', 'zero', ATB_TENTHS_PER_TICK),
           native._addiu('t0', 't0', ATTACK_DENOMINATOR), native._multu('a3', 't0'),
           native._mflo('a3'), native._ori('t0', 'zero', ATTACK_DENOMINATOR),
           0, native._divu('a3', 't0'), native._mflo('a3'))
    c.label('exit')
    c.emit(native._andi('t0', 'ra', RETURN_MODE_BIT))
    c.branch(5, 't0', 'zero', 'rng')
    c.emit(0, native._jr('ra'), 0)
    c.label('atb')
    c.emit(native._div('t0', 't1'), native._mflo('t0'), native._addu('s0', 's0', 't0'),
           native._slti('t0', 's0', native.MIN_PRE_JITTER_ATB_TICKS))
    c.branch(4, 't0', 'zero', 'rng')
    c.emit(0, native._ori('s0', 'zero', native.MIN_PRE_JITTER_ATB_TICKS))
    c.label('rng')
    c.emit(native._jump(2, native.XENO_RAND_ADDRESS), 0)
    instructions = c.packed()
    if len(instructions) != 62 * 4:
        raise RuntimeError(f'Body-weight helper layout changed: {len(instructions)} bytes')
    result = instructions + bytes(BASELINE_MUTABLE) + b'\0'
    if len(result) != CAVE_SIZE:
        raise RuntimeError('Body-weight helper must fit the audited 260-byte clean cave')
    return result, table


INJECTED_CODE, BASELINE_TABLE_ADDRESS = _make_helper()
DAMAGE_HOOK = struct.pack('<I', native._jump(3, HELPER_ADDRESS)) + native.DAMAGE_HOOK_RETAIL[4:]
ATB_HOOK = struct.pack('<I', native._jump(3, HELPER_ADDRESS)) + native.ATB_HOOK_RETAIL[4:]


def _decode(source: bytes) -> bytes:
    if len(source) < 4:
        raise BodyWeightError('Truncated battle resource')
    size = mechanics.BATTLE_DECODED_SIZE
    declared = int.from_bytes(source[:4], 'little')
    if not size <= declared <= size + 7:
        raise BodyWeightError('Unexpected retail battle allocation')
    decoded = decompress_lzss(source + bytes(16), declared).data
    if any(decoded[size:]):
        raise BodyWeightError('Nonzero battle allocation padding')
    return decoded[:size]


def _normalize_known_repairs(decoded: bytes) -> tuple[bytes, list[str]]:
    normalized = bytearray(decoded)
    selected = []
    for fix in mechanics.BATTLE_FIXES:
        span = decoded[fix.offset:fix.offset + len(fix.before)]
        if span not in (fix.before, fix.after):
            raise BodyWeightError(f'Unrecognized preceding battle patch: {fix.id}')
        if span == fix.after:
            selected.append(fix.id)
        normalized[fix.offset:fix.offset + len(fix.before)] = fix.before
    deus_states = []
    for offset, before, after in deus_fix.BLOCKS:
        span = decoded[offset:offset + len(before)]
        if span not in (before, after):
            raise BodyWeightError('Unrecognized preceding Deus battle patch')
        deus_states.append(span == after)
        normalized[offset:offset + len(before)] = before
    if any(deus_states) and not all(deus_states):
        raise BodyWeightError('Partial Deus camera patch cannot be composed')
    if all(deus_states):
        selected.append('deus_mahanon_hp_halving_camera')
    if (len(decoded) != mechanics.BATTLE_DECODED_SIZE
            or hashlib.sha256(normalized).hexdigest() != mechanics.BATTLE_DECODED_SHA256):
        raise BodyWeightError('Clean retail battle plus only exact known repairs is required')
    return bytes(normalized), selected


def patch_decoded_battle_overlay(decoded: bytes) -> tuple[bytes, dict]:
    _normalized, preceding = _normalize_known_repairs(decoded)
    if (decoded[native.DAMAGE_HOOK_OFFSET:native.DAMAGE_HOOK_OFFSET + 8] != native.DAMAGE_HOOK_RETAIL
            or decoded[native.ATB_HOOK_OFFSET:native.ATB_HOOK_OFFSET + 8] != native.ATB_HOOK_RETAIL):
        raise BodyWeightError('Native body-weight hook instructions changed')
    prepared = native._compact_clean_retail_cave(decoded)
    if prepared[CAVE_START:CAVE_START + CAVE_SIZE] != bytes(CAVE_SIZE):
        raise BodyWeightError('Audited initializer compaction did not free the expected cave')
    result = bytearray(prepared)
    result[CAVE_START:CAVE_START + CAVE_SIZE] = INJECTED_CODE
    result[native.DAMAGE_HOOK_OFFSET:native.DAMAGE_HOOK_OFFSET + 8] = DAMAGE_HOOK
    result[native.ATB_HOOK_OFFSET:native.ATB_HOOK_OFFSET + 8] = ATB_HOOK
    for fix in mechanics.BATTLE_FIXES:
        if result[fix.offset:fix.offset + len(fix.before)] != decoded[fix.offset:fix.offset + len(fix.before)]:
            raise BodyWeightError(f'Body-weight composition discarded {fix.id}')
    for offset, before, _after in deus_fix.BLOCKS:
        if result[offset:offset + len(before)] != decoded[offset:offset + len(before)]:
            raise BodyWeightError('Body-weight composition discarded a Deus repair')
    return bytes(result), {'preceding_repairs_preserved': preceding,
                           'changed_decoded_bytes': sum(a != b for a, b in zip(decoded, result))}


def build_body_weight_replacements(
    read_canonical: Callable[[int], bytes], replacements: Mapping[int, bytes] | None = None,
) -> tuple[dict[int, bytes], dict]:
    original = read_canonical(38)
    if hashlib.sha256(original).hexdigest() != mechanics.BATTLE_PACKED_SHA256:
        raise BodyWeightError('Exact clean USA retail battle resource is required')
    result = dict(replacements or {})
    before = _decode(result.get(38, original))
    after, details = patch_decoded_battle_overlay(before)
    packed = compress_lzss_retail(after)
    if _decode(packed) != after:
        raise BodyWeightError('Body-weight battle resource failed its native LZSS round trip')
    result[38] = packed
    cap_changes, cap_report = weight_fix.build_weight_replacements(read_canonical)
    for canonical, payload in cap_changes.items():
        if canonical in result and result[canonical] not in (read_canonical(canonical), payload):
            raise BodyWeightError(f'Unrecognized preceding menu patch in {canonical}')
        result[canonical] = payload
    return result, {
        'format': 'xenogears-per-character-body-weight-v1',
        'authorship': 'New optional balance design; not recovered developer content',
        'baseline_mutable_by_character_id': list(BASELINE_MUTABLE),
        'native_default_weight_neutral': True,
        'delta_formula': 'clamp(10*(mutable-native_character_baseline)+tenths,-200,200)',
        'physical_attack': 'floor(native_attack*(1000+delta)/1000)',
        'physical_attack_bounds_percent': [80, 120],
        'atb': 'max(4,native_pre_jitter_ticks+trunc(delta/20))',
        'atb_delta_bounds_ticks': [-10, 10],
        'native_rng_preserved': True, 'gears_enemies_and_ether_unchanged': True,
        'save_format_unchanged': True, 'character_records_unchanged': True,
        'battle_character_vector': hex(BATTLE_CHARACTER_IDS),
        'helper_address': hex(HELPER_ADDRESS), 'helper_bytes_including_table': len(INJECTED_CODE),
        'compacted_initializer_decoded_span': [hex(native.CLEAN_COMPACTION_START), hex(native.CLEAN_COMPACTION_END)],
        'hooks': [hex(native.DAMAGE_HOOK_OFFSET), hex(native.ATB_HOOK_OFFSET)],
        'battle_sha256': hashlib.sha256(packed).hexdigest(),
        'battle_decoded_sha256': hashlib.sha256(after).hexdigest(),
        'independent_gain_item_cap_fix': cap_report,
        **details, 'runtime_status': 'not_playtested',
    }
