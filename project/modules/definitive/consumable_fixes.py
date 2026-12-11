"""Repair three status items in both copies and their bounded native consumer."""
from __future__ import annotations

import struct

from modules.definitive import mechanics
from modules.definitive.deus_fix import BLOCKS as DEUS_BLOCKS
from modules.definitive.description_fixes import (
    SYSTEM_DATA_SHA256, build_description_replacements,
)
from modules.definitive.item_spell_audit import (
    AuditError, archive_members, decode_member, record_rows, sha256,
)
from shared.tools.xgfield import compress_lzss_retail


BATTLE_DATA_SHA256 = "52805ab340a772ad978266fb56cd747baae3549cee9260194e91605653cad369"
ITEM_ID = 14
ITEM_STRIDE = 16
ITEM_COUNT = 150
EFFECT_OFFSET = ITEM_ID * ITEM_STRIDE + 10
ITEM_BEFORE = bytes.fromhex("fcff320000004000000000100000af00")
ITEM_REPAIRS = (
    (14, ITEM_BEFORE, 0x3000, "physimentsol_status_cure"),
    (23, bytes.fromhex("fcffd00700004000000080000000b800"), 0x0020, "igissol_physical_immunity"),
    (24, bytes.fromhex("fcffd00700004000000040000000b902"), 0x0010, "aegissol_mental_immunity"),
)
IMMUNITY_FIX_ID = "aegissol_mental_immunity_target"
ITEM_HANDLER_START, ITEM_HANDLER_END = 0x2923C, 0x299A8
ITEM_HANDLER_SHA256 = "fc63a4b2c250c879c556222a635aa30f37d3ea846d0be19688c8a5d2c1894ee6"
MENU_ELIGIBILITY_START, MENU_ELIGIBILITY_END = 0x16920, 0x169E4
MENU_ELIGIBILITY_SHA256 = "cfe2b70b92cfe168ba30f2db089a06f40337fef86201a7bc5c98268335909f84"


def _patch_item_archive(source: bytes, count: int, member: int) -> bytes:
    members = list(archive_members(source, count))
    original = decode_member(members[member])
    rows = record_rows(original, ITEM_STRIDE, ITEM_COUNT)
    logical_size = ITEM_STRIDE * ITEM_COUNT
    if any(original[logical_size:]):
        raise AuditError("Nonzero native item-table allocation padding")
    # The retail decoder's final complete group has a zero cushion. Do not
    # compress that cushion again and grow it beyond the native allocation.
    patched = bytearray(original[:logical_size])
    for item, before, after, _ in ITEM_REPAIRS:
        if rows[item] != before:
            raise AuditError(f"Status item {item} changed or already repaired")
        struct.pack_into("<H", patched, item * ITEM_STRIDE + 10, after)
    packed = compress_lzss_retail(bytes(patched))
    decoded = decode_member(packed)
    if (decoded[:len(patched)] != patched
            or not 0 <= len(decoded) - len(patched) <= 7
            or any(decoded[len(patched):])):
        raise AuditError("Status-item table failed native compression round trip")
    members[member] = packed
    first = struct.unpack_from("<I", source, 4)[0]
    output = bytearray(source[:first])
    offsets = []
    for payload in members:
        offsets.append(len(output))
        output.extend(payload)
        output.extend(bytes((-len(output)) % 4))
    struct.pack_into(f"<{count}I", output, 4, *offsets)
    verified = archive_members(bytes(output), count)
    before = archive_members(source, count)
    if any(a != b for i, (a, b) in enumerate(zip(before, verified)) if i != member):
        raise AuditError("Unselected native item archive member changed")
    return bytes(output)


def _ensure_immunity_consumer(packed: bytes) -> tuple[bytes, dict]:
    """Accept retail plus exact preceding mechanics/complete Deus edits only."""
    declared = int.from_bytes(packed[:4], "little")
    size = mechanics.BATTLE_DECODED_SIZE
    if not size <= declared <= size + 7:
        raise AuditError("Unexpected composed battle allocation")
    decoded = decode_member(packed)
    if any(decoded[size:]):
        raise AuditError("Nonzero composed battle padding")
    decoded = decoded[:size]
    normalized = bytearray(decoded)
    selected = []
    for fix in mechanics.BATTLE_FIXES:
        end = fix.offset + len(fix.before)
        span = decoded[fix.offset:end]
        if span not in (fix.before, fix.after):
            raise AuditError(f"Unrecognized preceding battle repair: {fix.id}")
        if span == fix.after:
            selected.append(fix.id)
        normalized[fix.offset:end] = fix.before
    states = []
    for offset, before, after in DEUS_BLOCKS:
        span = decoded[offset:offset + len(before)]
        if span not in (before, after):
            raise AuditError("Unrecognized preceding Deus battle repair")
        states.append(span == after)
        normalized[offset:offset + len(before)] = before
    if any(states) and not all(states):
        raise AuditError("Partial Deus battle repair")
    if sha256(normalized) != mechanics.BATTLE_DECODED_SHA256:
        raise AuditError("Only exact known retail battle repairs may precede consumables")
    fix = next(f for f in mechanics.BATTLE_FIXES if f.id == IMMUNITY_FIX_ID)
    patched = bytearray(decoded)
    patched[fix.offset:fix.offset + len(fix.after)] = fix.after
    output = packed if IMMUNITY_FIX_ID in selected else compress_lzss_retail(bytes(patched))
    verified = decode_member(output)
    if verified[:size] != patched or any(verified[size:]):
        raise AuditError("Mental-immunity consumer failed native compression round trip")
    return output, {
        "id": IMMUNITY_FIX_ID, "already_composed": IMMUNITY_FIX_ID in selected,
        "preceding_mechanics": selected, "complete_deus_patch": all(states),
        "input_sha256": sha256(packed), "patched_sha256": sha256(output),
        "patched_item_handler_sha256": sha256(patched[ITEM_HANDLER_START:ITEM_HANDLER_END]),
    }


def build_consumable_replacements(read_canonical, replacements=None):
    """Return composed resources and audit, accepting only reviewed preimages.

    Run after the guarded description repair and before chapter adapters.
    Existing replacement dictionaries are copied, never mutated in place.
    """
    source_menu, source_battle = read_canonical(2594), read_canonical(2614)
    if len(source_menu) != 40336 or sha256(source_menu) != SYSTEM_DATA_SHA256:
        raise AuditError("Status-item repairs require exact clean USA system data 2594")
    if len(source_battle) != 56260 or sha256(source_battle) != BATTLE_DATA_SHA256:
        raise AuditError("Status-item repairs require exact clean USA battle data 2614")
    packed_code = read_canonical(38)
    if sha256(packed_code) != mechanics.BATTLE_PACKED_SHA256:
        raise AuditError("Status-item repairs require exact clean USA battle source code")
    code = decode_member(packed_code)
    if sha256(code[ITEM_HANDLER_START:ITEM_HANDLER_END]) != ITEM_HANDLER_SHA256:
        raise AuditError("Native status-consumable instructions changed")
    menu_code = read_canonical(2599)
    if sha256(menu_code[MENU_ELIGIBILITY_START:MENU_ELIGIBILITY_END]) != MENU_ELIGIBILITY_SHA256:
        raise AuditError("Native menu item-eligibility instructions changed")

    output = dict(replacements or {})
    menu = output.get(2594, source_menu)
    battle = output.get(2614, source_battle)
    if menu != source_menu:
        descriptions, _ = build_description_replacements(read_canonical)
        if menu != descriptions[2594]:
            raise AuditError("Status-item repairs accept only retail or the exact guarded description output")
    if battle != source_battle:
        raise AuditError("Status-item battle data changed or already repaired")

    native, native_audit = _ensure_immunity_consumer(output.get(38, packed_code))
    output[2594] = _patch_item_archive(menu, 56, 0)
    output[2614] = _patch_item_archive(battle, 38, 2)
    output[38] = native
    menu_rows = record_rows(decode_member(archive_members(output[2594], 56)[0]), 16, 150)
    battle_rows = record_rows(decode_member(archive_members(output[2614], 38)[2]), 16, 150)
    if menu_rows != battle_rows:
        raise AuditError("Status-item menu/battle copies disagree")
    return output, {
        "id": "native_status_consumable_repairs",
        "fixes": [{"id": ident, "item_id": item,
                   "before_mask": f"0x{int.from_bytes(before[10:12], 'little'):04X}",
                   "after_mask": f"0x{after:04X}"}
                  for item, before, after, ident in ITEM_REPAIRS],
        "behavior": "Physimentsol cures both ailment groups; Igissol/Aegissol grant their native PHY/MNT protection. Existing ailments, KO, support effects and Gear rejection retain native behavior.",
        "menu_behavior": "Availability stays 0x40 for all three: battle-only, like Physisol and Mentsol; native menu use remains disabled.",
        "copies": [
            {"canonical": cid, "member": member,
             "decoded_effect_offsets": [item * ITEM_STRIDE + 10 for item, *_ in ITEM_REPAIRS],
             "source_sha256": sha256(source), "input_sha256": sha256(previous),
             "patched_sha256": sha256(output[cid])}
            for cid, member, source, previous in (
                (2594, 0, source_menu, menu), (2614, 2, source_battle, battle))
        ],
        "native_handler_sha256": ITEM_HANDLER_SHA256,
        "native_immunity_target": native_audit,
        "native_menu_eligibility_sha256": MENU_ELIGIBILITY_SHA256,
        "runtime_status": "untested",
    }
