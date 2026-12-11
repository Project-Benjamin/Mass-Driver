"""Automated security in the service corridors; treatment rooms stay safe.

Both formations are unchanged native Solaris records. Their enemy definitions,
models, arena, AI, rewards and ordinary Escape handling stay together. The
existing shutdown flag stops patrol encounters on completed return visits.
"""
from __future__ import annotations

from dataclasses import replace
import hashlib

from modules.soylent_system import base
from modules.soylent_system.tools import surface_soylent_campaign_blueprint as blueprint
from shared.tools.atel_primitives import immediate
from shared.tools.xgdisc import Mode2Image, FIELD_DIRECTORY, FIRST_FIELD_LOCAL_FILE, directory_file_fat_index
from shared.tools.xgencounter import EncounterTable
from shared.tools.xgfield import build_field_preserving, parse_field
from shared.tools.xgscript import AtelScript


ROOMS = frozenset(room.field for room in blueprint.ROOMS)
COMBAT_ROOMS = frozenset((565,))
TIMER_CLEAR_ROOMS = frozenset((624,))
MOVEMENT_TICKS = 1200
SOURCE_FIELD = 551
SOURCE_FORMATION_SLOTS = (6, 0)
FORMATION_WEIGHTS = (3, 1)
FORMATIONS = (
    bytes.fromhex('21 40 3B 00 00 00 00 00 02 02 FF FF FF FF FF FF '
                  '00 00 FF FF FF FF FF FF 00 00 FF FF FF FF FF FF'),
    bytes.fromhex('21 40 3B 00 00 00 00 00 02 02 02 02 FF FF FF FF '
                  '00 00 00 00 FF FF FF FF 00 00 00 00 FF FF FF FF'),
)
_SURFACE_ENCOUNTERS = '54325752ea0b7e2c679501792acf113e86495454e3a238acdaf63eaa7db06e16'
_CLINICAL_ENCOUNTERS = '48018da2ff103e2890c170b83d4fbb677011e085587dfe1bc4fbcea3f246ce12'
_SOLARIS_ENCOUNTERS = 'a7dacd9fc86d36309e2d4d1a805321404457d5430cf4107bca2c62081b68a6f8'
INPUT_ENCOUNTER_HASHES = {
    **dict.fromkeys((549, 620, 621, 623, 624, 625, 626), _SURFACE_ENCOUNTERS),
    **dict.fromkeys((567, 591, 592, 593, 594), _CLINICAL_ENCOUNTERS),
    **dict.fromkeys((565, 589, 590), _SOLARIS_ENCOUNTERS),
    588: '616c9c6b55c6ccbbb0163a34345508c3142f44b60b3bfa926d720bf547d6fd7e',
    550: '3f27bb2a6ea88aa7ad90efc811e887ec69716121128f01acce2b8b178d907d49',
    622: '328d253e584ffcd3b038aef7c242e6458b2a7ef0783b0af3dd0d2c79689170f8',
}
# Both native update entries are an otherwise empty STOP. Keep their complete
# initializers, every old routine, and every other entrypoint untouched. A
# changed update body requires review instead of being silently replaced.
INITIALIZER_INPUTS = {
    565: (0x019B, 4931, "6856522f442c67b5d752ca9c099cc367d3501c7f40a3137a1efad721a5f11510"),
    624: (0x0019, 12818, "a64492212e145df9406d9aeef9156716efdbca2fd9ac692e4660c944a6ff24d0"),
}


def validate_sources(source_disc, donor_disc, *, resource_overrides=None):
    # Reuse the chapter's strict normalized enemy/model/arena contract.
    from modules.soylent_system import build as campaign
    campaign._validate_clinic_security_resources(source_disc, resource_overrides=resource_overrides)
    image = Mode2Image(donor_disc)
    first = image.read_directories()[FIELD_DIRECTORY].first_file
    index = directory_file_fat_index(first, FIRST_FIELD_LOCAL_FILE + 2 * SOURCE_FIELD)
    bundle = image.extract_entry(image.read_index()[index])
    table = EncounterTable(parse_field(bundle).parts[6].data)
    if tuple(table.formation(slot) for slot in SOURCE_FORMATION_SLOTS) != FORMATIONS:
        raise base.SurfaceSoylentBuildError('Native Solaris security formations changed')


def curate_table(data: bytes, scene: int) -> bytes:
    if scene not in ROOMS:
        raise base.SurfaceSoylentBuildError(f'Unknown Soylent encounter field: {scene}')
    if hashlib.sha256(data).hexdigest() != INPUT_ENCOUNTER_HASHES[scene]:
        raise base.SurfaceSoylentBuildError(f'Field {scene} encounter foundation changed')
    table = EncounterTable(data)
    result = bytearray(data)
    if scene in COMBAT_ROOMS:
        for slot, formation in enumerate(FORMATIONS):
            result[slot * 32:(slot + 1) * 32] = formation
    for slot in range(16):
        result[512 + slot] = FORMATION_WEIGHTS[slot] if scene in COMBAT_ROOMS and slot < 2 else 0
    checked = EncounterTable(result)
    # The two fixed fights must never become random encounters or be altered.
    fixed = {550: 15, 622: 9}.get(scene)
    if fixed is not None and (checked.formation(fixed) != table.formation(fixed)
                              or checked.get_weight(fixed)):
        raise base.SurfaceSoylentBuildError('Fixed Soylent battle changed')
    return checked.to_bytes()


def initializer(pc: int) -> bytes:
    """One-shot update after the native initializer and its disable operations."""
    from modules.mass_driver.build import _RoutineBuilder
    routine = _RoutineBuilder(pc)
    routine.jump_if_bit_clear(blueprint.STATE_OPERAND, 0x8000, 'active')
    # OP14 affects the field input gate; it does not clear a carried timer.
    # F7 with zero entries explicitly clears both timer/count through the
    # native setInitialEncounterData path on a completed return.
    routine.emit(b'\xF7' + immediate(MOVEMENT_TICKS) + immediate(0) + b'\x5B')
    routine.label('active')
    routine.emit(b'\xF7' + immediate(MOVEMENT_TICKS) + immediate(1) + b'\x5B')
    return routine.finish()


def quiet_initializer() -> bytes:
    """Clear an inherited native timer once, then park this update script."""
    return b'\xF7' + immediate(MOVEMENT_TICKS) + immediate(0) + b'\x5B'


def prepare_encounters(prepared):
    scene = prepared.spec.identity.scene if isinstance(prepared, base.PreparedField) else prepared.identity.scene
    components = list(prepared.components)
    components[6] = curate_table(components[6], scene)
    changed = [6]
    if scene in COMBAT_ROOMS | TIMER_CLEAR_ROOMS:
        editor = AtelScript(components[5])
        old = editor.get_script_pointer(0, 1)
        expected_pc, expected_size, expected_sha = INITIALIZER_INPUTS[scene]
        if (old != expected_pc or editor.bytecode[old] != 0
                or (len(components[5]), hashlib.sha256(components[5]).hexdigest())
                != (expected_size, expected_sha)):
            raise base.SurfaceSoylentBuildError(f'Field {scene} security update foundation changed')
        routine = initializer(editor.bytecode_size) if scene in COMBAT_ROOMS else quiet_initializer()
        editor.append_and_repoint(0, 1, routine)
        components[5] = editor.to_bytes()
        changed.append(5)
    if tuple(components) == prepared.components:
        return prepared
    bundle = build_field_preserving(prepared.bundle, components, changed, compact_changed=True)
    parsed = parse_field(bundle)
    if tuple(part.data for part in parsed.parts) != tuple(components):
        raise base.SurfaceSoylentBuildError('Security encounter field failed round trip')
    updates = {'components': tuple(components), 'header': parsed.header, 'bundle': bundle}
    if isinstance(prepared, base.PreparedField):
        updates['spec'] = replace(prepared.spec,
            patched_script_size=len(components[5]), patched_script_sha256=hashlib.sha256(components[5]).hexdigest(),
            patched_bundle_size=len(bundle), patched_bundle_sha256=hashlib.sha256(bundle).hexdigest(),
            role=prepared.spec.role + '; reviewed automated security encounter policy')
    else:
        updates['role'] = prepared.role + '; reviewed automated security encounter policy'
    return replace(prepared, **updates)


def policy():
    return {
        'combat_fields': sorted(COMBAT_ROOMS), 'safe_fields': sorted(ROOMS - COMBAT_ROOMS),
        'enemy': 'Security Cube', 'enemy_resource_set': 0x21, 'native_source_field': SOURCE_FIELD,
        'native_source_formations': list(SOURCE_FORMATION_SLOTS), 'weights': list(FORMATION_WEIGHTS),
        'formations': [item.hex(' ').upper() for item in FORMATIONS],
        'movement_tick_window': MOVEMENT_TICKS, 'ordinary_escape': True,
        'completed_revisits': 'The existing secured flag disables patrol encounters.',
        'timer_clear_fields': sorted(TIMER_CLEAR_ROOMS),
        'separate_scene_timer_owners': [625, 626],
        'fixed_battles': {'clinic': {'field': 550, 'slot': 15}, 'sufal': {'field': 622, 'slot': 9}},
        'enemy_stats_ai_models_rewards': 'Unchanged normalized chapter resources',
    }
