"""Playable retail Mahanon wreck investigation and earned Razael records.

Only two native Disc2 scripts/dialogue streams change. Bosses, graphics,
private scenes and live player records remain owned by the original game.
This authored reconstruction has no implied native runtime acceptance.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
import hashlib
import json
from pathlib import Path
import struct

from modules.definitive import nisan_campaign as room
from modules.mass_driver import build as md
from shared.tools.atel_primitives import set_variable_s16, set_var_bit
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


CONTRACT = Path(__file__).with_name("content") / "mahanon_campaign.json"
FIELDS = frozenset({653, 655})
OWNED_RESOURCES = frozenset({1912, 1916})
STATE = 0x03D6
ASSESSED, ARRIVED, SYSTEMS_READ, CAPTURE = range(4)
# Field-local words; checked absent from both original room scripts.
FREE, REQUEST = 0x04A0, 0x04A2
DESCENT = (0, -250)
WRECK_NATIVE_ENTRY = md.FieldEntryAddition(1324, -2400, 0, 0xFF, 0xFF)
WRECK_VISIBLE_ENTRY = md.FieldEntryAddition(0, -2200, 0, 0, 4)
CITAN_POSITION = (-1300, 350)
PREP_MENU = 0x01E0
DEUS_TRANSITION = bytes.fromhex("12 8E C2 00 80 00 80 20 80 5B")
RZ_DIRECTOR, RZ_INTRO, RZ_PRESENTATION, RZ_RESUME = 21, 0x06DE, 0x074B, 0x07F7
RZ_CAST = {1: 0, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8}
RZ_CAST_LOCALS = {1: 0x408, 3: 0x416, 4: 0x418, 5: 0x41A,
                  6: 0x41C, 7: 0x41E, 8: 0x420}
TEXT = {
    653: {
        "accident": 'Citan\n"There must have been an\naccident aboard this ship..."<Close>',
        "date": 'Citan\n"Judging from the wreckage,\nit happened about ten\nthousand years ago."<Close>',
        "ancestors": 'Fei\n"Then our ancestors could\nhave been its passengers?"<Close>',
        "inference": 'Citan\n"It is possible.\nLet us look farther inside."<Close>',
        "descend": "Go farther inside?\nYes\nNo<Close>",
    },
    655: {
        "computer": 'Citan\n"This must be Razael\'s Tree.\nThe entire cavern is\none giant computer."<Close>',
        "retrieve": 'Citan\n"Let me see what data\nI can retrieve."<Close>',
        "record": 'Citan\n"There is data on the\nweapon system here."<Close>',
        "choose": "Read the system data\nCheck the power source\nLeave it for now<Close>",
    },
}


class MahanonCampaignError(ValueError):
    """A retail preimage or bounded campaign contract changed."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _checked(data: bytes, record: dict, label: str) -> None:
    if len(data) != record["size"] or _sha(data) != record["sha256"]:
        raise MahanonCampaignError(f"{label} differs from its checked retail preimage")


def _append_text(data: bytes, field: int) -> tuple[bytes, dict[str, int]]:
    original = parse_dialogue(data).blocks
    specs = [DialogueBlockSpec(b.block_id, b.width, b.height, b.text) for b in original]
    blocks = {key: len(specs) + i for i, key in enumerate(TEXT[field])}
    specs.extend(DialogueBlockSpec(blocks[key], 58, 5, text) for key, text in TEXT[field].items())
    encoded = encode_dialogue(specs)
    if [b.payload for b in parse_dialogue(encoded).blocks[:len(original)]] != [b.payload for b in original]:
        raise MahanonCampaignError("Original Mahanon dialogue payload changed")
    return encoded, blocks


def _window(r: md._RoutineBuilder, block: int, portrait=0xFC) -> None:
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait()
           + b"\xFE\x0D" + md._immediate(portrait)
           + b"\xF5" + md._u16(block) + b"\x01\x9C")
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())


def _choice(r: md._RoutineBuilder, block: int, cursor=0x02) -> None:
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait()
           + bytes.fromhex("FE 0D FC 80 D2") + md._u16(block)
           + b"\x03\xA9" + bytes((cursor,)) + b"\x9C")
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait() + b"\xF4\x01")


def _release() -> bytes:
    # OP9A releases the cinematic camera. FE24 is only a party-coordinate
    # wait, and cannot substitute for this audited native tracking sequence.
    return md._historical_camera_release_body() + bytes.fromhex("FE 53")


def _descent(pc: int, blocks: dict[str, int]) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(b"\x33\xFE\x54")
    r.jump_if_bit_clear(STATE, 1 << ASSESSED, "assess")
    r.jump("choose")
    r.label("assess")
    for key, portrait in (("accident", 9), ("date", 9), ("ancestors", 0), ("inference", 9)):
        _window(r, blocks[key], portrait)
    r.emit(set_var_bit(STATE, ASSESSED))
    r.label("choose")
    _choice(r, blocks["descend"], 0x12)
    r.jump_if_not_equal(0x14, 1, "stay")
    # Exact native first-entry locks and preparation/member-change helper.
    # If the native helper returns, its next operation loads654. Native member
    # selection can instead reload653/1, which initializes the new live cast.
    # Neither path relies on late rebinding resolved PC actor identities.
    r.emit(bytes.fromhex("FE 9F 00 00 80 FE 9F 00 01 80")
           + b"\x05" + md._u16(PREP_MENU) + b"\x5A" + DEUS_TRANSITION)
    r.label("stay")
    r.emit(_release() + b"\x00")
    return r.finish()


def _wreck(source: bytes) -> tuple[bytes, dict]:
    parts = [p.data for p in parse_field(source).parts]
    old, editor = AtelScript(parts[5]), AtelScript(parts[5])
    room._ordinary_routes(parts[1], (WRECK_VISIBLE_ENTRY.x, WRECK_VISIBLE_ENTRY.z),
        [(1324, -2400), (0, -900), (-450, 400), (450, 400), DESCENT, (0, -310)])
    # The retail cinematic entrance hides the playable cast behind a wall on
    # both first entry and cold Continue. Keep all three native entry slots,
    # moving only their21 bytes to the connected corridor. Camera0 resolves
    # to orbit0x800 at AF9E6, not the derived view at AF98C. Native r6 measures
    # view-1536 after the original dolly, with the party visible at all0/1/2.
    for parameter in (0, 1, 2):
        parts[5] = md._replace_field_entry(parts[5], parameter,
                                         WRECK_NATIVE_ENTRY, WRECK_VISIBLE_ENTRY)
    editor = AtelScript(parts[5])
    parts[7], blocks = _append_text(parts[7], 653)
    # Retain native projection/dolly values; e0 becomes the model-less lower
    # passage interactor, on the existing descending walkmesh atY−110.
    controller = md._static_door_controller_init(*DESCENT, requires_facing=False,
                                                interaction_half_width=30)
    editor.append_and_repoint(0, 0, b"\xBC\x14" + old.bytecode[0x17:0x21] + controller[1:])
    editor.append_and_repoint(0, 2, _descent(editor.bytecode_size, blocks))
    for entity, selector in ((1, 0xFD), (2, 0xFE), (3, 0xFF)):
        editor.append_and_repoint(entity, 0, b"\x16" + md._immediate(selector)
                                  + b"\xFE\x0D" + md._immediate(selector) + b"\x00")
        editor.append_and_repoint(entity, 1, b"\xA7\x00")
    r = md._RoutineBuilder(editor.bytecode_size)
    r.emit(b"\xFE\x54" + _release()
           + bytes.fromhex("F1 01 80 00 80 00 80 00 80 1E 80") + md._wait(30))
    r.label("idle")
    r.emit(b"\x5A")
    r.jump("idle")
    director = editor.append_and_repoint(4, 1, r.finish())
    parts[5] = editor.to_bytes()
    return room._rebuild(source, parts, (5, 7)), {
        "field": 653, "resource": 1912, "blocks": blocks,
        "director_pc": director, "descent_pc": editor.get_script_pointer(0, 2),
        "descent_position": list(DESCENT), "native_preparation_pc": PREP_MENU,
        "native_save_context": "Unchanged retail preparation menu; exactr5 native Save/coldContinue653/2 passed; changed entrance framing needs fresh media QA",
        "native_member_change_reload_parameter": 1,
        "native_cold_continue_parameter": 2,
        "live_slot_selectors": [0xFD, 0xFE, 0xFF], "legacy_entry_parameters": [0, 1, 2],
        "visible_entry": {"x": 0, "z": -2200, "walkmesh": 0,
                          "camera_direction": 0, "actor_direction": 4},
        "entry_record_byte_whitelist": [1, 22],
        "geometry_and_native_gear_transition_preserved": True,
        "native_member_change_reloads_safe_entry_or_helper_returns_to_deus": True}


def _party_update(pc: int, original_pc: int) -> bytes:
    r = md._RoutineBuilder(pc)
    r.jump_if_not_equal(FREE, 1, "native")
    r.emit(b"\xA7\x00")
    r.label("native")
    r.emit(md._jump(original_pc))
    return r.finish()


def _records(pc: int, blocks: dict[str, int]) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(b"\x33")
    r.jump_if_not_equal(FREE, 1, "stop")
    r.emit(b"\xFE\x54\x6F\xFF")
    r.jump_if_bit_clear(STATE, 1 << SYSTEMS_READ, "identify")
    r.jump("choose")
    r.label("identify")
    _window(r, blocks["computer"], 2)
    r.label("choose")
    _window(r, blocks["record"], 2)
    _choice(r, blocks["choose"])
    # Choice0=system,1=power,2/cancel=leave. Keep the user's selection in
    # a local because later normal dialogue may change native choice0014.
    r.emit(bytes.fromhex("35 A4 04 14 00 00"))
    r.jump_if_equal(0x04A4, 0, "system")
    r.jump_if_not_equal(0x04A4, 1, "finish")
    r.jump_if_bit_clear(STATE, 1 << SYSTEMS_READ, "system")
    r.jump("power")
    r.label("system")
    for block in range(11, 16):
        _window(r, block)
    r.emit(set_var_bit(STATE, SYSTEMS_READ))
    r.jump_if_not_equal(0x04A4, 1, "finish")
    r.label("power")
    _window(r, 16)
    r.emit(set_variable_s16(REQUEST, 1) + b"\x00")
    r.label("finish")
    r.emit(_release())
    r.label("stop")
    r.emit(b"\x00")
    return r.finish()


def _arrival(pc: int, blocks: dict[str, int]) -> tuple[bytes, int]:
    r = md._RoutineBuilder(pc)
    r.jump_if_bit_clear(STATE, 1 << CAPTURE, "explore")
    r.jump("commit")
    r.label("explore")
    r.emit(bytes.fromhex("EF 03 80"))
    _window(r, blocks["retrieve"], 2)
    r.emit(bytes.fromhex("09 02 2E") + _release())
    idle = r.pc
    r.label("idle")
    r.jump_if_not_equal(REQUEST, 0, "commit")
    r.emit(b"\x5A")
    r.jump("idle")
    r.label("commit")
    r.emit(b"\xFE\x54" + set_var_bit(STATE, CAPTURE)
           + set_variable_s16(FREE, 0)
           # Original updates now position/freeze every present PC using the
           # native FE8B slot locals. Native Citan4 restores his operator pose.
           + bytes.fromhex("09 02 24") + md._wait(2)
           + bytes.fromhex("09 00 65"))
    # Native Citan5 advances0412 from0400 by8 to0C00, yielding once on
    # each step. Wait for that actual operator sequence, not a guessed delay.
    r.label("operator")
    r.jump_if_equal(0x0412, 0x0C00, "ready")
    r.emit(md._wait())
    r.jump("operator")
    r.label("ready")
    r.emit(md._jump(RZ_RESUME))
    return r.finish(), idle


def _razael(source: bytes) -> tuple[bytes, dict]:
    parts = [p.data for p in parse_field(source).parts]
    old, editor = AtelScript(parts[5]), AtelScript(parts[5])
    room._ordinary_routes(parts[1], (-216, 1885), [CITAN_POSITION, (-1300, 410)])
    parts[7], blocks = _append_text(parts[7], 655)
    # e0 runs before PC initialization. Canonical655 has only an arrival0
    # scene; make old Continue's saved parameter safe without inventing any
    # quest outcome or touching live records. Normalize the0054 context too;
    # native655's ordinary menu leaves File/Save disabled and adds no Cube.
    editor.append_and_repoint(0, 0, b"\xBC\x14"
        + set_variable_s16(2, 0) + set_variable_s16(0x54, 0)
        + set_variable_s16(FREE, 1) + set_variable_s16(REQUEST, 0)
        + md._jump(old.get_script_pointer(0, 0) + 1))
    for entity in RZ_CAST:
        editor.append_and_repoint(entity, 1,
            _party_update(editor.bytecode_size, old.get_script_pointer(entity, 1)))
    # Preserve native NPC0 Citan and his original operator scripts. Only his
    # free exploration pose/action is new; the restaging call uses native4.
    editor.append_and_repoint(2, 0, old.bytecode[0x205:0x20C]
                             + bytes.fromhex("18 18 18 64 00 00"))
    r = md._RoutineBuilder(editor.bytecode_size)
    r.jump_if_not_equal(FREE, 1, "native")
    r.emit(b"\x00")
    r.label("native")
    r.emit(md._jump(0x020D))
    editor.append_and_repoint(2, 1, r.finish())
    editor.append_and_repoint(2, 2, _records(editor.bytecode_size, blocks))
    editor.append_and_repoint(2, 14, b"\x19" + struct.pack("<hh", *CITAN_POSITION)
                             + bytes.fromhex("C0 1A 00 5F 05 2C FF 00"))
    presentation, idle = _arrival(editor.bytecode_size, blocks)
    presentation_pc = editor.append_raw_routine(presentation)
    editor = room._patch(editor, RZ_PRESENTATION, bytes.fromhex("D2 06 00 00 9C"),
                         md._jump(presentation_pc) + b"\x0E\x0E")
    # Keep the actual native appearance, not the retrospective announcement.
    editor = room._patch(editor, 0x086A, bytes.fromhex("D2 11 00 00 9C"),
                         md._jump(0x086F) + b"\x0E\x0E")
    r = md._RoutineBuilder(editor.bytecode_size)
    r.jump_if_bit_clear(STATE, 1 << ARRIVED, "first")
    r.jump("intro")
    r.label("first")
    # Exact native HP/MP/Gear restoration and Sword Citan withdrawal; never
    # rerun them when a655 state is resumed or a record is reopened. This
    # defensive branch does not establish a usable native655 Save service.
    r.emit(old.bytecode[0x06D7:0x06DE] + set_var_bit(STATE, ARRIVED))
    r.label("intro")
    r.emit(md._jump(RZ_INTRO))
    director = editor.append_and_repoint(RZ_DIRECTOR, 1, r.finish())
    parts[5] = editor.to_bytes()
    return room._rebuild(source, parts, (5, 7)), {
        "field": 655, "resource": 1916, "blocks": blocks, "director_pc": director,
        "presentation_pc": presentation_pc, "idle_pc": idle,
        "records_pc": editor.get_script_pointer(2, 2), "records_actor": 2,
        "citan_position": list(CITAN_POSITION), "native_resume_pc": RZ_RESUME,
        "native_heals_and_citan_withdrawal": old.bytecode[0x06D7:0x06DE].hex(),
        "systems_blocks": list(range(11, 16)), "power_block": 16,
        "actual_interruption_blocks": [18, 19, 20],
        "stored_record_montage_preserved": True,
        "records_use_player_triggered_native_dialogue": True,
        "native_save_context": "Original655 File/Save disabled; no Cube or655 native Save/coldContinue claimed",
        "legacy_zero_bank_continue_supported": True}


def prepare_mahanon_campaign(read: Callable[[int], bytes],
        replacements: Mapping[int, bytes] | None = None) -> tuple[dict[int, bytes], dict]:
    """Compose only checked native653/655 exploration into the campaign."""
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if (contract.get("format") != "xenogears-mahanon-campaign-contract-v1"
            or {record["field"] for record in contract["fields"]} != FIELDS):
        raise MahanonCampaignError("Unsupported Mahanon campaign contract")
    current = dict(replacements or {})
    if OWNED_RESOURCES & current.keys():
        raise MahanonCampaignError("Mahanon resources overlap earlier replacements")
    for record in contract["protected_resources"]:
        _checked(read(record["resource"]), record, f"Protected original resource{record['resource']}")
    result, rooms = {}, []
    try:
        for record in contract["fields"]:
            source = read(record["bundle_id"])
            _checked(source, record["bundle"], f"Native Mahanon field{record['field']}")
            _checked(read(record["graphics_id"]), record["graphics"], f"Native Mahanon graphics{record['field']}")
            result[record["bundle_id"]], report = (_wreck if record["field"] == 653 else _razael)(source)
            rooms.append(report)
    except room.NisanCampaignError as error:
        raise MahanonCampaignError(str(error)) from error
    if set(result) != OWNED_RESOURCES:
        raise MahanonCampaignError("Mahanon resource whitelist changed")
    current.update(result)
    return current, {"format": "xenogears-mahanon-campaign-audit-v1",
        "authorship": "Source-conscious fan reconstruction; not recovered developer content",
        "rooms": rooms, "owned_resources": sorted(result), "allocated_resources": [],
        "private_state_words": [STATE], "normal_combat": True,
        "new_random_battles": False, "protected_story_and_boss_resources_installed": False,
        "standalone_title_or_player_state_installed": False, "runtime_status": "untested"}
