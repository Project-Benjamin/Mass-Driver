"""A bounded first-Merkava infiltration using untouched retail geometry.

The original final maze, bosses, party records and private outcomes stay owned
by retail. Six isolated clones replace only the retrospective approach.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
import hashlib
import json
from pathlib import Path
import struct

from modules.definitive import nisan_campaign as room
from modules.definitive import mahanon_campaign as scenes
from modules.mass_driver import build as md
from shared.tools.atel_primitives import set_variable_s16, set_var_bit
from shared.tools.xgatel import (AtelScript as AuditScript, load_native_metadata,
                                 reachable_instructions, variable_operands)
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


CONTRACT = Path(__file__).with_name("content") / "merkava_campaign.json"
SOURCE_TO_CLONE = dict(zip(range(703, 709), range(108, 114)))
FIELDS = frozenset(SOURCE_TO_CLONE.values())
STORY_RESOURCE, STORY_HOOK, RECAP_PC = 1842, 0x0A75, 0x1EDB
OWNED_RESOURCES = frozenset({STORY_RESOURCE, *(606 + 2*f + n for f in FIELDS for n in (0, 1))})
MIRRORS = {0x00E6: 0x03D0, 0x00E8: 0x03D2}
INITIAL_MIRRORS = {0x03D0: 0x0068, 0x03D2: 0}
STATE = 0x03D4
STARTED, LANDED, CORE = range(3)
TEXT = {
    "hazard": "Merkava's weapons could\nregenerate themselves with\nnanomachines.<Close>",
    "urgency": 'Fei\n"Elly... We\'re coming."<Close>',
    "prepare": "Open menu\nChange members\nKeep going<Close>",
}
# These are physical native routes, including the actual two-way side galleries.
# High field bits encode Gear mode and are preserved by the patcher.
ROUTES = {
    703: {0x4736: (704, 0)},
    704: {0x01FA: (706, 0), 0x03D2: (703, 1)},
    705: {0x021F: (709, 0)},
    706: {0x5837: (705, 0), 0x592B: (707, 0), 0x5944: (707, 1),
          0x595E: (707, 2), 0x5977: (707, 3), 0x5990: (708, 3),
          0x59AA: (708, 2), 0x59C4: (708, 1), 0x59DD: (708, 0)},
    707: {0x43C0: (706, 1), 0x43D9: (706, 2), 0x43F2: (706, 3), 0x440B: (706, 4)},
    708: {0x43B6: (706, 8), 0x43CF: (706, 7), 0x43E8: (706, 6), 0x4401: (706, 5)},
}


class MerkavaCampaignError(ValueError):
    """An original story/resource/state boundary changed."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _checked(data: bytes, record: dict, label: str) -> None:
    if len(data) != record["size"] or _sha(data) != record["sha256"]:
        raise MerkavaCampaignError(f"{label} differs from its checked retail preimage")


def _decode(data: bytes):
    script = AuditScript(data)
    decoded, warnings = reachable_instructions(script, *load_native_metadata())
    if warnings:
        raise MerkavaCampaignError("Incomplete native operand/control-flow decode: " + "; ".join(warnings[:3]))
    return script, decoded


def _isolate(data: bytes) -> tuple[bytes, list[dict]]:
    """Remap every typed or packed mirror operand, including computed arms."""
    script, decoded = _decode(data)
    result, edits = bytearray(data), []
    for ins in sorted(decoded.values(), key=lambda i: i.pc):
        operands = variable_operands(ins)
        packed_offset = 2 if ins.extended_opcode in (0x0A, 0x0B) else 1 if ins.opcode == 0xFB else None
        for offset, operand in operands:
            word = operand & ~1
            if word not in MIRRORS:
                continue
            replacement = MIRRORS[word] | (operand & 1)
            struct.pack_into("<H", result, script.bytecode_offset + ins.pc + offset, replacement)
            edits.append({"pc": ins.pc, "offset": offset, "old": operand,
                          "new": replacement, "packed": False, "before": ins.raw.hex()})
        if packed_offset is not None:
            encoded = struct.unpack_from("<H", ins.raw, packed_offset)[0]
            address = encoded >> 4
            if address & ~1 in MIRRORS:
                replacement = ((MIRRORS[address & ~1] | (address & 1)) << 4) | (encoded & 15)
                struct.pack_into("<H", result, script.bytecode_offset + ins.pc + packed_offset, replacement)
                edits.append({"pc": ins.pc, "offset": packed_offset, "old": encoded,
                              "new": replacement, "packed": True, "before": ins.raw.hex()})
    return bytes(result), edits


def _append_text(data: bytes, keys: tuple[str, ...]) -> tuple[bytes, dict]:
    old = parse_dialogue(data).blocks
    specs = [DialogueBlockSpec(b.block_id, b.width, b.height, b.text) for b in old]
    ids = {key: len(old) + n for n, key in enumerate(keys)}
    specs.extend(DialogueBlockSpec(ids[key], 58, 5, TEXT[key]) for key in keys)
    encoded = encode_dialogue(specs)
    if [b.payload for b in parse_dialogue(encoded).blocks[:len(old)]] != [b.payload for b in old]:
        raise MerkavaCampaignError("Stored original Merkava dialogue changed")
    return encoded, ids


def _story(original: bytes, current: bytes) -> tuple[bytes, dict]:
    before, parsed = parse_field(original), parse_field(current)
    old, editor = AtelScript(before.parts[5].data), AtelScript(parsed.parts[5].data)
    # The only permitted earlier change is the checked Nisan adapter's two
    # hooks and appended routine. All original text/other components remain.
    for n in range(9):
        if n != 5 and parsed.parts[n].data != before.parts[n].data:
            raise MerkavaCampaignError("Earlier field618 non-script component changed")
    expected = bytearray(old.bytecode)
    for start, end in ((0x077C, 0x077F), (0x07AC, 0x07B1)):
        expected[start:end] = editor.bytecode[start:end]
    if (editor.to_bytes()[:old.bytecode_offset] != old.to_bytes()[:old.bytecode_offset]
            or editor.bytecode[:old.bytecode_size] != bytes(expected)):
        raise MerkavaCampaignError("Earlier field618 script changes exceed Nisan hook boundaries")
    parts = [p.data for p in parsed.parts]
    parts[7], blocks = _append_text(parts[7], ("hazard",))
    r = md._RoutineBuilder(editor.bytecode_size)
    r.jump_if_bit_clear(STATE, 1 << STARTED, "first")
    r.jump("enter")
    r.label("first")
    # This earlier visit starts with three native bridges deployed. The
    # original final visit retains its own untouched bridge/lift state.
    for operand, value in INITIAL_MIRRORS.items():
        r.emit(set_variable_s16(operand, value))
    r.emit(set_var_bit(STATE, STARTED))
    r.label("enter")
    r.emit(md._change_field(0x4000 | SOURCE_TO_CLONE[703], 0) + b"\x5B")
    entry = editor.append_raw_routine(r.finish())
    editor = room._patch(editor, STORY_HOOK, bytes.fromhex("98 C5 82 00 80"), md._jump(entry) + b"\x5B\x5B")
    # Preserve all41 and actual42..47, and store the old48 payload. Only its
    # retrospective call becomes one short source-derived hazard statement.
    editor = room._patch(editor, RECAP_PC, bytes.fromhex("F5 30 00 53"), b"\xF5" + md._u16(blocks["hazard"]) + b"\x53")
    parts[5] = editor.to_bytes()
    return room._rebuild(current, parts, (5, 7)), {
        "field": 618, "hook_pc": STORY_HOOK, "entry_pc": entry,
        "recap_pc": RECAP_PC, "hazard_block": blocks["hazard"],
        "original_blocks_41_to_48_preserved": True,
        "original_elements_and_wiseman_calls_preserved": True}


def _prepare(pc: int, block: int) -> bytes:
    r = md._RoutineBuilder(pc)
    r.emit(b"\x33\xFE\x54")
    scenes._choice(r, block)
    r.jump_if_equal(0x14, 0, "menu")
    r.jump_if_equal(0x14, 1, "members")
    r.jump("finish")
    r.label("menu")
    # Ordinary menu: this doorway is not a memory Cube. FE9901 disables Save;
    # the visible native Cube15 alone retains its genuine Save2 context.
    # Actualr7 proved that a late0054 write does not update native2320.
    r.emit(bytes.fromhex("FE 99 01 FE 55 FE 87"))
    r.jump("finish")
    r.label("members")
    # Native80093930 writes its operand to0002 and the saved reload context.
    # Original703/1 is at the far end; explicitly choose real entrance0.
    r.emit(bytes.fromhex("FE 56 00 80 FE 87"))
    r.label("finish")
    r.emit(bytes.fromhex("FE 99 01 FE 53 00"))
    return r.finish()


def _clone(source: bytes, field: int) -> tuple[bytes, dict]:
    parts = [p.data for p in parse_field(source).parts]
    original = AtelScript(parts[5])
    parts[5], edits = _isolate(parts[5])
    editor = AtelScript(parts[5])
    routes = []
    for pc, (target, parameter) in ROUTES[field].items():
        before = editor.bytecode[pc:pc + 5]
        if (len(before) != 5 or before[0] != 0x98
                or struct.unpack_from("<H", before, 1)[0] & 0x3FFF != target
                or struct.unpack_from("<H", before, 3)[0] != 0x8000 | parameter):
            raise MerkavaCampaignError(f"Native Merkava route changed at{field}/{pc:04X}")
        destination = SOURCE_TO_CLONE.get(target, target)
        mode = struct.unpack_from("<H", before, 1)[0] & 0xC000
        after = b"\x98" + struct.pack("<HH", mode | destination, 0x8000 | parameter)
        if field == 705:
            # Commit at the original endpoint only, without altering GP/roster.
            endpoint = editor.append_raw_routine(set_var_bit(STATE, CORE) + after + b"\x5B")
            after = md._jump(endpoint) + b"\x5B\x5B"
        editor = room._patch(editor, pc, before, after)
        routes.append({"pc": pc, "source_target": target, "target": destination, "parameter": parameter})
    report = {"source_field": field, "field": SOURCE_TO_CLONE[field],
              "mirror_edits": edits, "routes": routes,
              "native_geometry_models_graphics_and_hazards": True}
    changed = [5]
    if field == 703:
        parts[7], blocks = _append_text(parts[7], ("urgency", "prepare"))
        changed += [7]
        if (original.get_script_pointer(20, 0) != 0x4933
                or original.get_script_pointer(20, 2) != 0x4946
                or original.get_script_pointer(20, 3) != 0x4981
                or original.bytecode[0x4933:0x4944] != bytes.fromhex("BC F8 00 00 20 19 00 00 00 00 C0 18 20 20 0A 00 00")):
            raise MerkavaCampaignError("Native physical entrance interaction changed")
        r = md._RoutineBuilder(editor.bytecode_size)
        r.emit(set_var_bit(STATE, LANDED))
        scenes._window(r, blocks["urgency"], 0)
        r.emit(md._jump(0x4370))
        landed = editor.append_raw_routine(r.finish())
        # Bypass the complete final-visit item0062 / GP015E branch. Leaving
        # either effect would corrupt first-Merkava chronology or unique loot.
        editor = room._patch(editor, 0x4360, bytes.fromhex("84 5E 81 70 43"), md._jump(landed) + b"\x0E\x0E")
        wrappers = {}
        for entity in range(4, 15):
            r = md._RoutineBuilder(editor.bytecode_size)
            r.jump_if_bit_clear(STATE, 1 << LANDED, "first")
            r.emit(md._jump(0x4372))
            r.label("first")
            r.emit(md._jump(original.get_script_pointer(entity, 1)))
            wrappers[entity] = editor.append_and_repoint(entity, 1, r.finish())
        # Native arrival0 temporarily tracks the falling camera actor17.
        # Completed member/legacy arrival0 skips that assignment as well as the
        # fall; PC initialization already selected the live lead actor.
        if (original.get_script_pointer(17, 1) != 0x474E
                or original.bytecode[0x474E:0x475A] != bytes.fromhex("02 02 00 00 00 40 59 47 FE AA 11 5B")):
            raise MerkavaCampaignError("Native entrance falling-camera director changed")
        r = md._RoutineBuilder(editor.bytecode_size)
        r.jump_if_bit_clear(STATE, 1 << LANDED, "first")
        r.emit(md._jump(0x4759))
        r.label("first")
        r.emit(md._jump(0x474E))
        camera = editor.append_and_repoint(17, 1, r.finish())
        menu = editor.append_and_repoint(20, 2, _prepare(editor.bytecode_size, blocks["prepare"]))
        # Old travel script becomes unreachable even as a latent slot call.
        editor = room._patch(editor, 0x4977, bytes.fromhex("98 BE C2 01 80"), md._jump(menu) + b"\x5B\x5B")
        report.update(blocks=blocks, landing_pc=landed, landing_wrappers=wrappers,
            resume_camera_pc=camera,
            preparation_pc=menu, preparation_actor=20, entrance_save_enabled=False,
            native_cube_actor=15, native_cube_save_parameter=2, member_reload_parameter=0,
            final_mapping_reward_and_progress_bypassed=True, early_worldmap_exit_retired=True)
    if field == 706:
        # Do not duplicate final unique chest rewards, their flags or001C
        # display-item scratch writes. These two entities are absent in clones.
        stopped = editor.append_raw_routine(b"\x00")
        dormant = editor.append_raw_routine(b"\xBC\x2A\x00")
        for entity in (95, 96):
            for slot in range(32):
                editor.set_script_pointer(entity, slot, dormant if slot == 0 else stopped)
        for slot in (4, 5):
            editor.set_script_pointer(0, slot, stopped)
        report.update(retired_unique_chest_actors=[95, 96], native_repair_actor=94,
                      original_e6_e8_untouched=True)
    parts[5] = editor.to_bytes()
    _, decoded = _decode(parts[5])
    global_operands = sorted({operand & ~1 for ins in decoded.values() for _, operand in variable_operands(ins) if operand < 0x400})
    if set(global_operands) - {2, 0x14, 0x22, 0x54, *MIRRORS.values(), STATE}:
        raise MerkavaCampaignError(f"Unclassified global state in Merkava clone{field}: {global_operands}")
    report["reachable_global_operands"] = global_operands
    tables = {}
    for pc, ins in decoded.items():
        if ins.opcode != 0xA6:
            continue
        arm, count = pc + 3, 0
        while arm in decoded and decoded[arm].opcode == 1:
            count += 1
            arm += 3
        if count != 52:
            raise MerkavaCampaignError(f"Native Gear model dispatch changed at{field}/{pc:04X}")
        tables[pc] = count
    report["computed_gear_model_tables"] = tables
    return room._rebuild(source, parts, changed), report


def prepare_merkava_campaign(read: Callable[[int], bytes], replacements: Mapping[int, bytes] | None = None) -> tuple[dict[int, bytes], dict]:
    """Compose first-only infiltration; no donor, bootstrap, or captured state."""
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if contract.get("format") != "xenogears-merkava-campaign-contract-v1":
        raise MerkavaCampaignError("Unsupported Merkava campaign contract")
    if contract.get("initial_private_mirrors") != {f"0x{address:04X}": value for address, value in INITIAL_MIRRORS.items()}:
        raise MerkavaCampaignError("First-visit native bridge configuration changed")
    current = dict(replacements or {})
    if (OWNED_RESOURCES - {STORY_RESOURCE}) & current.keys():
        raise MerkavaCampaignError("Merkava clone resources overlap earlier replacements")
    for record in contract["protected_resources"]:
        _checked(read(record["resource"]), record, f"Protected original resource{record['resource']}")
    result, reports = {}, []
    for record in contract["fields"]:
        field, target = record["field"], record["target"]
        if SOURCE_TO_CLONE.get(field) != target:
            raise MerkavaCampaignError("Merkava source/clone mapping changed")
        bundle, graphics = read(606 + field*2), read(607 + field*2)
        _checked(bundle, record["bundle"], f"Native Merkava field{field}")
        _checked(graphics, record["graphics"], f"Native Merkava graphics{field}")
        for n in (0, 1):
            _checked(read(606 + target*2 + n), contract["target_dummy"], f"Disc2 target{target}/{n}")
        result[606 + target*2], report = _clone(bundle, field)
        result[607 + target*2] = graphics
        reports.append(report)
    original = read(STORY_RESOURCE)
    _checked(original, contract["story"], "Retail first-Merkava narration boundary")
    result[STORY_RESOURCE], story = _story(original, current.get(STORY_RESOURCE, original))
    if set(result) != OWNED_RESOURCES or len(contract["fields"]) != 6:
        raise MerkavaCampaignError("Merkava resource whitelist changed")
    current.update(result)
    return current, {"format": "xenogears-merkava-campaign-audit-v1",
        "authorship": "Authored source-conscious reconstruction; not recovered developer content",
        "rooms": reports, "story": story, "owned_resources": sorted(result),
        "allocated_resources": [], "private_state_words": [*MIRRORS.values(), STATE],
        "initial_private_mirrors": {f"0x{address:04X}": value for address, value in INITIAL_MIRRORS.items()},
        "normal_combat": True, "native_encounters_and_hazards_preserved": True,
        "original_final_maze_rewards_state_and_boss_outcomes_preserved": True,
        "standalone_title_or_player_state_installed": False, "runtime_status": "untested"}
