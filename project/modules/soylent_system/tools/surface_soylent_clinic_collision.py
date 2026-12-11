"""Keep the clinic physician's scheduled sequence runnable beside the player.

Native contact script 3 runs at priority 4, ahead of update priority 7. The
physician's unused contact entry is STOP; standing inside his interaction
rectangle can therefore restart STOP every frame and starve the postbattle
escape notice. Native CD suppresses contact activation only. Cross action 2,
the solid physician, the existing update and every progression write remain.

This final adapter leaves the independently frozen V240 construction intact.
"""
from __future__ import annotations

import hashlib
import struct

from modules.soylent_system import base, build as campaign
from shared.tools.xgscript import AtelScript


SCENE = 550
DOCTOR = 16
INPUT_SCRIPT_IDENTITY = (5414, "83329cf20bf5bd16e217e7fb445d399ccb2301b612e54c4910a3f19ec91d9a85")
INIT_PC = 0x06B5
INIT_END_PC = 0x073F
INIT_SHA256 = "93693ff37b3585d4f389fe05e03e2f683d02350cfd6bf6a51f6dff88628f72ee"
UPDATE_PC = 0x07D6
ACTION_PC = 0x073F
CONTACT_PC = 0x068C
BATTLE_PC = 0x0912
BATTLE_BODY = bytes.fromhex("FE 84 0F 80 00 80 FF FF 00 80 FE 7F")
SUPPRESS_CONTACT = b"\xCD"
CONTACT_ONLY_FLAG = 0x00800000


def prepare_clinic_collision(prepared):
    identity = prepared.spec.identity if isinstance(prepared, base.PreparedField) else prepared.identity
    if identity.scene != SCENE:
        return prepared
    if (identity.bundle_id, identity.graphics_id) != (1706, 1707):
        raise campaign.SurfaceCampaignBuildError("Clinic physician canonical allocation changed")
    source = prepared.components[campaign.SCRIPT_INDEX]
    if (len(source), hashlib.sha256(source).hexdigest()) != INPUT_SCRIPT_IDENTITY:
        raise campaign.SurfaceCampaignBuildError("Clinic contact fix requires the exact V240 physician script")
    editor = AtelScript(source)
    expected = (INIT_PC, UPDATE_PC, ACTION_PC, CONTACT_PC)
    if tuple(editor.get_script_pointer(DOCTOR, slot) for slot in range(4)) != expected:
        raise campaign.SurfaceCampaignBuildError("Clinic physician entrypoints changed")
    init = editor.bytecode[INIT_PC:INIT_END_PC]
    if hashlib.sha256(init).hexdigest() != INIT_SHA256 or init[-1:] != b"\x00":
        raise campaign.SurfaceCampaignBuildError("Clinic physician initialization changed")
    if editor.bytecode[CONTACT_PC] != 0 or editor.bytecode[BATTLE_PC:BATTLE_PC + len(BATTLE_BODY)] != BATTLE_BODY:
        raise campaign.SurfaceCampaignBuildError("Clinic contact or native battle handoff changed")
    # OP0B creates the sprite without clearing m0 flags. The checked init's
    # OP20 mask clears 0x080000BC, which cannot clear CD's 0x00800000. FE7F's
    # native handler only polls completion/advances PC; it does not reset flags.
    # No extra postbattle command or progression/script pointer is necessary.
    editor.append_and_repoint(DOCTOR, 0, SUPPRESS_CONTACT + b"\x01" + struct.pack("<H", INIT_PC))
    rebuild = campaign._rebuild_field if isinstance(prepared, base.PreparedField) else campaign._rebuild_donor
    return rebuild(prepared, editor=editor,
                   role_suffix="physician contact-event suppression preserves automatic postbattle escape")


def collision_metadata():
    return {"field": SCENE, "entity": DOCTOR, "opcode": "CD",
            "actor_flag": "0x00800000", "contact_script": 3,
            "cross_action": 2, "persistent_state_changed": False,
            "reason": "Contact STOP priority4 must not starve physician update priority7"}
