"""Present the native Meld chamber as an observation scene, not an air floor.

Retail field 625 is a camera scene. Its two broad walkmesh triangles are not
a rendered deck: free movement lets the party walk through the containment
vessel. Restore a checked original camera view, retain models and animation,
hide the party as in the original scene, and offer reciprocal departures after
the existing exchange. No new lore or persistent state is introduced.
"""
from __future__ import annotations

import hashlib
import struct

from modules.soylent_system import base, build as campaign
from shared.tools.atel_primitives import immediate
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgscript import AtelScript


SCENE = 625
PARTY = (1, 2, 3)
INPUT_SCRIPT = (5588, "ca2cec5764b46e2bf448251ad2858fbde5cb68c77bc24a4365b4329a0e12446d")
INPUT_HEADER = (992, "8d4ff2b70cc5e44e91c8f5260d141100799ea4701c8807de33c11dffc5e077d8")
INPUT_DIALOGUE = (809, "e8177949436dbca59bc5de6159f189d5623f2dfca4e03f8d092cf5ade312b8b3")
PARTY_INIT = {
    1: (0x231, bytes.fromhex("16 FD 80 FE 0D FD 80 00")),
    2: (0x24D, bytes.fromhex("16 FE 80 FE 0D FE 80 00")),
    3: (0x258, bytes.fromhex("16 FF 80 FE 0D FF 80 00")),
}
FORWARD_BODY = bytes.fromhex("FE 54 98 6E 82 00 80 5B")
RETURN_BODY = bytes.fromhex("FE 54 98 72 82 01 80 5B")
# Retail625 director is entity0/update0020. At0188 its containment shot
# overrides target/eye around the suspended assembly (native model5 atY-750),
# rather than the new party's ground-level arrival. Keep those exact original
# coordinates; settle both camera channels in one step before any text.
NATIVE_CAMERA_PC = 0x0188
NATIVE_FOCAL_PC = 0x0138
NATIVE_FOCAL_RAMP = bytes.fromhex("B6 00 83 C2 81")
CAMERA_FOCAL_LENGTH = 768
NATIVE_CAMERA_OVERRIDES = bytes.fromhex(
    "61 D2 FF 8B 00 C7 FC E0 65 FA 04 98 FD F2 FB E0")
CAMERA_TARGET_XYZ = (-46, -825, 139)
CAMERA_EYE_XYZ = (1274, -1038, -616)
OBSERVATION_CAMERA = (b"\x99" + bytes.fromhex("B6 00 83 00 80") + NATIVE_CAMERA_OVERRIDES
    + b"\x63" + NATIVE_CAMERA_OVERRIDES[1:8]
    + b"\xA3" + NATIVE_CAMERA_OVERRIDES[9:16]
    + bytes.fromhex("AC 80 00 80 AC 81 00 80 EF 03 80"))
MENU = "CONTAINMENT CHAMBER\n<Opcode:01:FF>    Continue\n    Return<Close>"
# Existing text, separated into native speaker windows. The original combined
# block remains stored byte for byte; these copies only remove printed names.
PRESENTATION = (
    "Bodies have been fused\ntogether inside the barrier.<New>Some of the faces still look\nhuman.<Close>",
    '"They\'re looking at us..."<Close>',
    '"Doc... Can we help them?"<Close>',
    '"For now, we must keep\ncontainment intact. There are\npeople on both sides."<Close>',
    '"They\'re still looking at us.\nWe have to keep going."<Close>',
)


def _identity(data):
    return len(data), hashlib.sha256(data).hexdigest()


def _drain(routine):
    routine.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, routine.pc))
    routine.emit(base.mass_driver._wait())


def _show(routine, block, actor=None):
    routine.emit((b"\xF5" if actor is None else b"\xFC" + bytes((actor,)))
                 + struct.pack("<H", block) + b"\x01\x9C")
    _drain(routine)


def observation_action(pc, presentation_ids, menu_id):
    """Witness first, then commit the existing bit and permit either exit."""
    r = base.mass_driver._RoutineBuilder(pc)
    r.emit(b"\xFE\x54\xF7" + immediate(1200) + immediate(0))
    r.emit(OBSERVATION_CAMERA)
    _drain(r)
    r.jump_if_bit_clear(campaign.STATE_OPERAND, campaign.SECURED_BIT_MASK, "unsecured")
    _show(r, 6)
    r.jump("menu")
    r.label("unsecured")
    r.jump_if_bit_clear(campaign.STATE_OPERAND, campaign.MELD_BIT_MASK, "witness")
    _show(r, presentation_ids[4], 2)
    r.jump("menu")
    r.label("witness")
    for block, actor in zip(presentation_ids[:4], (None, 2, 1, 3), strict=True):
        _show(r, block, actor)
    r.emit(campaign._set_bit(campaign.STATE_OPERAND, campaign.MELD_BIT_INDEX))
    r.label("menu")
    # FC borrows the speaker's portrait into the director. Native portrait
    # selector FC means "none"; restore it for the neutral chamber choices.
    r.emit(b"\xFE\x0D\xFC\x80")
    # The view deliberately leaves this director offscreen (native m4/0200).
    # A mode0/flags00 window then auto-closes and can reuse the prior choice.
    # Mode3 anchors choices to the screen; flag01 keeps this offscreen-owned
    # window open until the player actually selects a departure.
    r.emit(b"\xF5" + struct.pack("<H", menu_id) + b"\x01\xA9\x12\x9C")
    _drain(r)
    r.jump_if_not_equal(0x14, 1, "return_or_cancel")
    r.emit(FORWARD_BODY)
    r.label("return_or_cancel")
    r.jump_if_not_equal(0x14, 2, "menu")
    r.emit(RETURN_BODY)
    return r.finish()


def prepare_meld_observation(prepared):
    if prepared.spec.identity.scene != SCENE:
        return prepared
    if (_identity(prepared.components[5]) != INPUT_SCRIPT
            or _identity(prepared.header) != INPUT_HEADER
            or _identity(prepared.components[7]) != INPUT_DIALOGUE):
        raise campaign.SurfaceCampaignBuildError("Meld observation requires the reviewed canonical chamber")
    editor = AtelScript(prepared.components[5])
    if (editor.entity_count != 36 or editor.get_script_pointer(0, 1) != 0x230
            or editor.bytecode[0x230] != 0
            or editor.bytecode[0xAF8:0xB00] != FORWARD_BODY
            or editor.bytecode[0xAD6:0xADE] != RETURN_BODY):
        raise campaign.SurfaceCampaignBuildError("Meld camera director or reciprocal departures changed")
    if (editor.bytecode[NATIVE_CAMERA_PC:NATIVE_CAMERA_PC + len(NATIVE_CAMERA_OVERRIDES)] != NATIVE_CAMERA_OVERRIDES
            or editor.bytecode[NATIVE_FOCAL_PC:NATIVE_FOCAL_PC + len(NATIVE_FOCAL_RAMP)] != NATIVE_FOCAL_RAMP):
        raise campaign.SurfaceCampaignBuildError("Meld native containment camera shot changed")
    for entity, (pc, body) in PARTY_INIT.items():
        if (editor.get_script_pointer(entity, 0) != pc or editor.bytecode[pc:pc + len(body)] != body
                or editor.get_script_pointer(entity, 1) != 0xA80):
            raise campaign.SurfaceCampaignBuildError("Meld party initialization changed")
        editor.append_and_repoint(entity, 0, body[:-1] + b"\x23\x00")
        editor.append_and_repoint(entity, 1, b"\x23\x00")
    dialogue, presentation_ids = campaign._append_dialogue(prepared.components[7], PRESENTATION)
    dialogue, (menu_id,) = campaign._append_dialogue(dialogue, (MENU,), height=4)
    editor.append_and_repoint(0, 1, observation_action(editor.bytecode_size, presentation_ids, menu_id))
    return campaign._rebuild_field(
        prepared, editor=editor, dialogue=dialogue,
        role_suffix="native camera observation with speaker portraits and explicit reciprocal departures",
    )


def observation_metadata(prepared):
    editor = AtelScript(prepared.components[5])
    blocks = parse_dialogue(prepared.components[7]).blocks
    menu = [b.block_id for b in blocks if b.text == MENU]
    if len(menu) != 1:
        raise campaign.SurfaceCampaignBuildError("Meld observation menu is absent or ambiguous")
    return {
        "field": SCENE, "director": [0, 1], "action_pc": editor.get_script_pointer(0, 1),
        "party": list(PARTY), "presentation": "Checked retail containment view; party offscreen; native speaker portraits",
        "observation_camera": {"retail_director": [0, 1, 0x0020],
            "native_shot_pc": NATIVE_CAMERA_PC, "target_xyz": list(CAMERA_TARGET_XYZ),
            "eye_xyz": list(CAMERA_EYE_XYZ), "focal_length": CAMERA_FOCAL_LENGTH,
            "native_focal_pc": NATIVE_FOCAL_PC, "settlement": "Both native camera channels, one step before dialogue",
            "arrival_independent": True},
        "free_roam": False, "random_encounters": False,
        "menu_dialogue_id": menu[0], "choices": ["Continue", "Return"],
        "destinations": {"Continue": [622, 0], "Return": [626, 1]},
        "witness_operand": campaign.STATE_OPERAND, "witness_bit": campaign.MELD_BIT_INDEX,
        "witness_commit": "After the complete existing exchange closes",
        "new_persistent_state": False,
        "models_camera_walkmesh_original_dialogue": "Models, walkmesh and old dialogue preserved; camera uses the checked retail0188 containment shot",
    }
