"""Restore the native standalone title and own both native save return entries.

The V240 donor and campaign transforms remain frozen.  This final adapter
replaces their two-destination selector with the retail New Game/Continue/Sound
menu, while retaining the authored Soylent New Game reset and party.  Continue
never executes that reset.  Save-field initializers explicitly own variable
0x0054, the field-entry parameter copied by the native memory-card loader.
"""

from __future__ import annotations

from dataclasses import replace
import hashlib
from pathlib import Path
import struct
from typing import Sequence

from modules.soylent_system import base
from modules.soylent_system.tools import surface_soylent_campaign_title as campaign_title
from shared.tools.xgdisc import Mode2Image
from shared.tools.xgfield import build_field_preserving, parse_field
from shared.tools.xgscript import AtelScript


TITLE_NEW_GAME_PC = 0x00B8
LEGACY_NEW_GAME_DISPATCH = bytes.fromhex("02 02 04 00 00 40 76 01")
NATIVE_NEW_GAME_DISPATCH = b"\x01" + struct.pack("<H", base.SURFACE_STATE_RESET_PC) + b"\x5B" * 5
RETAIL_TITLE_IDENTITIES = {
    1587: (base.mass_driver.TITLE_MENU_GRAPHICS_SOURCE_SIZE,
           base.mass_driver.TITLE_MENU_GRAPHICS_RETAIL_SHA256),
    # USA retail is smaller than the Perfect Works shop-catalog donor used
    # by Mass Driver.  Keep its original native menu/font/image archive whole.
    2593: (65408, "4aec6a89bcf155d19a11b76df7d4f73139b840bf1e04482a4328ae80b3428c2b"),
    2599: (base.mass_driver.TITLE_MENU_OVERLAY_SIZE,
           base.mass_driver.TITLE_MENU_OVERLAY_SOURCE_SHA256),
}
STANDALONE_INITIAL_GAMESTATE_SHA256 = "df2a8044cc17be44c9d510a7617e0fcb2d4d1d00fa255019680b7f5f1cb7a9b3"
ELLY_RECORD_OFFSET = 0x0310
CHARACTER_RECORD_SIZE = 0xA4
ELLY_TEST_RECORD_SHA256 = "34e15bbefe542d5b29f860b1687abce0fa1d3effb692010c27e6754d74cddbba"
# The complete captured Elly record used by the current Mass Driver release:
# level52,335HP,66EP, original stats/experience/equipment, Vierge2.
ELLY_CAPTURED_RECORD_SHA256 = "9e5a1b9dde2480d2e0c84c28ae5a14923724dfac1962fe33066e20da184bdba6"
ELLY_CAPTURED_RESTORATIONS = {0x0372: (70, 52), 0x0373: (70, 52), 0x03B0: (10, 2)}
NATIVE_TITLE_IDENTITIES = {
    1586: (4472, "5e797ab7ae22325a51aa1d6a20fad754a5793c787bdbdabc37ece4aa41710b0d"),
    1587: RETAIL_TITLE_IDENTITIES[1587],
    2593: RETAIL_TITLE_IDENTITIES[2593],
    2595: (campaign_title.CAMPAIGN_INITIAL_GAMESTATE_SIZE,
           STANDALONE_INITIAL_GAMESTATE_SHA256),
    2599: (base.mass_driver.TITLE_MENU_OVERLAY_SIZE,
           base.mass_driver.NATIVE_TITLE_MENU_OVERLAY_SHA256),
}
NATIVE_TITLE_SCRIPT_IDENTITY = (739, "da90e220bd15237990b932bd991fe1c8288080b293559e572dc85623228cb142")

SAVE_RETURN_OPERAND = 0x0054
# Use existing audited, playable arrivals, not the old narrated field-622
# parameter 2.  Their direction/camera bytes reconstruct normal field control.
SAVE_RETURNS = {
    590: (1786, 0, struct.pack("<hhBBB", 140, 300, 0, 1, 1), 88),
    # The central emergency arrival is crowded by the original survivors.
    # Resume on the ordinary entrance deck beside the reachable controls.
    622: (1850, 0, struct.pack("<hhBBB", -700, -136, 0, 2, 2), 15),
}


class NativeTitleError(base.SurfaceSoylentBuildError):
    """The checked title or a safe native save arrival changed."""


def _identity(data: bytes) -> tuple[int, str]:
    return len(data), hashlib.sha256(data).hexdigest()


def transform_standalone_initial_state(source: bytes) -> bytes:
    """Remove three inherited test overrides only for a standalone New Game.

    The frozen campaign grant remains the input, including every learned
    on-foot deathblow. Level70 and Gear10 were test edits in that old donor;
    HP/stats/experience still belong to the captured level52/Vierge record.
    Continue loads actual saved data and never applies this transformation.
    """
    if _identity(source) != (campaign_title.CAMPAIGN_INITIAL_GAMESTATE_SIZE,
                             campaign_title.CAMPAIGN_INITIAL_GAMESTATE_SHA256):
        raise NativeTitleError("Standalone party repair requires the exact campaign initial GameState")
    start, end = ELLY_RECORD_OFFSET, ELLY_RECORD_OFFSET + CHARACTER_RECORD_SIZE
    if hashlib.sha256(source[start:end]).hexdigest() != ELLY_TEST_RECORD_SHA256:
        raise NativeTitleError("Standalone Elly inherited test record changed")
    result = bytearray(source)
    for offset, (old, captured) in ELLY_CAPTURED_RESTORATIONS.items():
        if source[offset] != old:
            raise NativeTitleError(f"Standalone Elly test override changed at{offset:04X}")
        result[offset] = captured
    restored = bytes(result)
    if hashlib.sha256(restored[start:end]).hexdigest() != ELLY_CAPTURED_RECORD_SHA256:
        raise NativeTitleError("Standalone Elly record no longer matches her captured state")
    if _identity(restored) != NATIVE_TITLE_IDENTITIES[2595]:
        raise NativeTitleError("Standalone initial GameState final identity changed")
    return restored


def transform_title_bundle(source: bytes) -> bytes:
    """Redirect only the New Game return to the complete Soylent bootstrap."""
    if _identity(source) != (campaign_title.CAMPAIGN_TITLE_BUNDLE_SIZE,
                            campaign_title.CAMPAIGN_TITLE_BUNDLE_SHA256):
        raise NativeTitleError("Native Soylent title requires the checked V240 title field")
    parsed = parse_field(source)
    components = [part.data for part in parsed.parts]
    editor = AtelScript(components[base.SCRIPT_INDEX])
    if editor.bytecode[TITLE_NEW_GAME_PC:TITLE_NEW_GAME_PC + 8] != LEGACY_NEW_GAME_DISPATCH:
        raise NativeTitleError("Soylent New Game dispatch changed")
    script = bytearray(editor.to_bytes())
    start = editor.bytecode_offset + TITLE_NEW_GAME_PC
    script[start:start + 8] = NATIVE_NEW_GAME_DISPATCH
    components[base.SCRIPT_INDEX] = bytes(script)
    bundle = build_field_preserving(source, components, (base.SCRIPT_INDEX,), compact_changed=True)
    if tuple(part.data for part in parse_field(bundle).parts) != tuple(components):
        raise NativeTitleError("Native Soylent title failed decoded-stream round trip")
    if (_identity(components[base.SCRIPT_INDEX]) != NATIVE_TITLE_SCRIPT_IDENTITY
            or _identity(bundle) != NATIVE_TITLE_IDENTITIES[1586]):
        raise NativeTitleError("Native Soylent title final identity changed")
    return bundle


def prepare_native_title_resources(
    resources: Sequence[base.PreparedTitleResource],
    *,
    retail_disc2: Path | str,
) -> tuple[base.PreparedTitleResource, ...]:
    """Use checked retail menu assets without changing the pinned V166 donor."""
    by_id = {item.canonical_id: item for item in resources}
    if len(by_id) != len(resources) or set(by_id) != {1586, 1587, 2593, 2595, 2599}:
        raise NativeTitleError("Native Soylent title requires all five campaign title resources")
    for canonical_id in (1587, 2593, 2599):
        if _identity(by_id[canonical_id].data) != base.TITLE_FINAL_IDENTITIES[canonical_id]:
            raise NativeTitleError(f"Campaign title resource {canonical_id} changed")
    # Keep the frozen all-deathblow input guard. Restore only Elly's inherited
    # test level/Gear assignment; Continue still reloads the actual card.
    if _identity(by_id[2595].data) != (campaign_title.CAMPAIGN_INITIAL_GAMESTATE_SIZE,
                                    campaign_title.CAMPAIGN_INITIAL_GAMESTATE_SHA256):
        raise NativeTitleError("Soylent initial GameState changed")
    image = Mode2Image(retail_disc2)
    entries = image.read_index()
    retail = {}
    for canonical_id, expected in RETAIL_TITLE_IDENTITIES.items():
        data = image.extract_entry(entries[canonical_id - 5])
        if _identity(data) != expected:
            raise NativeTitleError(f"Retail title resource {canonical_id} changed")
        retail[canonical_id] = data
    output = {
        1586: transform_title_bundle(by_id[1586].data),
        # Preserve the native font/image pair together, including Sound.
        1587: retail[1587],
        2593: retail[2593],
        2599: base.mass_driver._patch_title_menu_overlay(retail[2599], native_title=True),
        2595: transform_standalone_initial_state(by_id[2595].data),
    }
    prepared = tuple(
        replace(item, name=("Soylent standalone: captured Elly52 and Vierge; all on-foot deathblows"
                            if item.canonical_id == 2595 else "Soylent standalone: native New Game, Continue and Sound"),
                filename=f"{item.canonical_id}_soylent_native_title.bin",
                source_sha256=(RETAIL_TITLE_IDENTITIES[item.canonical_id][1]
                               if item.canonical_id in RETAIL_TITLE_IDENTITIES
                               else item.source_sha256),
                data=output[item.canonical_id])
        if item.canonical_id in output else item
        for item in resources
    )
    for item in prepared:
        if _identity(item.data) != NATIVE_TITLE_IDENTITIES[item.canonical_id]:
            raise NativeTitleError(f"Native title final resource {item.canonical_id} changed")
    return prepared


def prepare_native_save_field(
    prepared: base.PreparedField | base.PreparedDonorField,
) -> base.PreparedField | base.PreparedDonorField:
    """Initialize native save return parameter without replaying story scripts.

    The original field-622 director used to assign 54=2; the playable version
    deliberately stops that director.  The recovered field-590 donor never
    assigned it.  Retaining an incoming room's value therefore saves an unsafe
    entry.  An init wrapper now sets a valid arrival and resumes every original
    initialization instruction, including later cinematic/shutdown adapters.
    """
    identity = prepared.spec.identity if isinstance(prepared, base.PreparedField) else prepared.identity
    if identity.scene not in SAVE_RETURNS:
        return prepared
    bundle_id, parameter, entry, triangle = SAVE_RETURNS[identity.scene]
    if identity.bundle_id != bundle_id:
        raise NativeTitleError("Native save field canonical identity changed")
    components = list(prepared.components)
    editor = AtelScript(components[base.SCRIPT_INDEX])
    entry_offset = 1 + parameter * 7
    if editor.bytecode[entry_offset:entry_offset + 7] != entry:
        raise NativeTitleError(f"Field {identity.scene} safe save arrival changed")
    x, z, layer, _direction, _camera = struct.unpack("<hhBBB", entry)
    triangles = base._walkmesh_layer(components[1], layer)
    if triangle >= len(triangles) or not base._point_inside_triangle((x, z), triangles[triangle]):
        raise NativeTitleError(f"Field {identity.scene} save arrival left its audited walkmesh")
    old_init = editor.get_script_pointer(0, 0)
    assignment = b"\x35" + struct.pack("<HHB", SAVE_RETURN_OPERAND, parameter, 0x40)
    prefix = b"\xBC" + assignment + b"\x01"
    if editor.bytecode[old_init:old_init + len(prefix)] == prefix:
        return prepared
    if editor.bytecode[old_init:old_init + 1] != b"\xBC":
        raise NativeTitleError(f"Field {identity.scene} initialization no longer begins with INIT_ENTITY_SCRIPT")
    wrapper = prefix + struct.pack("<H", old_init + 1)
    editor.append_and_repoint(0, 0, wrapper)
    components[base.SCRIPT_INDEX] = editor.to_bytes()
    bundle = build_field_preserving(prepared.bundle, components, (base.SCRIPT_INDEX,), compact_changed=True)
    reparsed = parse_field(bundle)
    if tuple(part.data for part in reparsed.parts) != tuple(components):
        raise NativeTitleError(f"Field {identity.scene} save fix failed decoded-stream round trip")
    changes = {"components": tuple(components), "header": reparsed.header, "bundle": bundle}
    if isinstance(prepared, base.PreparedField):
        changes["spec"] = replace(prepared.spec,
            patched_script_size=len(components[base.SCRIPT_INDEX]),
            patched_script_sha256=_identity(components[base.SCRIPT_INDEX])[1],
            patched_bundle_size=len(bundle), patched_bundle_sha256=_identity(bundle)[1],
            role=prepared.spec.role + "; deterministic native save return")
    else:
        changes["role"] = prepared.role + "; deterministic native save return"
    return replace(prepared, **changes)


def native_save_metadata() -> dict[str, object]:
    return {"operand": "0x0054", "owner": "native field/save return",
            "arrivals": {str(scene): {"parameter": value[1],
                                      "entry": list(struct.unpack("<hhBBB", value[2])),
                                      "triangle": value[3]}
                         for scene, value in SAVE_RETURNS.items()},
            "progression_reset": False,
            "old_cards": "Enter either save room and save again to capture its corrected return entry."}
