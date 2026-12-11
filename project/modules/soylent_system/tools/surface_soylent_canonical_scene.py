"""Restore field 622's canonical post-Sufal mercy and Sophia echo.

Final adapter, after the unchanged V240 music/identity pass and dialogue-only
polish, before the native-save adapter. No source, battle, save or title asset
is imported from an old builder. Native staging fragments below are checked
against the preserved field bytecode before use. Runtime acceptance is separate.
"""
from __future__ import annotations

import hashlib
import struct

from modules.soylent_system import base, build as campaign
from modules.soylent_system.tools import surface_soylent_story_finish as story
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgscript import AtelScript


SCENE = 622
BOSS_ENTITY = 29
PARTY_ENTITIES = (2, 3, 4)  # Fei, Elly, Citan, as in the original scene.
SOPHIA_ENTITY = 6
ORIGINAL_DIALOGUE_COUNT = 62
PHASE = 0x07C0  # Field-local; never included in an ordinary memory-card save.
NATIVE_CROWD_RELEASE = 0x040C
INPUT_SCRIPT_IDENTITY = (7400, "9b45623a0a752fb9f049b2f72f5ddbe2799ff1ee4d2ca6fcd253c2e40736cadd")

# Exact original 622 fragments, still retained by V240. FE60/61 is the
# original blood-mercy presentation handoff, not a guessed presentation ID or new asset.
NATIVE_FRAGMENTS = {
    "blood_presentation": (0x05ED, bytes.fromhex("FE 60 08 80 00 80 84 83 02 80 FE 61")),
    "fallen_mass": (0x0149, bytes.fromhex("22 FE 03 00 8C FE 1C D4 FE 9A 01 00 00 E0 5F 02 2C 18 00")),
    "sword_load": (0x0321, bytes.fromhex("FE 4A 50 80 FE 4B")),
    "sword_draw": (0x0334, bytes.fromhex("FE 4D 00 26 1E 80 2C FF")),
    "echo_in": (0x0021, bytes.fromhex("F1 00 80 80 80 80 80 80 80 01 80 25 03 24 06 26 02 80 07 06 65 F1 03 80 91 80 91 80 00 80 10 80 26 10 80")),
    "echo_out": (0x0045, bytes.fromhex("F1 00 80 80 80 80 80 80 80 01 80 24 03 26 02 80 07 06 64 F1 02 80 00 80 00 80 00 80 10 80 26 10 80")),
    "crowd_dispatch": (0x060F, bytes.fromhex(
        "07 08 65 07 09 65 07 0A 65 07 0B 65 07 0C 65 07 0D 65 "
        "07 0E 66 07 0F 65 07 10 65 07 11 66 07 12 66 07 13 65 "
        "07 14 66 07 15 65 07 16 65 07 17 66 07 18 65 07 19 65")),
}

# The original after-presentation relocation scripts. Keep the two authored
# people whose native action hides them (14/23), and the original hidden extra
# (25), unchanged. The other fifteen move onto the native outer platform.
CROWD_RELOCATIONS = tuple((entity, 6 if entity in (17, 18, 20) else 5)
                          for entity in range(8, 25) if entity not in (14, 23))

# Native postbattle camera coordinates, (x,y,z). These are the original
# request, address, Sophia and Fei/Elly reaction compositions respectively.
SHOTS = {
    "request": ((-288, 355, -69), (-1102, -892, -442)),
    "address": ((124, 582, -74), (-1328, 277, -419)),
    "echo": ((-77, 503, -102), (-1012, -632, -552)),
    "response": ((81, 1281, 34), (-176, -210, -286)),
}


def _set(variable, value):
    return b"\x35" + struct.pack("<HHB", variable, value & 0xFFFF, 0x40)


def _wait(frames=0):
    return b"\x26" + struct.pack("<H", frames | 0x8000)


def _relocate_crowd():
    # Native priority3 tasks stop after their first random turn/wait once040C
    # is1. This preserves the original actor routines without permanent loops
    # or any alteration to the player's authored Cross dialogue scripts.
    return _set(NATIVE_CROWD_RELEASE, 1) + b"".join(
        bytes((0x07, entity, 0x60 | slot)) for entity, slot in CROWD_RELOCATIONS)


def completed_arrival_update(pc):
    """Apply the original gathering once on a completed-room load.

    Entity updates begin after all init scripts. STOP would restart this
    routine every frame, so both branches park in a yielding native idle loop.
    No extra persistent flag or field-local latch is required. Higher-priority
    original Sophia scripts on this director remain available.
    """
    r = base.mass_driver._RoutineBuilder(pc)
    r.jump_if_bit_clear(campaign.STATE_OPERAND, campaign.SECURED_BIT_MASK, "idle")
    r.emit(_relocate_crowd())
    r.label("idle")
    r.emit(_wait())
    r.jump("idle")
    return r.finish()


def _position(x, z, direction):
    return b"\x19" + struct.pack("<hh", x, z) + b"\xC0\x1A\x00\x5F" + bytes((direction,))


def _walk(x, z, steps=120):
    # Canonical bounded movement helper; unlike native 4A it cannot wait on
    # a collision forever. Original start/end points and room geometry remain.
    return base.mass_driver._party_actor_waypoint_script(x=x, z=z, max_steps=steps)[:-1]


def party_update(pc, entity):
    """Use the already-scheduled party update, never allocate a locked leader.

    A7 is retained for ordinary play. During the scene, each actor holds its
    native position/facing instead of following Fei. Only the field-local phase
    controls this; ending the scene returns all three to A7 on the next tick.
    """
    r = base.mass_driver._RoutineBuilder(pc)
    r.jump_if_equal(PHASE, 0, "normal")
    if entity == 2:
        r.emit(_position(-264, 214, 2))
    elif entity == 3:
        r.emit(_position(-652, -170, 2) + b"\x21\x80\x81" + _walk(-419, 194))
    elif entity == 4:
        r.emit(_position(-492, 239, 2))
    else:
        raise campaign.SurfaceCampaignBuildError("Unexpected canonical scene party entity")
    r.label("request")
    r.jump_if_equal(PHASE, 0, "cleanup")
    r.jump_if_not_equal(PHASE, 1, "mercy")
    r.emit(b"\x6F" + bytes((4 if entity == 3 else 3,)) + _wait())
    r.jump("request")
    r.label("mercy")
    if entity == 3:
        r.emit(_walk(-350, 306))  # Original Elly approach before the presentation.
    elif entity == 4:
        r.emit(NATIVE_FRAGMENTS["sword_load"][1] + NATIVE_FRAGMENTS["sword_draw"][1])
    r.label("presentation")
    r.jump_if_equal(PHASE, 0, "cleanup")
    r.jump_if_not_equal(PHASE, 2, "address")
    r.emit(_wait())
    r.jump("presentation")
    r.label("address")
    if entity == 3:
        r.emit(_position(-66, 645, 6))  # Original live address position.
    r.label("hold")
    r.jump_if_equal(PHASE, 0, "cleanup")
    r.jump_if_not_equal(PHASE, 3, "response")
    r.emit((b"" if entity == 3 else b"\x6F\x03") + _wait())
    r.jump("hold")
    r.label("response")
    if entity == 2:
        r.emit(_walk(-2, 637, steps=220) + b"\x6F\x03")
    r.label("response_hold")
    r.jump_if_equal(PHASE, 0, "cleanup")
    r.emit(b"\x6F" + bytes((2 if entity == 3 else 3,)) + _wait())
    r.jump("response_hold")
    r.label("cleanup")
    r.emit(b"\x21\x00\x81\x2C\xFF")
    r.label("normal")
    r.emit(b"\xA7\x00")
    return r.finish()


def _shot(name, *, first=False):
    target, eye = SHOTS[name]
    shot = base.mass_driver.HistoricalCameraShot(target=target, eye=eye,
                                                transition_frames=0, dialogues=())
    return base.mass_driver._historical_camera_shot_body(
        shot, enter_camera_mode=first, allow_silent=True,
    )


def _dialogue(actor, block, flags):
    # Original FC actor-relative portrait/window form, followed by an explicit
    # release drain so held Cross cannot consume the following dramatic beat.
    return b"\xFC" + bytes((actor,)) + struct.pack("<H", block) + bytes((flags,)) + b"\x9C"


def _speaker_window_texts(dialogue):
    """Copy reviewed39/40 wording; only printed speaker labels are omitted."""
    from modules.soylent_system.tools import surface_soylent_canonical_dialogue as wording
    blocks = parse_dialogue(dialogue).blocks
    reviewed = {item["id"]: item["text"] for item in wording.CHANGES[SCENE]}
    if len(blocks) < ORIGINAL_DIALOGUE_COUNT or any(blocks[i].text != reviewed[i] for i in (39, 40)):
        raise campaign.SurfaceCampaignBuildError("Canonical speaker windows require the reviewed39/40 wording")
    opening = blocks[39].text.removesuffix("<Close>").split("<New>")
    closing = blocks[40].text.removesuffix("<Close>").split("<New>")
    if (len(opening) != 4 or len(closing) != 4
            or not opening[2].startswith("Elly\n") or not opening[3].startswith("Fei\n")
            or any(not text.startswith(name + "\n") for text, name in zip(closing[:3], ("Citan", "Elly", "Fei"), strict=True))):
        raise campaign.SurfaceCampaignBuildError("Canonical speaker-window attribution changed")
    return ("<New>".join(opening[:2]) + "<Close>",
            opening[2].removeprefix("Elly\n") + "<Close>",
            opening[3].removeprefix("Fei\n") + "<Close>",
            *(text.removeprefix(name + "\n") + "<Close>"
              for text, name in zip(closing[:3], ("Citan", "Elly", "Fei"), strict=True)),
            closing[3] + "<Close>")


def _append_speaker_windows(dialogue):
    if len(parse_dialogue(dialogue).blocks) != ORIGINAL_DIALOGUE_COUNT:
        raise campaign.SurfaceCampaignBuildError("Canonical speaker-window dialogue inventory changed")
    rebuilt, ids = campaign._append_dialogue(dialogue, _speaker_window_texts(dialogue))
    return rebuilt, ids[:3], ids[3:]


def _speaker_window_ids(dialogue):
    blocks = parse_dialogue(dialogue).blocks
    texts = _speaker_window_texts(dialogue)
    ids = []
    for text in texts:
        matches = [block.block_id for block in blocks[ORIGINAL_DIALOGUE_COUNT:] if block.text == text]
        if len(matches) != 1:
            raise campaign.SurfaceCampaignBuildError("Canonical speaker window absent or ambiguous")
        ids.append(matches[0])
    return tuple(ids[:3]), tuple(ids[3:])


def _presentation_window(routine, actor, block):
    if actor is None:
        # FC borrows a portrait into this director. Clear it explicitly for
        # neutral text; F5 and D2 do not reset a previous speaker's portrait.
        routine.emit(bytes.fromhex("FE 0D FC 80") + b"\xF5" + struct.pack("<H", block) + b"\x01\x9C")
    else:
        # Keep windows open even when cinematic framing leaves their owner
        # offscreen; native flag01 suppresses automatic offscreen closure.
        routine.emit(_dialogue(actor, block, 1))
    routine.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, routine.pc) + _wait())


def canonical_boss_action(pc, *, opening_ids, closing_ids):
    r = base.mass_driver._RoutineBuilder(pc)
    r.jump_if_bit_clear(campaign.STATE_OPERAND, campaign.SECURED_BIT_MASK, "pending")
    r.emit(_set(PHASE, 0))
    r.emit(campaign._clear_bit(campaign.STATE_OPERAND, campaign.FINALE_EPILOGUE_PENDING_BIT_INDEX))
    r.emit(campaign._repeatable_dialogue_action(41, r.pc))
    r.label("pending")
    r.emit(b"\x33\xFE\x54")
    r.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, r.pc) + _wait())
    r.jump_if_bit_clear(campaign.STATE_OPERAND, campaign.FINALE_EPILOGUE_PENDING_BIT_MASK, "battle")
    r.jump("mercy")
    r.label("battle")
    for actor, block in zip((None, 3, 2), opening_ids, strict=True):
        _presentation_window(r, actor, block)
    r.emit(bytes.fromhex("71 09 80 FE 7F"))
    r.emit(campaign._set_bit(campaign.STATE_OPERAND, campaign.FINALE_EPILOGUE_PENDING_BIT_INDEX))
    r.label("mercy")
    # Pending-victory recovery deliberately restarts only the postbattle scene.
    # The original forced-party replacement and GameProgress write are omitted.
    r.emit(bytes.fromhex("F1 02 80 FF 80 FF 80 FF 80 01 80"))
    r.emit(_set(PHASE, 1) + b"\x07\x01\x66" + _shot("request", first=True))
    r.emit(bytes.fromhex("F1 02 80 00 80 00 80 00 80 32 80") + _wait(180))
    r.emit(_dialogue(3, 7, 1))
    r.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, r.pc) + _wait())
    r.emit(_set(PHASE, 2) + _wait(140))
    r.emit(bytes.fromhex("F1 02 80 FF 80 FF 80 FF 80 14 80") + _wait(20))
    r.emit(NATIVE_FRAGMENTS["blood_presentation"][1] + b"\xFE\x54" + _relocate_crowd())
    r.emit(_set(PHASE, 3) + b"\x25\x01\x75\x1E\x80" + _wait(8))
    r.emit(_shot("address") + bytes.fromhex("F1 02 80 00 80 00 80 00 80 20 80") + _wait(32))
    for entity, _text in base.GENERATION_NPC_DIALOGUES:
        r.emit(b"\xFE\x17" + bytes((entity, 3)))
    for block in (8, 9):
        r.emit(_dialogue(3, block, 5))
        r.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, r.pc) + _wait())
    r.emit(_shot("echo") + NATIVE_FRAGMENTS["echo_in"][1])
    r.emit(_dialogue(6, 10, 9))
    r.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, r.pc) + _wait())
    r.emit(NATIVE_FRAGMENTS["echo_out"][1] + _dialogue(3, 11, 5))
    r.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, r.pc) + _wait())
    r.emit(NATIVE_FRAGMENTS["echo_in"][1] + _dialogue(6, 12, 9))
    r.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, r.pc) + _wait())
    r.emit(NATIVE_FRAGMENTS["echo_out"][1] + b"\x25\x06\x24\x03")
    r.emit(_set(PHASE, 4) + _wait(240) + _shot("response"))
    for actor, block, flags in ((2, 13, 17), (3, 14, 17), (2, 15, 1), (3, 16, 17), (2, 17, 17)):
        r.emit(_dialogue(actor, block, flags))
        r.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, r.pc) + _wait())
    # Local shutdown follows the human exchange, never replaces it. Commit
    # completion only after this receipt closes. Original save/return carriers
    # and the source field's normal resume initializer are untouched.
    r.emit(campaign.PROGRESSION_CONFIRM_SOUND)
    for actor, block in zip((4, 3, 2, None), closing_ids, strict=True):
        _presentation_window(r, actor, block)
    r.emit(_set(PHASE, 0) + _wait(2))
    r.emit(base.mass_driver._historical_camera_release_body() + b"\x75" + struct.pack("<H", campaign.KRELIAN_LAB_MUSIC_ID | 0x8000))
    r.emit(bytes.fromhex("FE 0D FC 80"))
    r.emit(campaign._set_bit(campaign.STATE_OPERAND, campaign.SECURED_BIT_INDEX))
    r.emit(campaign._clear_bit(campaign.STATE_OPERAND, campaign.FINALE_EPILOGUE_PENDING_BIT_INDEX))
    r.emit(b"\xFE\x53\x00")
    return r.finish()


def prepare_canonical_scene(prepared):
    if prepared.spec.identity.scene != SCENE:
        return prepared
    data = prepared.components[campaign.SCRIPT_INDEX]
    if (len(data), hashlib.sha256(data).hexdigest()) != INPUT_SCRIPT_IDENTITY:
        raise campaign.SurfaceCampaignBuildError("Canonical scene requires the exact final V240 script before save adaptation")
    editor = AtelScript(data)
    for name, (pc, body) in NATIVE_FRAGMENTS.items():
        if editor.bytecode[pc:pc + len(body)] != body:
            raise campaign.SurfaceCampaignBuildError(f"Original mercy fragment changed: {name}")
    if struct.pack("<H", PHASE) in editor.bytecode:
        raise campaign.SurfaceCampaignBuildError("Canonical scene local phase word is already used")
    blocks = parse_dialogue(prepared.components[7]).blocks
    from modules.soylent_system.tools import surface_soylent_canonical_dialogue as wording
    menu = wording.dialogue_id_for_text(SCENE, blocks, story.BOSS_CONFIRM_TEXT)
    cancel = wording.dialogue_id_for_text(SCENE, blocks, story.BOSS_CANCEL_TEXT)
    outer = editor.get_script_pointer(BOSS_ENTITY, 2)
    if editor.bytecode[outer + 8] != 1:
        raise campaign.SurfaceCampaignBuildError("Original boss confirmation handoff changed")
    native = struct.unpack_from("<H", editor.bytecode, outer + 9)[0]
    expected = story.boss_confirmation_action(outer, native, menu, cancel)
    if editor.bytecode[outer:outer + len(expected)] != expected:
        raise campaign.SurfaceCampaignBuildError("Original boss confirmation changed")
    old_boss = campaign._boss_action(pre_dialogue_id=39, post_dialogue_id=40, already_dialogue_id=41, routine_pc=native)
    if editor.bytecode[native:native + len(old_boss)] != old_boss:
        raise campaign.SurfaceCampaignBuildError("Original boss recovery/commit contract changed")
    for entity in PARTY_ENTITIES:
        pointer = editor.get_script_pointer(entity, 1)
        if editor.bytecode[pointer:pointer + 2] != b"\xA7\x00":
            raise campaign.SurfaceCampaignBuildError("Party update no longer has its native idle body")
        editor.append_and_repoint(entity, 1, party_update(editor.bytecode_size, entity))

    update = editor.get_script_pointer(0, 1)
    if update != 0x0020 or editor.bytecode[update] != 0:
        raise campaign.SurfaceCampaignBuildError("Generation director no longer has its stopped update")
    editor.append_and_repoint(0, 1, completed_arrival_update(editor.bytecode_size))
    dialogue, opening_ids, closing_ids = _append_speaker_windows(prepared.components[7])
    boss = editor.append_raw_routine(canonical_boss_action(editor.bytecode_size,
        opening_ids=opening_ids, closing_ids=closing_ids))
    editor.append_and_repoint(BOSS_ENTITY, 2, story.boss_confirmation_action(editor.bytecode_size, boss, menu, cancel))
    return campaign._rebuild_field(prepared, editor=editor, dialogue=dialogue,
        role_suffix="canonical sword/blood mercy, live address, staged Sophia echo and portrait-correct native save-safe closure")


def scene_metadata(prepared):
    if prepared.spec.identity.scene != SCENE:
        return {}
    editor = AtelScript(prepared.components[campaign.SCRIPT_INDEX])
    opening_ids, closing_ids = _speaker_window_ids(prepared.components[7])
    return {"field": SCENE, "boss_entity": BOSS_ENTITY,
            "action_pc": editor.get_script_pointer(BOSS_ENTITY, 2),
            "dialogue_ids": [*opening_ids, *range(7, 18), *closing_ids],
            "opening_windows": [{"block": block, "actor": actor} for actor, block in zip((None, 3, 2), opening_ids, strict=True)],
            "closing_windows": [{"block": block, "actor": actor} for actor, block in zip((4, 3, 2, None), closing_ids, strict=True)],
            "stored_dialogue_preservation": "All original62 blocks, including0-21 and39/40, byte-for-byte unchanged",
            "neutral_windows": "Explicit portrait clear; all speaker windows use their native party actor",
            "crowd_after_mercy_and_completed_load": {
                "native_release_operand": NATIVE_CROWD_RELEASE,
                "relocations": [{"entity": entity, "native_slot": slot}
                                for entity, slot in CROWD_RELOCATIONS],
                "visible_dialogue_actors_preserved": list(range(8, 25)),
                "queue_actors_unchanged": [14, 23],
                "arrival_update_pc": editor.get_script_pointer(0, 1),
                "repeats": "One-shot load decision, then yielding idle; no repeated dispatch",
            },
            "presentation": "Exact original 622 blood-mercy FE60/61 handoff; media type requires native verification",
            "local_phase_operand": PHASE, "new_persistent_state": False,
            "party_updates": {entity: editor.get_script_pointer(entity, 1) for entity in PARTY_ENTITIES},
            "completion": "Native battle9; pending victory replays mercy only; secured commits after the full exchange and closure",
            "runtime_acceptance": "Required: blood-mercy presentation, blocking/facing, Sophia echo, control return and native Save/Continue"}
