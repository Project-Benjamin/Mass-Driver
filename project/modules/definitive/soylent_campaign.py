"""Compose the checked Soylent dungeon at its original campaign boundary.

The canonical standalone builder remains unchanged. This adapter owns only
chapter fields and a five-byte retail story hook; it never installs a title,
captured GameState, combat normalization, or replacement player records.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
import hashlib
import json
from pathlib import Path
import struct

from modules.mass_driver import build as md
from modules.soylent_system import base as soylent_base
from modules.soylent_system import build as soylent
from shared.tools.atel_primitives import set_variable_s16, set_var_bit
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue
from shared.tools.xgfield import build_field_preserving, parse_field
from shared.tools.xgscript import AtelScript


CONTRACT = Path(__file__).with_name("content") / "soylent_campaign.json"
FIELDS = frozenset({549, 550, 565, 567, 588, 589, 590, 591, 592, 593,
                    594, 620, 621, 622, 623, 624, 625, 626})
ANNEX_FIELDS = frozenset(field for field in FIELDS if field < 620)
OWNED_RESOURCES = frozenset({1952, *(606 + 2 * field for field in FIELDS),
                            *(607 + 2 * field for field in ANNEX_FIELDS)})
PHASE = 0x03DA
STATE = 0x03DC
LEGACY_VARIABLES = {0x03FA: STATE, 0x03EE: 0x03DE, 0x021A: 0x03E0,
                    0x021C: 0x03E2, 0x021E: 0x03E4, 0x0222: 0x03E6}
INITIAL_WORDS = {STATE: 0, 0x03DE: 0, 0x03E0: 0x00FC,
                 0x03E2: 0, 0x03E4: 0xE001, 0x03E6: 0x0020}
STORY_FIELD = 673
STORY_RESOURCE = 1952
STORY_HOOK = 0x0237
STORY_PREIMAGE = bytes.fromhex("98 6D 82 00 80")
STORY_DIRECTOR = 0x01AE
FINALE_COMMIT_PC = 0x1A0C
FINALE_COMMIT_PREIMAGE = b"\xFE\x53\x00"
ARRIVAL_PC = 0x0EF7
ARRIVAL_PREIMAGE = bytes.fromhex("02 04 00 04 00 40 66 0F")
LEGACY_SAVE_PARAMETER = 2
LEGACY_SAVE_ENTRY = struct.pack("<hhBBB", 0, 0, 0, 0xFF, 0xFF)
SAFE_SAVE_ENTRY = struct.pack("<hhBBB", -700, -136, 0, 2, 2)
# These are optional player-triggered records, never automatic recap windows.
# The low three bits of the isolated bank are unused by canonical Soylent.
DISCOVERY_RECORDS = {
    549: (4, 2, 0x079E, 0,
          "FACILITY ARCHIVE\nSolaris surface installation.<New>Original functions:\n"
          "Biological experimentation\nand mental conditioning.<Close>"),
    624: (77, 2, 0x14F2, 1,
          "PROCESS SPECIFICATION\nMutated tissue is separated\nand fused at the molecular\n"
          "level.<New>Product: one complete\nlifeform for weapon use.<Close>"),
    626: (59, 2, 0x0FFE, 2,
          "M PLAN\nAuthority: Gazel Ministry.<New>Reconstruct the subjects\n"
          "as a single lifeform.\nPurpose: weapon use.<Close>"),
}


class SoylentCampaignError(ValueError):
    """A frozen retail boundary or canonical chapter payload changed."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _checked(data: bytes, record: dict, label: str) -> None:
    if len(data) != record["size"] or _sha(data) != record["sha256"]:
        raise SoylentCampaignError(f"{label} differs from its campaign preimage")


def _load_contract() -> dict:
    result = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if (result.get("format") != "xenogears-soylent-campaign-contract-v1"
            or {row["field"] for row in result["fields"]} != FIELDS):
        raise SoylentCampaignError("Unsupported Soylent campaign contract")
    return result


def _checked_source(path: Path, record: dict, label: str) -> None:
    with Path(path).open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != record["sha256"]:
        raise SoylentCampaignError(f"{label} is not the pinned canonical donor")


def _rebuild(packed: bytes, components: list[bytes], changed=(5,)) -> bytes:
    result = build_field_preserving(packed, components, changed, compact_changed=True)
    if [part.data for part in parse_field(result).parts] != components:
        raise SoylentCampaignError("Campaign field failed its component round trip")
    return result


def _patch_at(editor: AtelScript, pc: int, before: bytes, after: bytes) -> AtelScript:
    if len(before) != len(after) or editor.bytecode[pc:pc + len(before)] != before:
        raise SoylentCampaignError(f"Guarded Soylent instruction changed at {pc:04X}")
    data = bytearray(editor.to_bytes())
    offset = editor.bytecode_offset + pc
    data[offset:offset + len(before)] = after
    return AtelScript(data)


def _completion() -> bytes:
    # This is the original successful Sufal outcome. Field618 still owns its
    # native heals, roster cleanup, aftermath and next Anima episode.
    return (b"\x87\x07\x81" + set_variable_s16(PHASE, 2)
            + md._change_field(618, 1) + b"\x5B")


def _legacy_generation_save_entry(editor: AtelScript, walkmesh: bytes) -> AtelScript:
    # Retail pre-Sufal cards save0054=2. Continue copies it to0002 before
    # native PC initialization; changing0054 in the new room is too late to
    # repair this load. Alias only that old cinematic arrival to the existing
    # playable entrance. No quest flags, player records or progress are seeded.
    if editor.bytecode[1:8] != SAFE_SAVE_ENTRY:
        raise SoylentCampaignError("Generation safe save entrance changed")
    triangles = soylent_base._walkmesh_layer(walkmesh, 0)
    triangle_offset, = struct.unpack_from("<I", walkmesh, 0x18)
    material_offset, = struct.unpack_from("<I", walkmesh, 0x14)
    material = struct.unpack_from("<7H", walkmesh, triangle_offset + 15 * 14)[6]
    if (not soylent_base._point_inside_triangle((-700, -136), triangles[15])
            or any(vertex[1] != 0 for vertex in triangles[15])
            or struct.unpack_from("<I", walkmesh, material_offset + material * 4)[0] != 0):
        raise SoylentCampaignError("Generation legacy save arrival left ordinary floor")
    return _patch_at(editor, 1 + 7 * LEGACY_SAVE_PARAMETER, LEGACY_SAVE_ENTRY, SAFE_SAVE_ENTRY)


def _patch_story(packed: bytes) -> tuple[bytes, dict]:
    components = [part.data for part in parse_field(packed).parts]
    original = AtelScript(components[5])
    if original.get_script_pointer(6, 1) != STORY_DIRECTOR:
        raise SoylentCampaignError("Retail Soylent entry director changed")
    r = md._RoutineBuilder(original.bytecode_size)
    r.jump_if_not_equal(PHASE, 2, "initialize")
    r.emit(_completion())
    r.label("initialize")
    r.jump_if_not_equal(PHASE, 0, "resume")
    for operand, value in INITIAL_WORDS.items():
        r.emit(set_variable_s16(operand, value if value < 0x8000 else value - 0x10000))
    r.emit(set_variable_s16(PHASE, 1))
    r.label("resume")
    # Native673 has already loaded Fei/Elly/Sword Citan and Gear11. Restrict
    # selection for this mission without touching any live character record.
    for character in range(11):
        r.emit(b"\xFE\x3B" + md._immediate(character))
    for character in (0, 1, 9):
        r.emit(b"\xFE\x3A" + md._immediate(character)
               + b"\xFE\x9F\x00" + md._immediate(character))
    r.emit(md._change_field(623, 0) + b"\x5B")
    pc = original.append_raw_routine(r.finish())
    editor = _patch_at(original, STORY_HOOK, STORY_PREIMAGE, md._jump(pc) + b"\x5B\x5B")
    components[5] = editor.to_bytes()
    return _rebuild(packed, components), {
        "field": STORY_FIELD, "resource": STORY_RESOURCE, "hook_pc": STORY_HOOK,
        "entry_pc": pc, "native_party": [0, 1, 9], "native_citan_gear": 11,
        "preserved_original_cutscene_and_components": True,
    }


def _isolate_script(script: bytes, edits: list[dict]) -> bytes:
    original = AtelScript(script)
    data = bytearray(script)
    seen = set()
    for edit in edits:
        pc, operand_pc = edit["pc"], edit["operand_pc"]
        before = bytes.fromhex(edit["before"])
        old, new = edit["old_variable"], edit["new_variable"]
        slots = set()
        if before and before[0] == 2 and len(before) == 8:
            slots = {offset for offset, mask in ((1, 0x80), (3, 0x40)) if not before[5] & mask}
        elif before and before[0] in (0x35, 0x38, 0x3E, 0x3A, 0x3B) and len(before) == 6:
            slots = {1}
            if before[0] in (0x35, 0x38, 0x3E) and not before[5] & 0x40:
                slots.add(3)
        if (LEGACY_VARIABLES.get(old) != new or operand_pc in seen
                or original.bytecode[pc:pc + len(before)] != before
                or operand_pc - pc not in slots
                or original.bytecode[operand_pc:operand_pc + 2] != struct.pack("<H", old)):
            raise SoylentCampaignError(f"Soylent operand contract changed at {operand_pc:04X}")
        seen.add(operand_pc)
        struct.pack_into("<H", data, original.bytecode_offset + operand_pc, new)
    return bytes(data)


def _append_record(editor: AtelScript, dialogue: bytes, field: int) -> tuple[AtelScript, bytes, dict]:
    entity, slot, native_pc, bit, text = DISCOVERY_RECORDS[field]
    if editor.get_script_pointer(entity, slot) != native_pc:
        raise SoylentCampaignError(f"Field {field} discovery control changed")
    blocks = parse_dialogue(dialogue).blocks
    record_id = len(blocks)
    specs = [DialogueBlockSpec(block.block_id, block.width, block.height, block.text) for block in blocks]
    specs.append(DialogueBlockSpec(record_id, 58, 5, text))
    result = encode_dialogue(specs)
    if soylent._campaign_dialogue_layout_issues(parse_dialogue(result).blocks[-1]):
        raise SoylentCampaignError("Campaign discovery text exceeds its native grid")
    r = md._RoutineBuilder(editor.bytecode_size)
    r.jump_if_bit_clear(STATE, 1 << bit, "read")
    r.emit(md._jump(native_pc))
    r.label("read")
    r.emit(b"\x33\xFE\x54")
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())
    r.emit(b"\xFE\x0D\xFC\x80\xF5" + md._u16(record_id) + b"\x01\x9C")
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())
    r.emit(set_var_bit(STATE, bit) + md._jump(native_pc))
    wrapper = editor.append_and_repoint(entity, slot, r.finish())
    return editor, result, {"field": field, "entity": entity, "slot": slot,
                            "pc": wrapper, "native_action_pc": native_pc,
                            "dialogue_id": record_id, "seen_bit": bit, "text": text}


def _patch_room(item, record: dict) -> tuple[bytes, dict]:
    _checked(item.bundle, record["prepared_bundle"], f"Canonical field {record['field']}")
    components = [part.data for part in parse_field(item.bundle).parts]
    _checked(components[5], record["prepared_script"], "Canonical Soylent script")
    components[5] = _isolate_script(components[5], record["legacy_variable_edits"])
    editor = AtelScript(components[5])
    field, changed = record["field"], [5]
    report = {"field": field, "legacy_operands_isolated": len(record["legacy_variable_edits"])}
    if field == 623:
        if editor.get_script_pointer(0, 1) != ARRIVAL_PC:
            raise SoylentCampaignError("Canonical Soylent arrival director changed")
        after = ARRIVAL_PREIMAGE[:3] + md._u16(STORY_FIELD) + ARRIVAL_PREIMAGE[5:]
        editor = _patch_at(editor, ARRIVAL_PC, ARRIVAL_PREIMAGE, after)
        report["arrival_previous_field"] = STORY_FIELD
    elif field == 622:
        editor = _legacy_generation_save_entry(editor, components[1])
        completion_pc = editor.append_raw_routine(_completion())
        editor = _patch_at(editor, FINALE_COMMIT_PC, FINALE_COMMIT_PREIMAGE, md._jump(completion_pc))
        # A completed campaign save/resume cannot strand the player at the
        # standalone endpoint. Active/pending saves run the unchanged director.
        original_update = editor.get_script_pointer(0, 1)
        r = md._RoutineBuilder(editor.bytecode_size)
        r.jump_if_not_equal(PHASE, 2, "normal")
        r.emit(_completion())
        r.label("normal")
        r.emit(md._jump(original_update))
        editor.append_and_repoint(0, 1, r.finish())
        report.update(completion_pc=completion_pc, normal_update_pc=original_update,
                      game_progress=0x0107, original_return=[618, 1],
                      legacy_save_arrival={"parameter": LEGACY_SAVE_PARAMETER,
                                           "entry": list(struct.unpack("<hhBBB", SAFE_SAVE_ENTRY)),
                                           "triangle": 15, "quest_flags_seeded": False})
    if field in DISCOVERY_RECORDS:
        editor, components[7], discovery = _append_record(editor, components[7], field)
        report["discovery"] = discovery
        changed.append(7)
    components[5] = editor.to_bytes()
    result = _rebuild(item.bundle, components, changed)
    report.update(sha256=_sha(result), changed_components=changed)
    return result, report


def prepare_soylent_campaign(
    read: Callable[[int], bytes], *, donor_disc: Path, base_disc: Path,
    replacements: Mapping[int, bytes] | None = None,
) -> tuple[dict[int, bytes], dict]:
    """Return checked retail-campaign replacements without changing media."""
    contract = _load_contract()
    current = dict(replacements or {})
    if set(current) & OWNED_RESOURCES:
        raise SoylentCampaignError("Soylent resources overlap prior campaign replacements")
    _checked_source(Path(base_disc), contract["sources"]["base_disc"], "Soylent V166 base")
    _checked_source(Path(donor_disc), contract["sources"]["donor_disc"], "Soylent Disc1 donor")
    for record in contract["retail_resources"]:
        _checked(read(record["canonical_id"]), record, f"Retail resource {record['canonical_id']}")
    # Content-only preparation is still guarded by the unmodified canonical
    # V241 output contract. Normal retail combat dependencies must match too.
    combat = {canonical: read(canonical) for canonical in soylent.CLINIC_SECURITY_NORMALIZED_CD2_RESOURCES}
    fields, donors, title = soylent.prepare_campaign(
        Path(base_disc), Path(donor_disc), include_title=False, clinic_resource_overrides=combat)
    if title:
        raise SoylentCampaignError("Content-only Soylent unexpectedly supplied a title")
    records = {row["field"]: row for row in contract["fields"]}
    result, reports = {}, []
    for item in (*fields, *donors):
        identity = item.spec.identity if hasattr(item, "spec") else item.identity
        result[identity.bundle_id], report = _patch_room(item, records[identity.scene])
        reports.append(report)
        if identity.scene in ANNEX_FIELDS:
            result[identity.graphics_id] = item.graphics
        elif item.graphics != read(identity.graphics_id):
            raise SoylentCampaignError("Original facility graphics differ from retail")
    result[STORY_RESOURCE], story_report = _patch_story(read(STORY_RESOURCE))
    if set(result) != OWNED_RESOURCES:
        raise SoylentCampaignError("Soylent replacement whitelist changed")
    current.update(result)
    return current, {
        "format": "xenogears-soylent-campaign-audit-v1",
        "authorship": "Canon-conscious fan reconstruction; not recovered developer content",
        "story": story_report, "rooms": sorted(reports, key=lambda row: row["field"]),
        "owned_resources": sorted(result), "allocated_resources": [],
        "native_party": [0, 1, 9], "normal_combat": True,
        "battle_resources_replaced": [], "standalone_title_or_player_state_installed": False,
        "private_state_words": [PHASE, *INITIAL_WORDS],
        "mass_driver_state_untouched": True,
        "original_618_aftermath_heals_and_cleanup_unchanged": True,
        "runtime_status": "untested",
    }
