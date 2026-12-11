"""A brief first response after the original mutation presentation.

Checked retail Nisan maps provide one patient transport and a local handoff.
The native presentation, cleanup, private scenes and live records remain owned
by the original campaign. This is authored connective content, not recovered
developer material or a claim of emulator acceptance.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping
import hashlib
import json
from pathlib import Path
import struct

from modules.definitive import nisan_campaign as room, nortune_campaign
from modules.definitive.build import RetailDisc
from modules.mass_driver import build as md
from modules.soylent_system import base as geometry
from modules.soylent_system.build import _campaign_dialogue_layout_issues
from shared.tools.atel_primitives import set_var_bit
from shared.tools.xgatel import (AtelScript as AuditScript, load_native_metadata,
                                reachable_instructions, variable_operands)
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


CONTRACT = Path(__file__).with_name("content") / "mutation_campaign.json"
STATE = 0x03CE
BRIEFED, READY, TRANSPORTED, HANDED_OVER, DEPARTED = range(5)
STORY_RESOURCE, STORY_HOOK = 1842, 0x06D9
STORY_PREIMAGE = bytes.fromhex("98 11 81 09 80")
SOURCE_TO_CLONE = {93: 116, 87: 117}
OWNED_RESOURCES = frozenset({838, 839, 840, 841, STORY_RESOURCE})
NO_ENCOUNTERS = nortune_campaign.NO_ENCOUNTERS
CAST = {93: {2: 0, 3: 1, 11: 9}, 87: {1: 0, 2: 1, 11: 9}}
PATIENT, WITNESS, INN_DOOR = 22, 23, 42
INN_PATIENT, ATTENDANT, STREET_DOOR = 16, 12, 18
ARRIVALS = {93: md.FieldEntryAddition(555, -1077, 1, 4, 2),
            87: md.FieldEntryAddition(164, 0, 0, 6, 6)}
POINTS = {
    93: {"arrival": (555, -1077), "patient": (620, -1000),
         "patient_approach": (560, -1000), "witness": (700, -1000),
         "witness_approach": (760, -1000), "transport_stage": (600, -1040),
         "door_approach": (555, -1077)},
    87: {"arrival": (164, 0), "patient": (80, 80),
         "patient_approach": (140, 80), "attendant": (60, -100),
         "attendant_approach": (120, -100), "door_approach": (157, -38)},
}
TEXT = {
    "fei_alarm": 'Fei\n"What\'s happening to him!?"<Close>',
    "citan_room": 'Citan\n"Fei, give him some room.\nCan you hear me?"<Close>',
    "patient": "My arm... I can't...\nPlease, don't leave me\nhere.<Close>",
    "elly_help": 'Elly\n"We won\'t.\nFei, help me take him\ninside the inn."<Close>',
    "help": "Help him inside?\nYes\nNot yet<Close>",
    "open_door": 'Elly\n"Fei, can you get the\ndoor? We\'ll bring him\nover."<Close>',
    "first_help": 'Fei\n"We can\'t leave him\nhere."<Close>',
    "witness": "He was all right just\na moment ago...\nWhat is happening to us?<Close>",
    "care_question": "Will I ever be the way\nI was before?<Close>",
    "care_answer": 'Elly\n"I don\'t know...\nBut we won\'t leave him\nalone."<Close>',
    "citan_assess": 'Citan\n"Do not try to walk yet.\nTell me where it hurts."<Close>',
    "attendant": "I'll stay with him.\nOthers went to an old\nfacility.<New>They'd heard the people\nthere could help them.<Close>",
    "fei_lead": 'Fei\n"Then we should go\nafter them."<Close>',
    "elly_handoff": 'Elly\n"Yes...\nPlease, look after him."<Close>',
    "attendant_repeat": "I'll stay with him.\nThe others went toward\nthe old facility.<Close>",
    "handoff_first": 'Citan\n"We must find someone\nto stay with him first."<Close>',
    "leave": "Leave for the facility?\nYes\nStay in Nisan<Close>",
}


class MutationCampaignError(ValueError):
    """A qualified source, route or earlier campaign composition changed."""


def _checked(data: bytes, record: dict, label: str) -> None:
    if len(data) != record["size"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise MutationCampaignError(f"{label} differs from its checked preimage")


def _prior_variants(original: bytes) -> dict[str, bytes]:
    variants = nortune_campaign._prior_variants(original)
    contract = json.loads(nortune_campaign.CONTRACT.read_text(encoding="utf-8"))["story"]
    for kind, data in tuple(variants.items()):
        variants[kind + "_nortune"], _ = nortune_campaign._story(original, data, contract)
    return variants


def _story(original: bytes, current: bytes, contract: dict) -> tuple[bytes, dict]:
    variants = _prior_variants(original)
    pins = {q["kind"]: q for q in contract["allowed_prior_variants"]}
    if set(pins) != set(variants):
        raise MutationCampaignError("Mutation prior composition whitelist changed")
    for kind, data in variants.items():
        _checked(data, pins[kind], f"Earlier {kind} story composition")
    selected = next((kind for kind, data in variants.items() if data == current), None)
    if selected is None:
        raise MutationCampaignError("Mutation rejects an unknown prior story composition")
    parts = [p.data for p in parse_field(current).parts]
    editor = AtelScript(parts[5])
    if editor.bytecode[0x06A3:0x06A6] != bytes.fromhex("09 1D 25"):
        raise MutationCampaignError("Original mutation presentation call changed")
    if hashlib.sha256(editor.bytecode[0x06B5:0x06D9]).hexdigest() != contract["cleanup_sha256"]:
        raise MutationCampaignError("Original pre-handoff cleanup changed")
    r = md._RoutineBuilder(editor.bytecode_size)
    r.jump_if_bit_clear(STATE, 1 << DEPARTED, "pending")
    r.emit(STORY_PREIMAGE + b"\x5B")
    r.label("pending")
    r.jump_if_bit_clear(STATE, 1 << TRANSPORTED, "street")
    r.emit(md._change_field(117, 0) + b"\x5B")
    r.label("street")
    r.emit(md._change_field(116, 0) + b"\x5B")
    gate = editor.append_raw_routine(r.finish())
    editor = room._patch(editor, STORY_HOOK, STORY_PREIMAGE, md._jump(gate) + b"\x5B\x5B")
    parts[5] = editor.to_bytes()
    return room._rebuild(current, parts, (5,)), {
        "field": 618, "hook_pc": STORY_HOOK, "gate_pc": gate,
        "prior_variant": selected, "native_return": [273, 9],
        "complete_original_presentation_and_cleanup_retained": True,
        "native_gp": 0x0102, "native_roster": [0, 9, 1], "native_final_bart_gear": 12}


def _ordinary_routes(walkmesh: bytes, layer: int, points: dict[str, tuple[int, int]]) -> dict:
    triangles = geometry._walkmesh_layer(walkmesh, layer)
    triangle_at, = struct.unpack_from("<I", walkmesh, 0x18 + layer * 8)
    materials_at, = struct.unpack_from("<I", walkmesh, 0x14)
    rows = [struct.unpack_from("<7H", walkmesh, triangle_at + n * 14) for n in range(len(triangles))]
    ordinary = {n for n, row in enumerate(rows)
                if struct.unpack_from("<I", walkmesh, materials_at + row[6] * 4)[0] == 0}
    starts = {n for n in ordinary if geometry._point_inside_triangle(points["arrival"], triangles[n])}
    reached, queue = set(starts), deque(starts)
    while queue:
        for neighbor in rows[queue.popleft()][3:6]:
            if neighbor in ordinary and neighbor not in reached:
                reached.add(neighbor); queue.append(neighbor)
    locations = {name: [n for n in reached if geometry._point_inside_triangle(point, triangles[n])]
                 for name, point in points.items()}
    if any(not hits for hits in locations.values()):
        raise MutationCampaignError("Mutation actor/approach is outside its connected ordinary floor")
    return {"layer": layer, "connected_ordinary_triangles": len(reached), "points": locations}


def _append_text(data: bytes) -> tuple[bytes, dict[str, int]]:
    old = parse_dialogue(data).blocks
    ids = {name: len(old) + n for n, name in enumerate(TEXT)}
    specs = [DialogueBlockSpec(b.block_id, b.width, b.height, b.text) for b in old]
    specs.extend(DialogueBlockSpec(ids[name], 54, 5, text) for name, text in TEXT.items())
    result = encode_dialogue(specs)
    blocks = parse_dialogue(result).blocks
    if [b.payload for b in blocks[:len(old)]] != [b.payload for b in old]:
        raise MutationCampaignError("Original donor dialogue changed")
    if any(_campaign_dialogue_layout_issues(b) for b in blocks[len(old):]):
        raise MutationCampaignError("Mutation dialogue exceeds its native grid")
    return result, ids


def _begin(r: md._RoutineBuilder) -> None:
    r.emit(b"\x33\xFE\x54")


def _choice(r: md._RoutineBuilder, block: int) -> None:
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())
    r.emit(bytes.fromhex("FE 0D FC 80 D2") + md._u16(block) + bytes.fromhex("00 A9 12 9C"))
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())


def _director(pc: int, field: int, blocks: dict[str, int]) -> bytes:
    r = md._RoutineBuilder(pc)
    _begin(r)
    r.emit(bytes.fromhex("F1 01 80 00 80 00 80 00 80 1E 80") + md._wait(30))
    if field == 93:
        r.jump_if_bit_clear(STATE, 1 << BRIEFED, "brief")
        r.jump("finish")
        r.label("brief")
        for name, actor in (("fei_alarm", 2), ("citan_room", 11),
                            ("patient", PATIENT), ("elly_help", 3)):
            room._window(r, blocks[name], actor)
        r.emit(set_var_bit(STATE, BRIEFED))
    r.label("finish")
    r.emit(b"\xFE\x53")
    # Slot1 restarts after STOP. Keep its initial FE54 from taking control
    # back every frame once the briefing has finished, including on reentry.
    r.label("idle")
    r.emit(md._wait())
    r.jump("idle")
    return r.finish()


def _patient_action(pc: int, blocks: dict[str, int]) -> bytes:
    r = md._RoutineBuilder(pc); _begin(r)
    r.jump_if_bit_clear(STATE, 1 << READY, "offer")
    room._window(r, blocks["open_door"], 3)
    r.jump("finish")
    r.label("offer")
    room._window(r, blocks["patient"], PATIENT)
    _choice(r, blocks["help"])
    r.jump_if_not_equal(0x0014, 1, "finish")
    r.emit(set_var_bit(STATE, READY))
    room._window(r, blocks["open_door"], 3)
    r.label("finish"); r.emit(b"\xFE\x53\x00")
    return r.finish()


def _street_door(pc: int, blocks: dict[str, int]) -> bytes:
    r = md._RoutineBuilder(pc); _begin(r)
    r.jump_if_bit_clear(STATE, 1 << TRANSPORTED, "patient")
    r.jump("enter")
    r.label("patient")
    r.jump_if_bit_clear(STATE, 1 << READY, "not_ready")
    r.emit(b"\x09" + bytes((PATIENT, 0x24)))
    r.emit(set_var_bit(STATE, TRANSPORTED))
    r.label("enter")
    # The checked native door model/helper owns its physical walk and opening.
    r.emit(bytes.fromhex("15 C4 01 1F 11 47 01") + md._immediate(117) + md._immediate(0) + b"\x5B")
    r.label("not_ready")
    room._window(r, blocks["first_help"], 2)
    r.emit(b"\xFE\x53\x00")
    return r.finish()


def _handoff(pc: int, blocks: dict[str, int]) -> bytes:
    r = md._RoutineBuilder(pc); _begin(r)
    r.jump_if_bit_clear(STATE, 1 << HANDED_OVER, "first")
    room._window(r, blocks["attendant_repeat"])
    r.jump("finish")
    r.label("first")
    for name, actor in (("attendant", ATTENDANT), ("fei_lead", 1), ("elly_handoff", 2)):
        room._window(r, blocks[name], actor)
    r.emit(set_var_bit(STATE, HANDED_OVER))
    r.label("finish"); r.emit(b"\xFE\x53\x00")
    return r.finish()


def _inn_exit(pc: int, blocks: dict[str, int]) -> bytes:
    r = md._RoutineBuilder(pc); _begin(r)
    r.jump_if_bit_clear(STATE, 1 << HANDED_OVER, "pending")
    _choice(r, blocks["leave"])
    r.jump_if_not_equal(0x0014, 1, "street")
    r.emit(set_var_bit(STATE, DEPARTED) + STORY_PREIMAGE + b"\x5B")
    r.label("pending"); room._window(r, blocks["handoff_first"], 11)
    r.label("street")
    r.emit(bytes.fromhex("15 C4 00 1F 11 47 00") + md._immediate(116) + md._immediate(6) + b"\x5B")
    return r.finish()


def _clone(source: bytes, field: int) -> tuple[bytes, dict]:
    parts = [p.data for p in parse_field(source).parts]
    original, editor = AtelScript(parts[5]), AtelScript(parts[5])
    for parameter in ((0, 6) if field == 93 else (0,)):
        old = md._read_field_entry(parts[5], parameter)
        expected = md.FieldEntryAddition(574, -2173, 1, 0xFF, 0) if field == 93 and parameter == 0 else (
            md.FieldEntryAddition(555, -1077, 1, 0xFF, 2) if field == 93 else md.FieldEntryAddition(164, 0, 0, 0xFF, 6))
        if old != expected: raise MutationCampaignError("Mutation native arrival changed")
        editor = room._patch(editor, 1 + parameter * 7, md._pack_field_entry(old), md._pack_field_entry(ARRIVALS[field]))
    routes = _ordinary_routes(parts[1], 1 if field == 93 else 0, POINTS[field])
    room._reset_scripts(editor)
    # Keep the exact native camera/screen prefix, stopping before old GP branches.
    start, end = (0x005C, 0x0070) if field == 93 else (0x0008, 0x0010)
    init = original.bytecode[start:end] + bytes.fromhex("FE 99 01") + NO_ENCOUNTERS + b"\x00"
    editor.append_and_repoint(0, 0, init)
    for actor, character in CAST[field].items():
        # Native logical9 portrait maps to the same asset as Citan2; source93
        # explicitly uses2 for this actor, so keep that original convention.
        portrait = 2 if character == 9 else character
        editor.append_and_repoint(actor, 0, b"\x16" + md._immediate(character)
                                  + b"\xFE\x0D" + md._immediate(portrait) + b"\x00")
        editor.append_and_repoint(actor, 1, b"\xA7\x00")
    parts[7], blocks = _append_text(parts[7])
    director = 1 if field == 93 else 0
    editor.append_and_repoint(director, 1, _director(editor.bytecode_size, field, blocks))
    if field == 93:
        r = md._RoutineBuilder(editor.bytecode_size)
        r.jump_if_bit_clear(STATE, 1 << TRANSPORTED, "present")
        r.emit(b"\x29\xFB\x00")
        r.label("present")
        r.emit(room._npc_init(2, *POINTS[93]["patient"]).replace(b"\x1A\x00", b"\x1A\x01", 1))
        editor.append_and_repoint(PATIENT, 0, r.finish())
        editor.append_and_repoint(PATIENT, 2, _patient_action(editor.bytecode_size, blocks))
        # Stop short of the player's native doorway approach. The ordinary
        # room transition then represents the assistance indoors; no actor has
        # to walk into the controlled Fei's collision volume.
        walk = b"\x4A" + struct.pack("<hh", *POINTS[93]["transport_stage"]) + b"\xC0\x00"
        editor.append_and_repoint(PATIENT, 4, walk)
        editor.append_and_repoint(WITNESS, 0, room._npc_init(3, *POINTS[93]["witness"], 6).replace(b"\x1A\x00", b"\x1A\x01", 1))
        editor.append_and_repoint(WITNESS, 2, room._simple_talk(editor.bytecode_size, blocks["witness"]))
        room._retain(editor, original, INN_DOOR, 0, 4, 5)
        editor.append_and_repoint(INN_DOOR, 2, _street_door(editor.bytecode_size, blocks))
        active = [0, 1, *CAST[field], PATIENT, WITNESS, INN_DOOR]
    else:
        editor.append_and_repoint(INN_PATIENT, 0, room._npc_init(0, *POINTS[87]["patient"], 6))
        r = md._RoutineBuilder(editor.bytecode_size); _begin(r)
        for name, actor in (("care_question", INN_PATIENT), ("care_answer", 2), ("citan_assess", 11)):
            room._window(r, blocks[name], actor)
        r.emit(b"\xFE\x53\x00")
        editor.append_and_repoint(INN_PATIENT, 2, r.finish())
        editor.append_and_repoint(ATTENDANT, 0, room._npc_init(1, *POINTS[87]["attendant"], 2))
        editor.append_and_repoint(ATTENDANT, 2, _handoff(editor.bytecode_size, blocks))
        room._retain(editor, original, STREET_DOOR, 0, 4, 5)
        editor.append_and_repoint(STREET_DOOR, 2, _inn_exit(editor.bytecode_size, blocks))
        active = [0, *CAST[field], INN_PATIENT, ATTENDANT, STREET_DOOR]
    parts[5] = editor.to_bytes()
    basic, extended = load_native_metadata()
    decoded, warnings = reachable_instructions(AuditScript(parts[5]), basic, extended)
    if warnings: raise MutationCampaignError(f"Mutation clone has unknown reachable code: {warnings}")
    globals_ = {v & ~1 for i in decoded.values() for _, v in variable_operands(i) if v < 0x400}
    if globals_ - {STATE, 0x0014}: raise MutationCampaignError(f"Unexpected mutation global operands: {globals_}")
    return room._rebuild(source, parts, (5, 7)), {
        "source_field": field, "field": SOURCE_TO_CLONE[field], "changed_components": [5, 7],
        "active_script_actors": sorted(set(active)), "blocks": blocks, "ordinary_floor": routes,
        "reachable_global_operands": sorted(globals_), "native_save_disabled": True,
        "inherited_foot_roster": [0, 9, 1], "new_encounters": False,
        "camera_byte": ARRIVALS[field].camera_direction,
        "camera_acceptance": "r12 native pad-rotation qualified; new-media arrival acceptance pending",
        "patient_bank": 2 if field == 93 else 0, "native_patient_animation": "idle/walk; no invented sitting or transformation"}


def prepare_mutation_campaign(read: Callable[[int], bytes], *, donor_disc: Path,
        replacements: Mapping[int, bytes] | None = None) -> tuple[dict[int, bytes], dict]:
    """Compose one checked incident after any exact permitted earlier chapters."""
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if (contract.get("format") != "xenogears-mutation-campaign-contract-v1"
            or contract.get("state", {}).get("word") != "03CE"
            or set(contract.get("owned_resources", ())) != OWNED_RESOURCES):
        raise MutationCampaignError("Unsupported mutation campaign contract")
    current = dict(replacements or {})
    if current.keys() & (OWNED_RESOURCES - {STORY_RESOURCE}):
        raise MutationCampaignError("Mutation targets overlap prior replacements")
    with Path(donor_disc).open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != contract["donor_disc_sha256"]:
            raise MutationCampaignError("Mutation requires the checked clean USA Disc1 donor")
    donor = RetailDisc(Path(donor_disc), 1)
    for record in contract["runtime_resources"]:
        _checked(read(record["resource"]), record, "Mutation native portrait/field runtime")
    result, reports = {}, []
    for record in contract["fields"]:
        field, target = record["source_field"], record["target_field"]
        if (SOURCE_TO_CLONE.get(field) != target
                or record["source_bundle"]["resource"] != 606 + 2 * field
                or record["source_graphics"]["resource"] != 607 + 2 * field
                or record["target_bundle"]["resource"] != 606 + 2 * target
                or record["target_graphics"]["resource"] != 607 + 2 * target):
            raise MutationCampaignError("Mutation source/clone mapping changed")
        bundle, graphics = donor.read(606 + 2 * field), donor.read(607 + 2 * field)
        _checked(bundle, record["source_bundle"], f"Mutation donor{field}")
        _checked(graphics, record["source_graphics"], f"Mutation graphics{field}")
        for key in ("target_bundle", "target_graphics"):
            _checked(read(record[key]["resource"]), record[key], f"Mutation {key}")
        result[606 + 2 * target], report = _clone(bundle, field)
        result[607 + 2 * target] = graphics
        reports.append(report)
    original = read(STORY_RESOURCE)
    _checked(original, contract["story"]["source"], "Original mutation story source")
    result[STORY_RESOURCE], story = _story(original, current.get(STORY_RESOURCE, original), contract["story"])
    if set(result) != OWNED_RESOURCES: raise MutationCampaignError("Mutation replacement whitelist changed")
    current.update(result)
    return current, {"format": "xenogears-mutation-campaign-audit-v1",
        "authorship": "Authored source-conscious first response; not recovered developer content",
        "story": story, "rooms": reports, "owned_resources": sorted(result),
        "allocated_resources": [], "private_state_words": [STATE],
        "normal_combat": True, "new_battles_or_rewards": False,
        "native_presentation_cleanup_and_private_chain_preserved": True,
        "standalone_title_or_player_state_installed": False, "runtime_status": "untested"}
