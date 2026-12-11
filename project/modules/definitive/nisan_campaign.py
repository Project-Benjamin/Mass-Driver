"""Replace the native relief recap with a small playable cathedral visit.

All maps, both stairs and the Cube come from checked USA retail Disc1. This
authored chapter preserves live player records and the original private Gazel
handoff; it does not assert recovered developer content or runtime acceptance.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
import hashlib
import json
from pathlib import Path
import struct

from modules.definitive.build import RetailDisc
from modules.mass_driver import build as md
from modules.soylent_system import base as room_base
from shared.tools.atel_primitives import set_variable_s16, set_var_bit
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue
from shared.tools.xgfield import build_field_preserving, parse_field
from shared.tools.xgscript import AtelScript


CONTRACT = Path(__file__).with_name("content") / "nisan_campaign.json"
FIELDS = frozenset({95, 97, 98, 99, 100})
OWNED_RESOURCES = frozenset({1842, *(606 + 2 * field + delta for field in FIELDS for delta in (0, 1))})
STATE = 0x03D8
STARTED, BRIEFED, AIDED, DEPARTED = range(4)
STORY_RECAP_PC = 0x077C
STORY_LEAVE_PC = 0x07AC
CARE_ACTOR, PATIENT_ACTOR, PILGRIM_ACTOR, CUBE_ACTOR = 27, 28, 29, 36
NAVE_NATIVE_ENTRY = md.FieldEntryAddition(0, -1335, 0, 0xFF, 0)
NAVE_VISIBLE_ENTRY = md.FieldEntryAddition(0, -1335, 0, 4, 0)
NAVE_POSITIONS = {CARE_ACTOR: (-120, -850), PATIENT_ACTOR: (120, -850),
                  PILGRIM_ACTOR: (-230, -400), CUBE_ACTOR: (-260, -1100)}
NAVE_APPROACHES = {CARE_ACTOR: (-120, -910), PATIENT_ACTOR: (120, -910),
                   PILGRIM_ACTOR: (-230, -460), CUBE_ACTOR: (-220, -1100)}
CAST = {95: {3: 0, 4: 1, 13: 9}, **{field: {2: 0, 3: 1, 12: 9} for field in (97, 98, 99, 100)}}
TEXT = {
    "care": "People are coming here\nfrom all over.<New>Those with milder symptoms\nhave been able to return\nto their old bodies.<New>Taura's treatment has\nhelped... But some of the\nothers are still very ill.<Close>",
    "patient": "It doesn't hurt as much\nnow... But I can't bear\nto look at my hands.<Close>",
    "elly": 'Elly\n"There\'s no need to hurry.\nTake your time."<Close>',
    "stay": "Would you stay a little\nlonger?<Close>",
    "answer": 'Elly\n"Of course."<Close>',
    "thanks": "Thank you.<Close>",
    "together": "They eat together now.\nWhen they first arrived,\nthey wouldn't go near\neach other.<Close>",
    "pilgrim": "They say Mother Sophia\nhas returned... Is it\ntrue?<Close>",
    "before_leave": "There are still people\nhere who need help.<Close>",
    "leave": "Leave Nisan?\nYes\nNo<Close>",
}


class NisanCampaignError(ValueError):
    """A checked retail map, arrival or native story boundary changed."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _checked(data: bytes, record: dict, label: str) -> None:
    if len(data) != record["size"] or _sha(data) != record["sha256"]:
        raise NisanCampaignError(f"{label} differs from its checked retail preimage")


def _rebuild(source: bytes, components: list[bytes], changed: tuple[int, ...]) -> bytes:
    result = build_field_preserving(source, components, changed, compact_changed=True)
    if [part.data for part in parse_field(result).parts] != components:
        raise NisanCampaignError("Nisan field failed its component round trip")
    return result


def _patch(editor: AtelScript, pc: int, before: bytes, after: bytes) -> AtelScript:
    if len(before) != len(after) or editor.bytecode[pc:pc + len(before)] != before:
        raise NisanCampaignError(f"Nisan native boundary changed at {pc:04X}")
    result = bytearray(editor.to_bytes())
    start = editor.bytecode_offset + pc
    result[start:start + len(before)] = after
    return AtelScript(result)


def _restore_selection() -> bytes:
    # Original618/1 has already cleared every frame lock. Restore exactly its
    # selectable-frame outcome, without changing availability or live roster.
    return b"".join(b"\xFE\x3A" + md._immediate(character)
                    + b"\xFE\x9F\x01" + md._immediate(character)
                    for character in range(11))


def _departure() -> bytes:
    return set_var_bit(STATE, DEPARTED) + _restore_selection() + md._change_field(273, 10) + b"\x5B"


def _story(source: bytes) -> tuple[bytes, dict]:
    parts = [part.data for part in parse_field(source).parts]
    editor = AtelScript(parts[5])
    # These native calls own all original healing, selection and Gear setup.
    if (editor.bytecode[0x078E:0x07AC] != bytes.fromhex(
            "09 1E 24 09 1E 25 C6 FE 18 00 FE 1A FE 18 09 FE 1A "
            "FE A1 09 80 0B 80 FE 18 01 FE 1A C6 5A")):
        raise NisanCampaignError("Original relief party/Gear cleanup changed")
    r = md._RoutineBuilder(editor.bytecode_size)
    r.jump_if_bit_clear(STATE, 1 << DEPARTED, "enter")
    r.emit(_departure())
    r.label("enter")
    r.emit(set_var_bit(STATE, STARTED))
    for character in range(11):
        r.emit(b"\xFE\x3B" + md._immediate(character))
    for character in (0, 9, 1):
        r.emit(b"\xFE\x3A" + md._immediate(character)
               + b"\xFE\x9F\x00" + md._immediate(character))
    r.emit(md._change_field(95, 0) + b"\x5B")
    entry = editor.append_raw_routine(r.finish())
    editor = _patch(editor, STORY_RECAP_PC, bytes.fromhex("09 1D 26"), md._jump(0x077F))
    editor = _patch(editor, STORY_LEAVE_PC, bytes.fromhex("98 11 81 0A 80"), md._jump(entry) + b"\x5B\x5B")
    parts[5] = editor.to_bytes()
    return _rebuild(source, parts, (5,)), {"field": 618, "resource": 1842,
        "recap_call_pc": STORY_RECAP_PC, "entry_hook_pc": STORY_LEAVE_PC,
        "entry_pc": entry, "native_party": [0, 9, 1],
        "original_heals_cleanup_and_private_scene_preserved": True,
        "departure": [273, 10], "original_gazel_return": [618, 2]}


def _reset_scripts(editor: AtelScript) -> tuple[int, int]:
    stop = editor.append_raw_routine(b"\x00")
    init = editor.append_raw_routine(b"\xBC\x2A\x00")
    for entity in range(editor.entity_count):
        for slot in range(32):
            editor.set_script_pointer(entity, slot, init if slot == 0 else stop)
    return stop, init


def _retain(editor: AtelScript, original: AtelScript, entity: int, *slots: int) -> None:
    for slot in slots:
        editor.set_script_pointer(entity, slot, original.get_script_pointer(entity, slot))


def _room_director(pc: int) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(bytes.fromhex("75 0A 80") + md._wait()
           + bytes.fromhex("F1 01 80 00 80 00 80 00 80 1E 80") + md._wait(30) + b"\xFE\x53")
    r.label("idle")
    r.emit(md._wait())
    r.jump("idle")
    return r.finish()


def _npc_init(graphic: int, x: int, z: int, direction=0) -> bytes:
    return (b"\x0B" + md._immediate(graphic) + b"\x19" + struct.pack("<hh", x, z)
            + b"\xC0\x1A\x00\x5F" + bytes((direction,))
            + bytes.fromhex("FE 0D FC 80 18 18 18 64 00") + b"\x00")


def _window(r: md._RoutineBuilder, block: int, actor: int | None = None) -> None:
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())
    if actor is None:
        r.emit(bytes.fromhex("FE 0D FC 80 F5") + md._u16(block) + b"\x01\x9C")
    else:
        r.emit(b"\xFC" + bytes((actor,)) + md._u16(block) + b"\x01\x9C")
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())


def _simple_talk(pc: int, block: int) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(b"\x33\xFE\x54\x6F\xFF")
    _window(r, block)
    r.emit(b"\xFE\x53\x00")
    return r.finish()


def _care(pc: int, blocks: dict[str, int]) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(b"\x33\xFE\x54\x6F\xFF")
    # Treatment facts replace unique native recap information. They must be
    # heard on the first worker visit even if the patient was approached first.
    r.jump_if_bit_clear(STATE, 1 << BRIEFED, "brief")
    r.jump_if_bit_clear(STATE, 1 << AIDED, "brief")
    r.jump("together")
    r.label("brief")
    _window(r, blocks["care"])
    r.jump_if_bit_clear(STATE, 1 << AIDED, "finish")
    r.label("together")
    _window(r, blocks["together"])
    r.label("finish")
    r.emit(set_var_bit(STATE, BRIEFED) + b"\xFE\x53\x00")
    return r.finish()


def _patient(pc: int, blocks: dict[str, int]) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(b"\x33\xFE\x54\x6F\xFF")
    r.jump_if_bit_clear(STATE, 1 << AIDED, "listen")
    _window(r, blocks["thanks"])
    r.jump("finish")
    r.label("listen")
    _window(r, blocks["patient"])
    _window(r, blocks["elly"], 4)
    _window(r, blocks["stay"])
    _window(r, blocks["answer"], 4)
    # The existing Elly party actor supplies the response; no duplicate NPC,
    # miracle animation or newly invented cure is installed.
    r.emit(md._wait(60) + set_var_bit(STATE, AIDED))
    r.label("finish")
    r.emit(b"\xFE\x53\x00")
    return r.finish()


def _leave(pc: int, blocks: dict[str, int]) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(b"\x33\xFE\x54")
    for bit in (BRIEFED, AIDED):
        r.jump_if_bit_clear(STATE, 1 << bit, "help")
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())
    r.emit(bytes.fromhex("FE 0D FC 80 D2") + md._u16(blocks["leave"]) + b"\x00\xA9\x12\x9C")
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS, r.pc) + md._wait())
    r.jump_if_not_equal(0x0014, 1, "finish")
    r.emit(_departure())
    r.label("help")
    _window(r, blocks["before_leave"])
    r.label("finish")
    r.emit(b"\xFE\x53\x00")
    return r.finish()


def _trigger_exit(pc: int, trigger: int, field: int, parameter: int) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(b"\xC9" + bytes((trigger,)))
    r.fixups.append((len(r.data), "idle"))
    r.emit(b"\0\0\xFE\x54\x5A" + md._change_field(field, parameter))
    r.label("idle")
    r.emit(b"\x00")
    return r.finish()


def _door_exit(field: int, parameter: int) -> bytes:
    # Original native leaf/threshold sequence. Omit obsolete Disc1 story flag
    # writes and012C camera snapshots; native entry tables own layer/direction.
    return bytes.fromhex("15 C4 00 1F 11 47 00") + md._immediate(field) + md._immediate(parameter) + b"\x00"


def _cube_collision(pc: int) -> bytes:
    # Native Cube contact/menu eligibility and its original sound50 latch.
    r = md._RoutineBuilder(pc)
    r.emit(bytes.fromhex("FE 99 00"))
    r.jump_if_not_equal(0x0408, 0, "finish")
    r.emit(bytes.fromhex("74 50 80 36 08 04"))
    r.label("finish")
    r.emit(b"\x00")
    return r.finish()


def _append_text(data: bytes) -> tuple[bytes, dict[str, int]]:
    old = parse_dialogue(data).blocks
    specs = [DialogueBlockSpec(block.block_id, block.width, block.height, block.text) for block in old]
    ids = {key: len(specs) + index for index, key in enumerate(TEXT)}
    specs.extend(DialogueBlockSpec(ids[key], 58, 5, text) for key, text in TEXT.items())
    result = encode_dialogue(specs)
    if [block.payload for block in parse_dialogue(result).blocks[:len(old)]] != [block.payload for block in old]:
        raise NisanCampaignError("Original Nisan dialogue payloads changed")
    return result, ids


def _cube(parts: list[bytes], donor: list[bytes], record: dict) -> None:
    for component, name in ((3, "actor"), (4, "sprite")):
        source = md._indexed_bundle_entry(donor[component], 1)
        _checked(source, record[name], f"Native Cube {name} bank")
        target = md._indexed_bundle_entry(parts[component], 1)
        parts[component] = md._replace_indexed_bundle_entry(parts[component], 1, source, _sha(target))


def _ordinary_routes(walkmesh: bytes, arrival: tuple[int, int], approaches: list[tuple[int, int]]) -> None:
    triangles = room_base._walkmesh_layer(walkmesh, 0)
    triangle_offset = struct.unpack_from("<I", walkmesh, 0x18)[0]
    material_offset = struct.unpack_from("<I", walkmesh, 0x14)[0]
    rows = [struct.unpack_from("<7H", walkmesh, triangle_offset + i * 14) for i in range(len(triangles))]
    ordinary = {i for i, row in enumerate(rows)
                if struct.unpack_from("<I", walkmesh, material_offset + row[6] * 4)[0] == 0}
    reached = {i for i in ordinary if room_base._point_inside_triangle(arrival, triangles[i])}
    if not reached:
        raise NisanCampaignError("Nisan arrival has no ordinary-floor route")
    queue = list(reached)
    while queue:
        for neighbor in rows[queue.pop()][3:6]:
            if neighbor in ordinary and neighbor not in reached:
                reached.add(neighbor)
                queue.append(neighbor)
    if any(not any(room_base._point_inside_triangle(point, triangles[i]) for i in reached)
           for point in approaches):
        raise NisanCampaignError("Nisan interaction has no connected ordinary-floor approach")


def _room(source: bytes, field: int, cube_parts: list[bytes], cube_record: dict) -> tuple[bytes, dict]:
    parsed = parse_field(source)
    parts = [part.data for part in parsed.parts]
    original = AtelScript(parts[5])
    editor = AtelScript(parts[5])
    if field == 95:
        if md._read_field_entry(parts[5], 0) != NAVE_NATIVE_ENTRY:
            raise NisanCampaignError("Nisan native ground arrival changed")
        # FF inherits the previous story camera, which can put the nave roof
        # across the care area. Byte4 selects orbit0 (AF9E6), the clear native
        # -2048 view measured at AF98C. These are distinct camera variables.
        # Retain the original position, layer, facing and all other arrivals.
        editor = _patch(editor, 6, b"\xFF", b"\x04")
    _reset_scripts(editor)
    # Original camera/entry setup is local. Old plot directors, branches and
    # party-staging updates have no reachable pointer in this chapter.
    _retain(editor, original, 0, 0)
    prefix = b"\xBC\x14" + (set_variable_s16(0x0054, 0) if field == 95 else b"")
    if original.bytecode[original.get_script_pointer(0, 0)] != 0xBC:
        raise NisanCampaignError("Nisan native initialization changed")
    editor.append_and_repoint(0, 0, prefix + md._jump(original.get_script_pointer(0, 0) + 1))
    for entity, character in CAST[field].items():
        editor.append_and_repoint(entity, 0, b"\x16" + md._immediate(character)
            + b"\xFE\x0D" + md._immediate(character) + b"\x00")
        editor.append_and_repoint(entity, 1, b"\xA7\x00")
    editor.append_and_repoint(1, 1, _room_director(editor.bytecode_size))
    native_doors, changed = [], [5]
    report = {"field": field, "party_actors": CAST[field], "old_chapter_directors_retired": True}
    if field == 95:
        _ordinary_routes(parts[1], (0, -1335), [*NAVE_POSITIONS.values(), *NAVE_APPROACHES.values()])
        for entity, origin in NAVE_POSITIONS.items():
            reach = 46 if entity == CUBE_ACTOR else 64
            if any(abs(a - b) > reach for a, b in zip(origin, NAVE_APPROACHES[entity])):
                raise NisanCampaignError("Nisan interaction cannot reach its operator")
        parts[7], blocks = _append_text(parts[7])
        _cube(parts, cube_parts, cube_record)
        changed += [3, 4, 7]
        # Cube1 and its sheet use the exact original slot1 mapping,896/0.
        if struct.unpack_from("<4H", parsed.header, 8) != (896, 0, 0, 0):
            raise NisanCampaignError("Nisan Cube VRAM slot changed")
        for entity, action in ((CARE_ACTOR, _care), (PATIENT_ACTOR, _patient)):
            editor.append_and_repoint(entity, 0, _npc_init(0, *NAVE_POSITIONS[entity], 0))
            editor.append_and_repoint(entity, 2, action(editor.bytecode_size, blocks))
        editor.append_and_repoint(PILGRIM_ACTOR, 0, _npc_init(0, *NAVE_POSITIONS[PILGRIM_ACTOR], 6))
        editor.append_and_repoint(PILGRIM_ACTOR, 2, _simple_talk(editor.bytecode_size, blocks["pilgrim"]))
        editor.append_and_repoint(CUBE_ACTOR, 0, _npc_init(1, *NAVE_POSITIONS[CUBE_ACTOR])
            .removesuffix(b"\x00") + bytes.fromhex("20 0D 80 F8 00 00 20 18 0F 0F 64 00 1F 70 00"))
        editor.append_and_repoint(CUBE_ACTOR, 1, bytes.fromhex("37 08 04 FE 99 01 00"))
        editor.append_and_repoint(CUBE_ACTOR, 2, bytes.fromhex("FE 99 00 FE 55 FE 87 00"))
        editor.append_and_repoint(CUBE_ACTOR, 3, _cube_collision(editor.bytecode_size))
        for entity in (37, 38):
            _retain(editor, original, entity, 0, 1)
        _retain(editor, original, 39, 0, 1)
        editor.append_and_repoint(39, 2, _leave(editor.bytecode_size, blocks))
        for entity in (40, 41):
            _retain(editor, original, entity, 0, 2)
        _retain(editor, original, 42, 0, 2, 4, 5)
        for entity in range(43, 50):
            _retain(editor, original, entity, 0, 1)
        native_doors = [[99, 0], [99, 1], [100, 0], [97, 0]]
        report.update(blocks=blocks, care_actor=CARE_ACTOR, patient_actor=PATIENT_ACTOR,
                      cube_actor=CUBE_ACTOR, cube_bank=1, cube_position=[-260, -1100],
                      ground_entry_camera_byte=4,
                      ordinary_floor_approaches={str(entity): list(point) for entity, point in NAVE_APPROACHES.items()},
                      departure_pc=editor.get_script_pointer(39, 2))
    elif field == 97:
        _ordinary_routes(parts[1], (180, 140), [(-98, 469), (82, 237), (-139, -141)])
        for entity, x, z, block in ((14, -78, 419, 6), (15, 82, 297, 10), (17, -79, -141, 15)):
            editor.append_and_repoint(entity, 0, _npc_init(0, x, z, 3))
            editor.append_and_repoint(entity, 2, _simple_talk(editor.bytecode_size, block))
        _retain(editor, original, 20, 0, 4, 5)
        editor.append_and_repoint(20, 2, _door_exit(95, 1))
        native_doors = [[95, 1]]
    elif field == 98:
        _retain(editor, original, 34, 0)
        _retain(editor, original, 35, 0, 4, 5)
        _retain(editor, original, 36, 0, 4)
        editor.append_and_repoint(35, 2, _door_exit(100, 1))
        quiet = (b"\x33\xFE\x54" + bytes.fromhex("09 24 24") + md._wait(90)
                 + md._historical_camera_release_body() + bytes.fromhex("FE 24 FE 53 00"))
        editor.append_and_repoint(34, 2, quiet)
        native_doors = [[100, 1]]
        report["portrait"] = "Optional original camera; no revelation or added dialogue"
    elif field == 99:
        for entity, trigger, parameter in ((14, 1, 2), (15, 0, 3)):
            _retain(editor, original, entity, 0)
            editor.append_and_repoint(entity, 1, _trigger_exit(editor.bytecode_size, trigger, 95, parameter))
        native_doors = [[95, 2], [95, 3]]
    elif field == 100:
        _retain(editor, original, 14, 0)
        editor.append_and_repoint(14, 1, _trigger_exit(editor.bytecode_size, 0, 95, 4))
        _retain(editor, original, 15, 0, 4, 5)
        editor.append_and_repoint(15, 2, _door_exit(98, 0))
        native_doors = [[95, 4], [98, 0]]
    parts[5] = editor.to_bytes()
    report.update(native_doors=native_doors, changed_components=sorted(changed))
    return _rebuild(source, parts, tuple(changed)), report


def prepare_nisan_campaign(read: Callable[[int], bytes], *, donor_disc: Path,
        replacements: Mapping[int, bytes] | None = None) -> tuple[dict[int, bytes], dict]:
    """Compose the reviewed Nisan visit into checked original Disc2 resources."""
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if (contract.get("format") != "xenogears-nisan-campaign-contract-v1"
            or {row["field"] for row in contract["fields"]} != FIELDS):
        raise NisanCampaignError("Unsupported Nisan campaign contract")
    current = dict(replacements or {})
    if set(current) & OWNED_RESOURCES:
        raise NisanCampaignError("Nisan resources overlap earlier replacements")
    with Path(donor_disc).open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != contract["donor_disc_sha256"]:
        raise NisanCampaignError("Nisan requires the checked clean USA Disc1 donor")
    donor = RetailDisc(Path(donor_disc), 1)
    cube = donor.read(contract["cube"]["bundle_id"])
    _checked(cube, contract["cube"]["bundle"], "Native Cube donor")
    cube_parsed = parse_field(cube)
    if struct.unpack_from("<4H", cube_parsed.header, 8) != (896, 0, 0, 0):
        raise NisanCampaignError("Native Cube donor VRAM slot changed")
    cube_parts = [part.data for part in cube_parsed.parts]
    result, rooms = {}, []
    for record in contract["fields"]:
        bid, gid, field = record["bundle_id"], record["graphics_id"], record["field"]
        source, graphics = donor.read(bid), donor.read(gid)
        _checked(source, record["bundle"], f"Nisan donor field{field}")
        _checked(graphics, record["graphics"], f"Nisan donor graphics{field}")
        _checked(read(bid), record["target_bundle"], f"Disc2 Nisan placeholder{bid}")
        _checked(read(gid), record["target_graphics"], f"Disc2 Nisan placeholder{gid}")
        result[bid], report = _room(source, field, cube_parts, contract["cube"])
        result[gid] = graphics
        rooms.append(report)
    _checked(read(1842), contract["story"]["bundle"], "Original Nisan recap field")
    result[1842], story = _story(read(1842))
    if set(result) != OWNED_RESOURCES:
        raise NisanCampaignError("Nisan resource whitelist changed")
    current.update(result)
    return current, {"format": "xenogears-nisan-campaign-audit-v1",
        "authorship": "Canon-conscious fan reconstruction; not recovered developer content",
        "story": story, "rooms": rooms, "owned_resources": sorted(result),
        "allocated_resources": [], "private_state_words": [STATE],
        "normal_combat": True, "sanctuary_random_battles": False,
        "standalone_title_or_player_state_installed": False,
        "runtime_status": "untested"}
