"""Establish the party's cover before the clinic sequence, only on New Game."""
from modules.soylent_system import base, build as campaign
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgscript import AtelScript

SCENE = 623
# Native Sony-BIOS startup observes live variable4=4 after title dispatch;
# this is runtime evidence, not a value asserted from resource2595.
# subsequent ordinary arrivals come from the two actual neighbouring fields.
INITIAL_PREVIOUS_FIELD = 4
SPEAKERS = (2, 3, 4, 2)  # Existing Fei, Elly, Citan, Fei actors in field623.
TEXTS = (
    '"Another Soylent System...\nWhy are people coming here?"<Close>',
    '"They think it will stop the\nchanges. We have to find out\nwhat is happening to them."<Close>',
    '"Then let us enter as\npatients. Use an assumed\nname, Fei. We should avoid\nattention for now."<Close>',
    '"All right. But after what we\nsaw in Solaris, I don\'t trust\nwhat they call treatment."<Close>',
)


def arrival_action(pc, dialogue_ids):
    dialogue_ids = tuple(dialogue_ids)
    if len(dialogue_ids) != len(SPEAKERS):
        raise campaign.SurfaceCampaignBuildError('Soylent arrival requires four speaker windows')
    r = base.mass_driver._RoutineBuilder(pc)
    # Native New Game observes the context above after title dispatch. Continue
    # loads either save room directly; ordinary arrivals come from621/622.
    # No new persistent bit is required and returning cannot replay the scene.
    r.jump_if_not_equal(0x0004, INITIAL_PREVIOUS_FIELD, 'finish')
    r.emit(b'\x33\xFE\x54')
    r.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, r.pc))
    r.emit(base.mass_driver._wait())
    for actor, dialogue_id in zip(SPEAKERS, dialogue_ids, strict=True):
        # The native actor-relative form supplies the speaker's portrait.
        # Flag01 holds the window even if the framing leaves an actor offscreen.
        r.emit(b'\xFC' + bytes((actor,)) + campaign._u16(dialogue_id) + b'\x01\x9C')
        r.emit(base.mass_driver._wait_for_pad_release(base.mass_driver.PAD_MASK_CROSS, r.pc))
        r.emit(base.mass_driver._wait())
    r.emit(b'\xFE\x0D\xFC\x80\xFE\x53')
    r.label('finish')
    r.emit(b'\x5B')
    return r.finish()


def prepare_arrival(prepared):
    if prepared.spec.identity.scene != SCENE:
        return prepared
    editor = AtelScript(prepared.components[5])
    pointer = editor.get_script_pointer(0, 1)
    if pointer != 0x19 or editor.bytecode[pointer] != 0:
        raise campaign.SurfaceCampaignBuildError('Soylent arrival update is already occupied')
    dialogue, intro_ids = campaign._append_dialogue(prepared.components[7], TEXTS, width=58, height=5)
    blocks = parse_dialogue(dialogue).blocks
    if any(campaign._campaign_dialogue_layout_issues(blocks[intro_id]) for intro_id in intro_ids):
        raise campaign.SurfaceCampaignBuildError('Soylent arrival dialogue exceeds its native grid')
    editor.append_and_repoint(0, 1, arrival_action(editor.bytecode_size, intro_ids))
    return campaign._rebuild_field(prepared, editor=editor, dialogue=dialogue,
        role_suffix='New Game arrival and cover-identity rationale')
