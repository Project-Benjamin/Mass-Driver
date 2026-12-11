"""Present the M-Project machinery as a contained control scene.

Field 626 was a native camera scene. Its two broad floor triangles do not
describe a deck around the vats. Keep the original models and machinery
updates, hide the party, and dispatch the existing three control actions from
one native menu. No invented floor, elevation, or offscreen walk is required.
"""
from __future__ import annotations

import hashlib
from dataclasses import replace

from modules.soylent_system import base, build as campaign
from modules.soylent_system.tools import surface_soylent_completion as completion
from shared.tools.atel_primitives import immediate
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgencounter import EncounterTable
from shared.tools.xgscript import AtelScript


SCENE = 626
DIRECTOR_ENTITY = 0
PARTY_ENTITIES = (2, 3, 4)
CONTROL_ENTITIES = (59, 60, 61)
FORWARD_ENTITY = 1
MENU_WIDTH = 58
MENU_HEIGHT = 6
MENU_TEXT = (
    "M-PROJECT CONTROLS\n"
    "<Opcode:01:FF>    Fusion\n"
    "    Pattern\n"
    "    Containment\n"
    "    Continue\n"
    "    Return<Close>"
)
INPUT_SCRIPT_IDENTITY = (
    9306, "67a89bc2a26a141f7f190ea97b0ef92f10be9869100d1e5bf4b864a3f7f414e6",
)
INPUT_HEADER_IDENTITY = (
    1888, "1126659675fdcebcba4c958c42014eabf6dce217a0a8947f54426c17578d62ff",
)
GEOMETRY_IDENTITIES = {
    1: (1184, "6bd88f65db1b7b0f147189ac7198019266f8973d67ebba339c6fbdbbaa1bcfe6"),
    2: (31568, "74a2fc5a9c5a8248e968128d847c02e7c5a7d16338260cfcc02a2b4413439e0d"),
}
HIDE_PARTY_UPDATE = b"\x23\x00"
# F7/count zero explicitly clears the carried random-encounter timer. The
# period is immaterial with no entries, but is still a valid native immediate.
CLEAR_ENCOUNTERS = b"\xF7" + immediate(1200) + immediate(0)


def _identity(data):
    return len(data), hashlib.sha256(data).hexdigest()


def _drain(routine):
    routine.emit(campaign.base.mass_driver._wait_for_pad_release(
        campaign.base.mass_driver.PAD_MASK_CROSS, routine.pc,
    ))
    routine.emit(campaign.base.mass_driver._wait())


def control_scene(routine_pc: int, menu_id: int) -> bytes:
    """Use existing actions, including their checked safe-commit gate."""
    routine = base.mass_driver._RoutineBuilder(routine_pc)
    routine.emit(CLEAR_ENCOUNTERS + b"\x33\xFE\x54")
    routine.label("menu")
    routine.emit(b"\xFE\x54")
    _drain(routine)
    routine.emit(base.mass_driver._choice_dialog(menu_id))
    routine.emit(b"\xA9\x15\x9C")
    _drain(routine)
    for selection, entity in enumerate(CONTROL_ENTITIES, start=1):
        routine.jump_if_not_equal(0x0014, selection, f"after_{selection}")
        # The original action owns status, help, staged choices and receipts.
        # It never commits the persistent safe-state bit on its own.
        routine.emit(bytes((0x09, entity, 0x22)))
        routine.jump("menu")
        routine.label(f"after_{selection}")
    routine.jump_if_not_equal(0x0014, 4, "check_return")
    # Existing action 1/2 denies unsafe settings, commits only after its
    # receipt closes, and then uses its original direct field transition.
    routine.emit(bytes((0x09, FORWARD_ENTITY, 0x22)))
    routine.jump("menu")
    routine.label("check_return")
    routine.jump_if_not_equal(0x0014, 5, "menu")
    routine.emit(b"\xFE\x54" + base._change_field(624, 1) + b"\x5B")
    return routine.finish()


def prepare_core_control_scene(prepared: base.PreparedField) -> base.PreparedField:
    if prepared.spec.identity.scene != SCENE:
        return prepared
    if _identity(prepared.components[5]) != INPUT_SCRIPT_IDENTITY:
        raise campaign.SurfaceCampaignBuildError("Core control-scene input script changed")
    if _identity(prepared.header) != INPUT_HEADER_IDENTITY:
        raise campaign.SurfaceCampaignBuildError("Core control-scene input header changed")
    for index, expected in GEOMETRY_IDENTITIES.items():
        if _identity(prepared.components[index]) != expected:
            raise campaign.SurfaceCampaignBuildError(
                f"Core control-scene geometry component {index} changed"
            )
    # Returning through the old north entry would put the control view behind
    # a foreground support column. Both approaches use the native south
    # machinery composition, with no visible actor relocation or floor edit.
    entry_edit = base.EntryEdit(
        1, base.FieldEntry(0, 350, 0, 4, 4),
        base.FieldEntry(0, -400, 0, 0, 0), 1,
    )
    editor = AtelScript(base._patch_entry(prepared.components[5], entry_edit))
    if completion._console_entities(editor, campaign.CORE_CONSOLES) != CONTROL_ENTITIES:
        raise campaign.SurfaceCampaignBuildError("Core machinery controls changed")
    blocks = parse_dialogue(prepared.components[7]).blocks
    if any(block.text == MENU_TEXT for block in blocks):
        raise campaign.SurfaceCampaignBuildError("Core control scene is already installed")
    old_actions = tuple(editor.get_script_pointer(entity, 2)
                        for entity in (*CONTROL_ENTITIES, FORWARD_ENTITY))
    # Keep the original PC creation and portrait setup; only visibility is
    # added. The native visual/machinery actors and their scripts stay exact.
    init_bodies = []
    for entity, party_index in zip(PARTY_ENTITIES, (0xFD, 0xFE, 0xFF), strict=True):
        pc = editor.get_script_pointer(entity, 0)
        expected = bytes((0x16, party_index, 0x80, 0xFE, 0x0D,
                          party_index, 0x80, 0x00))
        if editor.bytecode[pc:pc + len(expected)] != expected:
            raise campaign.SurfaceCampaignBuildError("Core party initializer changed")
        init_bodies.append(expected[:-1] + HIDE_PARTY_UPDATE)
    dialogue, (menu_id,) = campaign._append_dialogue(
        prepared.components[7], (MENU_TEXT,), width=MENU_WIDTH, height=MENU_HEIGHT,
    )
    for entity, body in zip(PARTY_ENTITIES, init_bodies, strict=True):
        editor.append_and_repoint(entity, 0, body)
    hide_pc = editor.append_raw_routine(HIDE_PARTY_UPDATE)
    for entity in PARTY_ENTITIES:
        editor.set_script_pointer(entity, 1, hide_pc)
    editor.append_and_repoint(DIRECTOR_ENTITY, 1,
                             control_scene(editor.bytecode_size, menu_id))
    if tuple(editor.get_script_pointer(entity, 2)
             for entity in (*CONTROL_ENTITIES, FORWARD_ENTITY)) != old_actions:
        raise campaign.SurfaceCampaignBuildError("Core control action was replaced")
    table = EncounterTable(prepared.components[6])
    quiet = bytearray(table.to_bytes())
    quiet[512:528] = bytes(16)
    result = campaign._rebuild_field(
        prepared, editor=editor, dialogue=dialogue, component_updates={6: bytes(quiet)},
        role_suffix=("contained M-Project control scene; native machinery retained; "
                     "party hidden; existing staged controls and safe commit; "
                     "explicit Continue/Return; carried random timer cleared"),
    )
    return replace(result, spec=replace(
        result.spec,
        entry_edits=tuple(
            replace(edit, playable=entry_edit.playable, triangle=1)
            if edit.parameter == 1 else edit
            for edit in result.spec.entry_edits
        ),
    ))


def scene_metadata(prepared: base.PreparedField) -> dict[str, object]:
    blocks = parse_dialogue(prepared.components[7]).blocks
    matches = [block.block_id for block in blocks if block.text == MENU_TEXT]
    if matches != [len(blocks) - 1]:
        raise campaign.SurfaceCampaignBuildError("Core control-scene menu is absent")
    return {
        "field": SCENE, "presentation": "contained machinery-control scene",
        "menu_dialogue_id": matches[0], "menu_height": MENU_HEIGHT,
        "choices": ["Fusion", "Pattern", "Containment", "Continue", "Return"],
        "director": {"entity": DIRECTOR_ENTITY, "script": 1},
        "existing_control_actions": [[entity, 2] for entity in CONTROL_ENTITIES],
        "existing_safe_commit_action": [FORWARD_ENTITY, 2],
        "continue_destination": [625, 0], "return_destination": [624, 1],
        "free_walking": False, "party_presentation": "hidden",
        "both_entry_compositions": {"position": [0, -400], "camera_direction": 0},
        "random_encounters": False, "explicit_carried_timer_clear_count": 0,
        "geometry_graphics_and_native_machinery_updates": "unchanged",
    }
