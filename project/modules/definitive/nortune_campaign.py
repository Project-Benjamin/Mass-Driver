"""A short playable Nortune arrival before the unchanged Yggdrasil IV event.

The preparation maps use checked native assets and the live Fei roster.
They add no battle, reward, save format or recovered-developer-content claim.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
import hashlib
import json
from pathlib import Path

from modules.definitive.build import RetailDisc
from modules.definitive import nisan_campaign as room, merkava_campaign
from modules.mass_driver import build as md
from shared.tools.atel_primitives import set_var_bit
from shared.tools.xgatel import (AtelScript as DecodedScript, load_native_metadata,
                                reachable_instructions, variable_operands)
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


CONTRACT = Path(__file__).with_name("content") / "nortune_campaign.json"
STATE = 0x03CC
STARTED, BOARDED, COMMITTED = range(3)
STORY_RESOURCE = 1842
STORY_HOOKS = (0x0740, 0x0DC4)
SOURCE_TO_CLONE = {195: 114, 290: 115}
SOURCE_DISCS = {195: 1, 290: 2}
OWNED_RESOURCES = frozenset({834, 835, 836, 837, STORY_RESOURCE})
PROTECTED_RESOURCES = frozenset({996, 997, 1002, 1003, 1186, 1187})
NO_ENCOUNTERS = bytes.fromhex("F7 00 80 00 80")
OPERATION_MUSIC = 0x3A
CITY_CAMERA_DISTANCE = 0x1600  # 5632; preserve native195 focal0x400 (1024).
NATIVE_CITY_GEOMETRY = bytes.fromhex("A0 01 80 23 80 00 84")
NATIVE_CITY_CAMERA = bytes.fromhex("9D 00 96 00")
CITY_ENTRY = md.FieldEntryAddition(-25, -1160, 0, 4, 0)
CITY_RETURN = md.FieldEntryAddition(-25, -1810, 0, 4, 0)
TEXT = {
    "guard": 'Imperial City Guard\n"The north gate leads to\nthe Central District.\nYour escort is waiting\nthere."<Close>',
    "boarding_guard": 'Imperial City Guard\n"I\'ll take you to the\nYggdrasil. Are you ready?"<Close>',
    "board": "Go to the Yggdrasil?\nYes\nNot yet<Close>",
    "sigurd": 'Sigurd\n"The crew is at their\nstations. The young\nmaster is waiting."<Close>',
    "begin": "Begin the operation?\nYes\nNot yet<Close>",
    "operator": "All stations are\nstanding by.<Close>",
}


class NortuneCampaignError(ValueError):
    """A retail asset or a permitted earlier composition changed."""


def _checked(data: bytes, record: dict, label: str) -> None:
    if len(data) != record["size"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise NortuneCampaignError(f"{label} differs from its checked preimage")


def _prior_variants(original: bytes) -> dict[str, bytes]:
    # Both helpers belong to this module. Compare complete results, rather
    # than granting an arbitrary earlier caller permission to append ATEL.
    nisan, _ = room._story(original)
    merkava, _ = merkava_campaign._story(original, original)
    both, _ = merkava_campaign._story(original, nisan)
    return {"native": original, "nisan": nisan,
            "merkava": merkava, "nisan_merkava": both}


def _story(original: bytes, current: bytes, contract: dict) -> tuple[bytes, dict]:
    variants = _prior_variants(original)
    permitted = {row["kind"]: row for row in contract["allowed_prior_variants"]}
    if set(permitted) != set(variants):
        raise NortuneCampaignError("Nortune prior composition contract changed")
    for kind, data in variants.items():
        _checked(data, permitted[kind], f"Earlier {kind} story composition")
    selected = next((kind for kind, data in variants.items() if data == current), None)
    if selected is None:
        raise NortuneCampaignError("Nortune rejects an unknown prior story replacement")
    parts = [part.data for part in parse_field(current).parts]
    editor = AtelScript(parts[5])
    r = md._RoutineBuilder(editor.bytecode_size)
    r.jump_if_bit_clear(STATE, 1 << COMMITTED, "approach")
    # Committed means that the operation was requested, never that it won.
    # Even an unusual saved resume still runs the native event and battle.
    r.emit(md._change_field(198, 8) + b"\x5B")
    r.label("approach")
    r.emit(set_var_bit(STATE, STARTED))
    r.jump_if_bit_clear(STATE, 1 << BOARDED, "city")
    r.emit(md._change_field(115, 0) + b"\x5B")
    r.label("city")
    r.emit(md._change_field(114, 0) + b"\x5B")
    gate = editor.append_raw_routine(r.finish())
    for pc in STORY_HOOKS:
        editor = room._patch(editor, pc, bytes.fromhex("98 C6 80 08 80"),
                             md._jump(gate) + b"\x5B\x5B")
    parts[5] = editor.to_bytes()
    return room._rebuild(current, parts, (5,)), {
        "field": 618, "resource": STORY_RESOURCE,
        "entry_hook_pcs": list(STORY_HOOKS), "gate_pc": gate,
        "prior_variant": selected, "original_save_parameter": 11,
        "native_event": [198, 8], "native_battle": 8,
        "native_return": [618, 0], "committed_is_not_victory": True}


def _append_text(data: bytes) -> tuple[bytes, dict[str, int]]:
    old = parse_dialogue(data).blocks
    ids = {key: len(old) + index for index, key in enumerate(TEXT)}
    specs = [DialogueBlockSpec(b.block_id, b.width, b.height, b.text) for b in old]
    specs += [DialogueBlockSpec(ids[key], 54, 5, text) for key, text in TEXT.items()]
    result = encode_dialogue(specs)
    if [b.payload for b in parse_dialogue(result).blocks[:len(old)]] != [b.payload for b in old]:
        raise NortuneCampaignError("Original Nortune/bridge dialogue changed")
    return result, ids


def _director(pc: int) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(md._play_music(OPERATION_MUSIC) + md._wait()
           + bytes.fromhex("F1 01 80 00 80 00 80 00 80 1E 80")
           + md._wait(30) + b"\xFE\x53")
    r.label("idle")
    r.emit(md._wait())
    r.jump("idle")
    return r.finish()


def _choice(pc: int, blocks: dict[str, int], *, actor: int, speech: str,
            prompt: str, bit: int, destination: int, portrait: int = 0xFC) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(b"\x33\xFE\x54\x6F\xFF\xFE\x0D" + md._immediate(portrait))
    room._window(r, blocks[speech], actor)
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())
    r.emit(bytes.fromhex("FE 0D FC 80 D2") + md._u16(blocks[prompt])
           + bytes.fromhex("00 A9 12 9C"))
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())
    r.jump_if_not_equal(0x0014, 1, "wait")
    r.emit(set_var_bit(STATE, bit))
    if destination == 115:
        # An escort/travel cut from the city, not an adjacent bridge door.
        r.emit(bytes.fromhex("B4 01 80") + md._wait(30))
    r.emit(md._change_field(destination, 0 if destination == 115 else 8) + b"\x5B")
    r.label("wait")
    r.emit(b"\xFE\x53\x00")
    return r.finish()


def _arrival(editor: AtelScript, parameter: int, expected: md.FieldEntryAddition,
             target: md.FieldEntryAddition) -> AtelScript:
    if md._read_field_entry(editor.to_bytes(), parameter) != expected:
        raise NortuneCampaignError("Native approach arrival changed")
    return room._patch(editor, 1 + 7 * parameter, md._pack_field_entry(expected),
                       md._pack_field_entry(target))


def _clone(source: bytes, field: int) -> tuple[bytes, dict]:
    parts = [part.data for part in parse_field(source).parts]
    editor = AtelScript(parts[5])
    if field == 195:
        if editor.bytecode[0x0055:0x0060] != NATIVE_CITY_GEOMETRY + NATIVE_CITY_CAMERA:
            raise NortuneCampaignError("Native Nortune street camera changed")
        if editor.bytecode[0x00D7:0x00E2] != bytes.fromhex("16 00 80 FE 0D 00 80 21 C0 80 00"):
            raise NortuneCampaignError("Native Nortune on-foot initialization changed")
        editor = _arrival(editor, 0, md.FieldEntryAddition(-757, 795, 0, 0xFF, 0xFF), CITY_ENTRY)
        editor = _arrival(editor, 1, md.FieldEntryAddition(-216, -1164, 0, 0xFF, 0xFF), CITY_RETURN)
        room._ordinary_routes(parts[1], (CITY_ENTRY.x, CITY_ENTRY.z),
                              [(-60, -1130), (-25, -1970), (CITY_RETURN.x, CITY_RETURN.z)])
    else:
        editor = _arrival(editor, 0, md.FieldEntryAddition(0, 640, 0, 0xFF, 0xFF),
                          md.FieldEntryAddition(0, 640, 0, 4, 4))
        room._ordinary_routes(parts[1], (0, 640), [(-8, 65)])
    room._reset_scripts(editor)
    # F7(0,0), unlike inherited opcode14's name, actually empties the
    # native scheduler. The existing encounter component stays byte-exact.
    init = bytes.fromhex("BC 2A FE 99 01 FE 42 00 80") + NO_ENCOUNTERS
    if field == 195:
        # Human-scale ordinary A Block presentation, not the198 miniature.
        init += NATIVE_CITY_GEOMETRY + NATIVE_CITY_CAMERA
    else:
        init += bytes.fromhex("A0 00 80 16 80 00 82")
    editor.append_and_repoint(0, 0, init + b"\x00")
    editor.append_and_repoint(1, 0, bytes.fromhex("16 00 80 FE 0D 00 80")
                             + (bytes.fromhex("21 C0 80") if field == 195 else b"") + b"\x00")
    editor.append_and_repoint(1, 1, b"\xA7\x00")
    director = 2 if field == 195 else 13
    editor.append_and_repoint(director, 1, _director(editor.bytecode_size))
    parts[7], blocks = _append_text(parts[7])
    active = [0, 1, director]
    if field == 195:
        editor.append_and_repoint(3, 0, room._npc_init(5, -25, -2062, 0))
        editor.append_and_repoint(3, 2, _choice(editor.bytecode_size, blocks,
            actor=3, speech="boarding_guard", prompt="board", bit=BOARDED, destination=115))
        editor.append_and_repoint(6, 0, room._npc_init(5, -140, -1130, 3))
        editor.append_and_repoint(6, 2, room._simple_talk(editor.bytecode_size, blocks["guard"]))
        active += [3, 6]
    else:
        editor.append_and_repoint(12, 0, room._npc_init(10, -8, 8, 4))
        editor.append_and_repoint(12, 2, _choice(editor.bytecode_size, blocks,
            actor=12, speech="sigurd", prompt="begin", bit=COMMITTED,
            destination=198, portrait=27))
        editor.append_and_repoint(15, 0, room._npc_init(5, 227, 320, 4))
        editor.append_and_repoint(15, 2, room._simple_talk(editor.bytecode_size, blocks["operator"]))
        # Checked native southern doorway geometry/collision; retire its
        # old plot camera and destination handling, retain its physical actor.
        original = AtelScript(parts[5])
        before = bytes.fromhex("BC 19 00 00 BC 02 C0 F8 00 00 20 F8 03 04 00 18 14 14 28 00 00")
        pc = original.get_script_pointer(40, 0)
        if original.bytecode[pc:pc + len(before)] != before:
            raise NortuneCampaignError("Native bridge exit actor changed")
        editor.set_script_pointer(40, 0, pc)
        editor.append_and_repoint(40, 2, b"\xFE\x54" + md._change_field(114, 1) + b"\x5B")
        active += [12, 15, 40]
    parts[5] = editor.to_bytes()
    basic, extended = load_native_metadata()
    decoded, warnings = reachable_instructions(DecodedScript(parts[5]), basic, extended)
    if warnings:
        raise NortuneCampaignError(f"Nortune clone {field} has undecoded reachable code: {warnings}")
    operands = sorted({value & ~1 for ins in decoded.values()
                       for _, value in variable_operands(ins) if value < 0x400})
    if set(operands) - {0x0014, STATE}:
        raise NortuneCampaignError(f"Nortune clone has an unexpected global operand: {operands}")
    result = room._rebuild(source, parts, (5, 7))
    return result, {"source_field": field, "field": SOURCE_TO_CLONE[field],
        "active_script_actors": sorted(active), "changed_components": [5, 7],
        "blocks": blocks, "reachable_global_operands": operands,
        "new_party_or_record_import": False, "native_on_gear_slot0_cleared": True,
        "native_representation_writes": {"kernel_offset_0x22B1": 0,
            "field_variables": {"0x002A": SOURCE_TO_CLONE[field], "0x002C": 0, "0x002E": 0}},
        "native_encounter_timer_and_count": [0, 0], "native_save_disabled": True,
        "native_operation_music": OPERATION_MUSIC,
        "native_street_camera_distance": CITY_CAMERA_DISTANCE if field == 195 else None,
        "authored_street_arrivals": [[CITY_ENTRY.x, CITY_ENTRY.z], [CITY_RETURN.x, CITY_RETURN.z]] if field == 195 else None,
        "header_models_graphics_sprites_walkmesh_encounters_preserved": True}


def prepare_nortune_campaign(read: Callable[[int], bytes],
        replacements: Mapping[int, bytes] | None = None, *,
        donor_disc: Path) -> tuple[dict[int, bytes], dict]:
    """Compose only checked source assets and four exact earlier story variants."""
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if (contract.get("format") != "xenogears-nortune-campaign-contract-v2"
            or contract.get("state", {}).get("word") != "03CC"
            or set(contract.get("owned_resources", ())) != OWNED_RESOURCES
            or contract.get("native_encounter_initialization") != NO_ENCOUNTERS.hex()
            or contract.get("city_camera", {}).get("source_hex") != NATIVE_CITY_CAMERA.hex()
            or contract.get("city_camera", {}).get("source_distance") != CITY_CAMERA_DISTANCE
            or contract.get("city_camera", {}).get("entry_camera_byte") != CITY_ENTRY.camera_direction
            or {r["resource"] for r in contract.get("protected_original_resources", ())} != PROTECTED_RESOURCES):
        raise NortuneCampaignError("Unsupported Nortune campaign contract")
    current = dict(replacements or {})
    if current.keys() & (OWNED_RESOURCES - {STORY_RESOURCE} | PROTECTED_RESOURCES):
        raise NortuneCampaignError("Nortune target or protected source resources overlap earlier edits")
    for record in contract["protected_original_resources"]:
        _checked(read(record["resource"]), record, "Protected Nortune/bridge source")
    native_event = AtelScript(parse_field(read(1002)).parts[5].data)
    if native_event.bytecode[0x007D:0x0080] != md._play_music(OPERATION_MUSIC):
        raise NortuneCampaignError("Native Nortune operation music cue changed")
    with Path(donor_disc).open("rb") as stream:
        donor_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    if donor_hash != contract["donor_disc_sha256"]:
        raise NortuneCampaignError("Nortune requires the checked clean USA Disc1 donor")
    donor = RetailDisc(Path(donor_disc), 1)
    result, reports = {}, []
    for record in contract["fields"]:
        field, target = record["source_field"], record["target_field"]
        if (SOURCE_TO_CLONE.get(field) != target
                or record.get("source_disc") != SOURCE_DISCS[field]
                or record["source_bundle"]["resource"] != 606 + 2*field
                or record["source_graphics"]["resource"] != 607 + 2*field
                or record["target_bundle"]["resource"] != 606 + 2*target
                or record["target_graphics"]["resource"] != 607 + 2*target):
            raise NortuneCampaignError("Nortune source/clone mapping changed")
        source_read = donor.read if SOURCE_DISCS[field] == 1 else read
        bundle, graphics = source_read(606 + 2*field), source_read(607 + 2*field)
        _checked(bundle, record["source_bundle"], f"Native field{field}")
        _checked(graphics, record["source_graphics"], f"Native graphics{field}")
        for name in ("target_bundle", "target_graphics"):
            _checked(read(record[name]["resource"]), record[name], f"Nortune {name}")
        result[606 + 2*target], report = _clone(bundle, field)
        result[607 + 2*target] = graphics
        reports.append(report)
    original = read(STORY_RESOURCE)
    _checked(original, contract["story"]["source"], "Original Nortune story boundary")
    result[STORY_RESOURCE], story = _story(original, current.get(STORY_RESOURCE, original), contract["story"])
    if set(result) != OWNED_RESOURCES or len(reports) != 2:
        raise NortuneCampaignError("Nortune resource whitelist changed")
    current.update(result)
    return current, {"format": "xenogears-nortune-campaign-audit-v1",
        "authorship": "Authored source-conscious reconstruction; not recovered developer content",
        "story": story, "rooms": reports, "owned_resources": sorted(result),
        "disc1_donor_sha256": donor_hash,
        "allocated_resources": [], "private_state_words": [STATE],
        "normal_combat": True, "new_preparation_encounters": False,
        "native_battle_and_original_aftermath_preserved": True,
        "standalone_title_or_player_state_installed": False, "runtime_status": "untested"}
