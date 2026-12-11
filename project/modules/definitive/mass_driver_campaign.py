"""Insert Mass Driver at its original Disc 2 story boundary.

The standalone module supplies checked room assets only. Its title, captured
GameState, replacement overlays and global world-map changes are never used.
This is an authored reconstruction, not recovered developer content.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
import hashlib
import json
from pathlib import Path
import struct

from modules.mass_driver import build as md
from modules.mass_driver.tools.xgguardian import build_isolated_guardian_resources
from modules.definitive.item_spell_audit import archive_members, decode_member, indexed_strings
from shared.tools.atel_primitives import set_variable_s16
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue, PLAIN_ENCODE
from shared.tools.xgfield import build_field_preserving, parse_field
from shared.tools.xgscript import AtelScript


CONTRACT = Path(__file__).with_name("content") / "mass_driver_campaign.json"
STORY_RESOURCE = 1840
STORY_RETAIL_SHA256 = "8a0d976a4f8b8efb7388affa901bc2da87752b5c70c2c23d7d091e3adc7b4f42"
STORY_ENTRY_HOOK = 0x0837
STORY_ENTRY_PREIMAGE = bytes.fromhex("09 1F 2A")
STORY_POSTLAUNCH = 0x07AB
STORY_DIRECTOR = 0x0572
PHASE = 0x03E8
LEGACY_VARIABLES = {0x014C: 0x03EA, 0x0162: 0x03EC, 0x0164: 0x03EE}
ALLOCATED_RESOURCES = frozenset(range(2553, 2562))
MEDIA_RELOCATION = dict(zip(range(2468, 2477), sorted(ALLOCATED_RESOURCES), strict=True))
FORBIDDEN_RESOURCES = frozenset({22, 36, 37, 38, 47, 1586, 1587, 2595, 2599, 2614, 4052})
SURFACE_RETURN_TEXT = '<Elly>\n"We still have to launch\nTaura\'s capsule. Let\'s go\nback to the lift."<Close>'


class CampaignIntegrationError(ValueError):
    """A retail boundary or chapter payload no longer matches its contract."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load_contract() -> dict:
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    if contract.get("format") != "xenogears-mass-driver-campaign-contract-v1":
        raise CampaignIntegrationError("Unsupported Mass Driver campaign contract")
    if {row["field"] for row in contract["fields"]} != {spec.target_field for spec in md.CLONES}:
        raise CampaignIntegrationError("Campaign room inventory differs from Mass Driver")
    return contract


def _checked(data: bytes, record: dict, label: str) -> None:
    if len(data) != record["size"] or _sha(data) != record["sha256"]:
        raise CampaignIntegrationError(f"{label} differs from the audited campaign preimage")


def _rebuild(packed: bytes, components: list[bytes], changed: tuple[int, ...]) -> bytes:
    result = build_field_preserving(packed, components, changed, compact_changed=True)
    if [part.data for part in parse_field(result).parts] != components:
        raise CampaignIntegrationError("Campaign field failed its component round trip")
    return result


def _patch_story(packed: bytes) -> tuple[bytes, dict]:
    """Replace only the prelaunch recap; keep every original outcome routine."""
    if _sha(packed) != STORY_RETAIL_SHA256:
        raise CampaignIntegrationError("The campaign requires exact USA retail field 617")
    original = parse_field(packed)
    components = [part.data for part in original.parts]
    script = components[5]
    if _sha(script) != md.MASS_DRIVER_LAUNCH_SCENE_SCRIPT_SHA256:
        raise CampaignIntegrationError("Retail story director 617 changed")
    editor = AtelScript(script)
    if (editor.get_script_pointer(9, 1) != STORY_DIRECTOR
            or editor.bytecode[STORY_ENTRY_HOOK:STORY_ENTRY_HOOK + 3] != STORY_ENTRY_PREIMAGE):
        raise CampaignIntegrationError("Retail Mass Driver narration call changed")

    entry = md._RoutineBuilder(editor.bytecode_size)
    entry.jump_if_not_equal(PHASE, 0, "resume")
    # These words are independently audited against both retail field sets.
    # The original 014C/0162/0164 values remain untouched. Seed the isolated
    # donor-state mirror, matching the standalone room contract, not the player.
    entry.emit(set_variable_s16(PHASE, 1))
    for operand, value in ((0x03EA, 0x008C), (0x03EC, 0), (0x03EE, 0),
                           *[(v, 0) for v in range(0x03F0, 0x0400, 2)]):
        entry.emit(set_variable_s16(operand, value))
    entry.label("resume")
    entry.jump_if_not_equal(PHASE, 3, "play")
    entry.emit(md._jump(STORY_POSTLAUNCH))
    entry.label("play")
    # The original director has already selected Elly for this interlude.
    # Load Emeralda normally; do not copy character records, levels, supplies,
    # money, equipment, learned skills or any captured standalone save data.
    entry.emit(b"\xFE\x18\x06\xFE\x1A")
    for character in range(11):
        entry.emit(b"\xFE\x3B" + md._immediate(character))
    for character in (1, 6):
        entry.emit(b"\xFE\x3A" + md._immediate(character)
                   + b"\xFE\x9F\x00" + md._immediate(character))
    entry.emit(md._change_field(729, 0) + b"\x5B")
    entry_pc = editor.append_raw_routine(entry.finish())
    offset = editor.bytecode_offset + STORY_ENTRY_HOOK
    data = bytearray(editor.to_bytes())
    data[offset:offset + 3] = md._jump(entry_pc)
    editor = AtelScript(data)

    # Mode 17 always returns to retail 617/parameter 2. Recover the Gears once,
    # then resume the original glittering-nanomachines narration and field 618.
    wrapper = md._RoutineBuilder(editor.bytecode_size)
    wrapper.jump_if_not_equal(0x0002, 2, "retail")
    wrapper.jump_if_bit_clear(0x0248, 1 << 2, "retail")
    wrapper.jump_if_bit_clear(0x03FE, 1 << 6, "retail")
    wrapper.jump_if_not_equal(PHASE, 1, "after_recovery")
    wrapper.emit(set_variable_s16(PHASE, 2) + b"\xFE\x19\x02"
                 + md._change_field(384, 1) + b"\x5B")
    wrapper.label("after_recovery")
    wrapper.jump_if_not_equal(PHASE, 2, "retail")
    wrapper.emit(set_variable_s16(PHASE, 3))
    wrapper.label("retail")
    wrapper.emit(md._jump(STORY_DIRECTOR))
    wrapper_pc = editor.append_and_repoint(9, 1, wrapper.finish())
    result = editor.to_bytes()
    # The old bytecode is preserved except the explicitly replaced call.
    before = AtelScript(script)
    if (result[:0x84 + 9 * 0x40 + 2] != script[:0x84 + 9 * 0x40 + 2]
            or editor.bytecode[:STORY_ENTRY_HOOK] != before.bytecode[:STORY_ENTRY_HOOK]
            or editor.bytecode[STORY_ENTRY_HOOK + 3:before.bytecode_size]
            != before.bytecode[STORY_ENTRY_HOOK + 3:]):
        raise CampaignIntegrationError("An unrelated retail story instruction changed")
    components[5] = result
    return _rebuild(packed, components, (5,)), {
        "resource": STORY_RESOURCE, "field": 617, "entry_hook_pc": STORY_ENTRY_HOOK,
        "entry_routine_pc": entry_pc, "return_wrapper_pc": wrapper_pc,
        "replaced_call_hex": STORY_ENTRY_PREIMAGE.hex(),
        "old_story_bytecode_preserved_except_call": True,
        "original_postlaunch_pc": STORY_POSTLAUNCH, "original_next_field": 618,
        "original_dialogue_preserved": True, "gameplay_status": "untested",
    }


def _patch_clone(item: md.PreparedReplacement, contract: dict) -> tuple[bytes, dict]:
    _checked(item.bundle, contract["prepared_bundle"], f"Mass Driver field {item.target_field}")
    components = [part.data for part in parse_field(item.bundle).parts]
    script = components[5]
    edits = []
    for edit in contract["legacy_variable_edits"]:
        before = bytes.fromhex(edit["before"])
        script = md._patch_bytes(script, edit["pc"], before,
                                 before[:1] + md._u16(edit["new_variable"]) + before[3:])
        edits.append(edit)
    for edit in contract["media_selector_edits"]:
        script = md._patch_bytes(script, edit["pc"], bytes.fromhex(edit["before"]),
                                 bytes.fromhex(edit["after"]))
    changed = [5] if script != components[5] else []
    if item.target_field == 727:
        blocks = parse_dialogue(components[7]).blocks
        signs = {
            1: ("EAST PASSAGE\nGUIDANCE AND MATERIALS<Close>",
                "MAIN SERVICE HUB\nGUIDANCE AND MATERIALS<Close>"),
            2: ("WEST PASSAGE\nVERTICAL SERVICE SHAFT<Close>",
                "VERTICAL SERVICE SHAFT\nLAUNCH SUPPORT ACCESS<Close>"),
        }
        if len(blocks) != 5 or any(blocks[i].text != before for i, (before, _) in signs.items()):
            raise CampaignIntegrationError("Operations junction sign preimages changed")
        components[7] = encode_dialogue([
            DialogueBlockSpec(block.block_id, block.width, block.height,
                              signs[block.block_id][1] if block.block_id in signs else block.text)
            for block in blocks])
        changed.append(7)
    elif item.target_field == 729:
        editor = AtelScript(script)
        if editor.get_script_pointer(16, 2) != 0x026C:
            raise CampaignIntegrationError("Surface departure controller changed")
        blocks = parse_dialogue(components[7]).blocks
        if len(blocks) != 9:
            raise CampaignIntegrationError("Surface dialogue inventory changed")
        components[7] = encode_dialogue([
            *[DialogueBlockSpec(block.block_id, block.width, block.height, block.text) for block in blocks],
            DialogueBlockSpec(9, 58, 5, SURFACE_RETURN_TEXT),
        ])
        # This is a required story mission. A short response and a safe native
        # step back prevent entering the unmodified world map mid-interlude.
        action = (b"\x33\xFE\x54" + md._wait()
                  + md._dialogue_sequence((9,)) + md._wait()
                  + md._move_player(200, 0) + b"\xFE\x53\x00")
        editor.append_and_repoint(16, 2, action)
        script = editor.to_bytes()
        changed = [5, 7]
    elif item.target_field == 384:
        # The existing recovery dialogue and boarding animation are preserved.
        # Only their final destination changes, avoiding a second world-map
        # launch or a permanent detour out of the retail story.
        editor = AtelScript(script)
        pc = contract["recovery_worldmap_pc"]
        expected = md._worldmap(21, 1)
        script = md._patch_bytes(script, pc, expected,
                                 md._change_field(617, 2) + b"\x5B" * 5)
        changed = [5]
    components[5] = script
    result = _rebuild(item.bundle, components, tuple(changed)) if changed else item.bundle
    if item.target_field == 728 and result != item.bundle:
        raise CampaignIntegrationError("Protected Central Control scene changed")
    return result, {"field": item.target_field, "resource": item.bundle_id,
                    "legacy_operands_isolated": len(edits),
                    "tim_selectors_relocated": len(contract["media_selector_edits"]),
                    "changed_components": changed, "sha256": _sha(result)}


def _repack_archive(source: bytes, members: list[bytes]) -> bytes:
    count = int.from_bytes(source[:4], "little")
    if len(members) != count:
        raise CampaignIntegrationError("Archive member count changed")
    first = struct.unpack_from("<I", source, 4)[0]
    result = bytearray(source[:first])
    offsets = []
    for member in members:
        offsets.append(len(result))
        result.extend(member)
        result.extend(bytes((-len(result)) % 4))
    struct.pack_into(f"<{count}I", result, 4, *offsets)
    if archive_members(bytes(result), count) != tuple(member + bytes((-len(member)) % 4) for member in members):
        raise CampaignIntegrationError("Campaign archive repack changed an unselected member")
    return bytes(result)


def _compose_video_description(source: bytes) -> bytes:
    """Change item 109 only, keeping prior food and item repairs intact."""
    members = list(archive_members(source, 56))
    decoded = decode_member(members[14])
    rows = indexed_strings(decoded)
    item = rows[109]
    if bytes.fromhex(item["raw_hex"]) != b"\x01\x00" or (item["width"], item["height"]) != (0, 2):
        raise CampaignIntegrationError("Video Disk description no longer occupies an unused item slot")
    patched = md._replace_indexed_menu_string(
        decoded, entry_id=109, expected_text=b"\x01\x00", expected_dimensions=b"\x00\x02",
        replacement_text=bytes(PLAIN_ENCODE[c] for c in md.FACILITY_VIDEO_ITEM_DESCRIPTION) + b"\x00",
        replacement_dimensions=b"\x32\x01", label="Campaign Video Disk description")
    members[14] = md._compress_lzss_exact_complete_groups(patched)
    result = _repack_archive(source, members)
    before, after = indexed_strings(decoded), indexed_strings(decode_member(archive_members(result, 56)[14]))
    for index, (a, b) in enumerate(zip(before, after, strict=True)):
        if index != 109 and any(a[key] != b[key] for key in ("raw_hex", "width", "height")):
            raise CampaignIntegrationError(f"Campaign Video Disk changed description {index}")
    return result


def prepare_mass_driver_campaign(
    read: Callable[[int], bytes], *, input_root: Path, dialogue_root: Path,
    replacements: Mapping[int, bytes] | None = None,
) -> tuple[dict[int, bytes], dict]:
    """Compose the expansion into verified retail Disc 2, without writing media."""
    contract = _load_contract()
    current = dict(replacements or {})
    for record in contract["retail_resources"]:
        _checked(read(record["canonical_id"]), record,
                 f"Retail campaign resource {record['canonical_id']}")
    for canonical in ALLOCATED_RESOURCES:
        if read(canonical) != b"":
            raise CampaignIntegrationError(f"Campaign TIM destination {canonical} is not empty")
    fields = {row["field"]: row for row in contract["fields"]}
    result, room_reports = {}, []
    for spec in md.CLONES:
        item = md._prepare_clone(spec, Path(input_root), Path(dialogue_root))
        result[item.bundle_id], report = _patch_clone(item, fields[spec.target_field])
        result[item.graphics_id] = item.graphics
        room_reports.append(report)
    result[STORY_RESOURCE], story_report = _patch_story(read(STORY_RESOURCE))
    # Use the original isolated Guardian helper on retail Pedestal resources;
    # no standalone normalisation, player stats or Story Mode file is imported.
    guardian = build_isolated_guardian_resources(read(2748), read(2749))
    result.update(guardian.canonical_payloads())
    result[2593] = md._prepare_menu_shop_catalogs(Path(input_root)).bundle
    result[29] = md._prepare_facility_video_item_name(Path(input_root)).bundle
    result[2594] = _compose_video_description(current.get(2594, read(2594)))
    media = (*md._prepare_facility_video_resources(), *md._prepare_nuke_resources())
    if {item.bundle_id for item in media} != MEDIA_RELOCATION.keys():
        raise CampaignIntegrationError("Mass Driver optional-media inventory changed")
    for item in media:
        result[MEDIA_RELOCATION[item.bundle_id]] = item.bundle
    if result.keys() & FORBIDDEN_RESOURCES:
        raise CampaignIntegrationError("Standalone bootstrap or global overlay leaked into campaign")
    overlap = current.keys() & result.keys() - {2594}
    if overlap:
        raise CampaignIntegrationError(f"Campaign resources need explicit composition: {sorted(overlap)}")
    current.update(result)
    return current, {
        "format": "xenogears-mass-driver-campaign-audit-v1",
        "authorship": "Canon-conscious fan reconstruction; not recovered developer content",
        "story": story_report, "rooms": room_reports,
        "campaign_resources": sorted(result), "allocated_resources": sorted(ALLOCATED_RESOURCES),
        "tim_relocation": MEDIA_RELOCATION,
        "persistent_operands": {"phase": PHASE, "legacy_mirrors": LEGACY_VARIABLES,
                                "dungeon_and_arcade": list(range(0x03F0, 0x0400, 2))},
        "preserved": ["retail title and New Game", "initial GameState", "live character and Gear records",
                      "inventory, money, equipment, skills and world progress", "original story outcomes",
                      "all retail narrative TIMs", "protected Central Control scene and Miang memory"],
        "runtime_status": "untested",
        "remaining_acceptance": ["native in-campaign entry and both portraits",
                                 "normal combat with the live campaign loadout",
                                 "optional-media loading at relocated file selectors",
                                 "ordinary dungeon save/cold Continue",
                                 "launch, Gear recovery, original narration and field 618 return"],
    }
