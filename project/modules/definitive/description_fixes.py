"""Correct proven native item/accessory descriptions without changing effects."""
from __future__ import annotations

import struct

from shared.tools.xgdialog import PLAIN_ENCODE
from shared.tools.xgfield import compress_lzss_retail
from modules.definitive.item_spell_audit import (
    AuditError, archive_members, decode_member, indexed_strings, sha256,
    element_accessory_code,
)

SYSTEM_DATA_SHA256 = "c3bd13cfc3579339a072377dbca30319535aa9ef2aa5f93d464c5ae12c13f4fa"
CORRECTIONS = {58: ("150", "100"), 59: ("500", "150")}
ACCESSORY_CORRECTIONS = {
    32: ("Ether / Defense values + 10", "Ether / Eth Def values + 10"),
    112: ("Doubles amount of HP restore", "Doubles battle HP recovery"),
    128: ("Defense vs. Wind Elemental", "Earth Ether DEF/Wind weak"),
    129: ("Defense vs. Earth Elemental", "Wind Ether DEF/Earth weak"),
    130: ("Defense vs. Fire Elemental", "Water Ether DEF/Fire weak"),
    131: ("Defense vs. Water Elemental", "Fire Ether DEF/Water weak"),
    133: ("Doubles Elemental Defense", "Doubles elemental shields"),
    140: ("Ether and Defense values +10", "Ether and Eth Def values +10"),
}


def build_description_replacements(read):
    source = read(2594)
    if len(source) != 40336 or sha256(source) != SYSTEM_DATA_SHA256:
        raise AuditError("Description fixes require exact clean USA system data 2594")
    # These code guards establish that the text describes the audited native
    # menu effect and that food IDs cannot appear in the ordinary battle list.
    menu = read(2599)
    loader = read(2615)
    if sha256(menu[0x1E1C0:0x1E2F0]) != "cb385173545f0c399e7cc7b28265d14955b56b4019f9e35c9c235e40d78640f2":
        raise AuditError("HP recovery instructions changed")
    if sha256(loader[0xCD0:0xDD4]) != "a99d7d760d7b4d5d2f4b75bf4f9865790e9afbb31eaf4e90c967e8946da64eda":
        raise AuditError("Battle item availability instructions changed")
    native = element_accessory_code(read)
    # Distinguish physical Defense from Ether Defense, and qualify Life Stone's
    # battle-only recovery using the original stat and healing consumers.
    for data, start, end, expected in (
        (menu, 0x1E858, 0x1E978, "aacfc3ddf42160a226ac39abcc37caf3126886016aa805b4aacf27c1e5301092"),
        (native["battle"], 0x292B0, 0x29314, "c3bfd93334d4d3b5a682dfe82928abbfe4c146fddfc3b55b6556cee4ef69c7fc"),
        (native["battle"], 0x250C8, 0x25124, "5d761f0814ccc54cd4e370cec9cb03057abea547c9b474baa225037327c8d803"),
    ):
        if sha256(data[start:end]) != expected:
            raise AuditError("Native accessory stat or healing instructions changed")
    members = list(archive_members(source, 56))
    changes = []
    for member in (14, 40, 41):
        original = decode_member(members[member])
        strings = indexed_strings(original)
        result = bytearray(original)
        allowed = set()
        strings_to_change = (ACCESSORY_CORRECTIONS if member == 40 else {
            item: (f"Restores HP ({before_number}) Non-battle",
                   f"Restores HP ({after_number}) Non-battle")
            for item, (before_number, after_number) in CORRECTIONS.items()})
        for item, (before, after) in strings_to_change.items():
            if strings[item]["text"] != before:
                raise AuditError(f"Description {member}:{item} changed")
            # Invisible trailing spaces retain every native offset/allocation.
            # The corrected visible text must fit the original one-line row.
            after = after.ljust(len(before))
            offset = strings[item]["decoded_offset"]
            expected = bytes(PLAIN_ENCODE[c] for c in before) + b"\0"
            replacement = bytes(PLAIN_ENCODE[c] for c in after) + b"\0"
            if original[offset:offset + len(expected)] != expected:
                raise AuditError("Description encoded content changed")
            if len(expected) != len(replacement):
                raise AuditError("Description fix must retain exact string allocation")
            result[offset:offset + len(replacement)] = replacement
            allowed.update(range(offset, offset + len(replacement)))
            changes.append({"member": member, "item_id": item, "before": before,
                            "after": after, "decoded_offset": offset})
        if any(a != b and i not in allowed for i, (a, b) in enumerate(zip(original, result))):
                raise AuditError("Unrelated description bytes changed")
        packed = compress_lzss_retail(bytes(result))
        decoded = decode_member(packed)
        if decoded[:len(result)] != result or not 0 <= len(decoded) - len(result) <= 7 or any(decoded[len(result):]):
            raise AuditError("Descriptions failed native compression round trip")
        members[member] = packed
    # Keep the original count, header cushion, and every unselected compressed
    # member exactly; only archive start offsets follow new compressed sizes.
    first_offset = struct.unpack_from("<I", source, 4)[0]
    rebuilt = bytearray(source[:first_offset])
    offsets = []
    for member in members:
        offsets.append(len(rebuilt))
        rebuilt.extend(member)
        rebuilt.extend(bytes((-len(rebuilt)) % 4))
    struct.pack_into("<56I", rebuilt, 4, *offsets)
    verified = archive_members(bytes(rebuilt), 56)
    originals = archive_members(source, 56)
    for member in range(56):
        if member not in (14, 40, 41) and verified[member] != originals[member]:
            raise AuditError(f"Unselected system member {member} changed")
    return {2594: bytes(rebuilt)}, {
        "id": "native_item_descriptions", "source_sha256": sha256(source),
        "patched_sha256": sha256(bytes(rebuilt)), "changes": changes,
        "behavior": "Hob food HP amounts, opposite-element Ether resistance/named-element weakness of rings, conditional Ether Veiler shielding, Ether Defense bonuses and battle-only Life Stone recovery match unchanged native effects.",
        "battle_context": "Native battle loader only admits item IDs 1..48; food IDs 58/59 are excluded.",
        "effects_changed": False, "runtime_status": "untested",
    }
