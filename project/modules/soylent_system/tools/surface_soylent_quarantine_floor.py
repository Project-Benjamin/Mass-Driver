"""Give the four animated quarantine rings ordinary floor-level X targets.

The native ring actors float above the player's head, so their scenic world
position is unsuitable as an interaction anchor.  Hidden floor controllers
call each original ring's script 2 synchronously.  Its native animation,
dialogue, tint, state checks and toggle still run on the original actor.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import struct

from modules.soylent_system import base, build as campaign
from shared.tools.xgscript import AtelScript


SCENE = 620
INPUT_SCRIPT = (6105, "b99b6f6849cff6cf14d81abb61ba944819712660aad07eab5f3ac4852f107f8b")
INPUT_HEADER = (928, "f433947fd1e6a3ef92202b397665bbed42c44abf6e082e6c952eddca8255f441")
INPUT_WALKMESH = (6296, "1dc59737b9b26e3d68736a638c6ef1e99ca0a32953fd371f41b5bef52666d6aa")
ORIGINAL_ENTITY_COUNT = 29
ORIGINAL_HEADER_RECORDS = 33
NATIVE_ACTION_SELECTOR = 0xC2  # priority 6, script 2; same native 09 call form as doors
FLOOR_Y = -3
HALF_WIDTH = 0x14
HALF_DEPTH = 0x10


@dataclass(frozen=True)
class FloorRelay:
    ring: int
    label: str
    x: int
    z: int
    triangle: int


# These points lie on the ordinary central aisle, not the raised ring bases'
# 0x400022 jump edges.  In particular, the Limiter target is on the west side
# of the native patient at (-109,-13); the Genome operator is south of the
# patient at (229,24), rather than inside either patient's collision volume.
RELAYS = (
    FloorRelay(17, "Genome", 210, -16, 32),
    FloorRelay(18, "Limiter", -140, 20, 35),
    FloorRelay(19, "Nanomachines", 88, 0, 21),
    FloorRelay(20, "Caste index", -220, 0, 37),
)


def _identity(data):
    return len(data), hashlib.sha256(data).hexdigest()


def floor_action(ring: int) -> bytes:
    """Keep FE08/current-actor tint operations on their native ring owner."""
    if ring not in {relay.ring for relay in RELAYS}:
        raise campaign.SurfaceCampaignBuildError("Unknown quarantine ring owner")
    return bytes((0x09, ring, NATIVE_ACTION_SELECTOR, 0x00))


def _validate_floor(walkmesh: bytes) -> None:
    triangles = base._walkmesh_layer(walkmesh, 0)
    triangle_offset = struct.unpack_from("<I", walkmesh, 0x18)[0]
    material_offset = struct.unpack_from("<I", walkmesh, 0x14)[0]
    for relay in RELAYS:
        triangle = triangles[relay.triangle]
        material = walkmesh[triangle_offset + relay.triangle * 14 + 12]
        flags = struct.unpack_from("<I", walkmesh, material_offset + material * 4)[0]
        if (not base._point_inside_triangle((relay.x, relay.z), triangle)
                or any(vertex[1] != FLOOR_Y for vertex in triangle) or flags != 0):
            raise campaign.SurfaceCampaignBuildError(f"Quarantine {relay.label} operator is not on ordinary material-zero floor")


def prepare_quarantine_floor(prepared: base.PreparedField) -> base.PreparedField:
    if prepared.spec.identity.scene != SCENE:
        return prepared
    for label, data, expected in (("script", prepared.components[5], INPUT_SCRIPT),
                                  ("header", prepared.header, INPUT_HEADER),
                                  ("walkmesh", prepared.components[1], INPUT_WALKMESH)):
        if _identity(data) != expected:
            raise campaign.SurfaceCampaignBuildError(f"Quarantine floor target {label} foundation changed")
    original = AtelScript(prepared.components[5])
    if original.entity_count != ORIGINAL_ENTITY_COUNT:
        raise campaign.SurfaceCampaignBuildError("Quarantine floor target actor boundary changed")
    _validate_floor(prepared.components[1])
    consoles = tuple(campaign.Console(relay.x, relay.z, relay.triangle, 0, "",
                                     HALF_WIDTH, HALF_DEPTH) for relay in RELAYS)
    # Insert blank records at the scripted/static boundary, retaining the four
    # actual static model records byte-for-byte after the new controllers.
    editor, header, entities, _stop = campaign._extend_for_consoles(prepared, consoles)
    for relay, console, entity in zip(RELAYS, consoles, entities, strict=True):
        editor.append_and_repoint(entity, 0, campaign._console_init(console))
        editor.append_and_repoint(entity, 2, floor_action(relay.ring))
    return campaign._rebuild_field(prepared, editor=editor, header=header,
        role_suffix="ordinary floor-level quarantine relay X controllers; original ring actions and visuals retained")


def quarantine_floor_metadata(prepared: base.PreparedField) -> dict[str, object]:
    if prepared.spec.identity.scene != SCENE:
        return {}
    editor = AtelScript(prepared.components[5])
    return {"field": SCENE, "ordinary_floor_y": FLOOR_Y,
            "new_persistent_state": False, "geometry_changed": False,
            "original_ring_position_update_tint_action": "Preserved byte-for-byte",
            "native_call": "09 target C2: synchronous priority-6 script-2 call on original ring",
            "header_records": {"original_count": ORIGINAL_HEADER_RECORDS,
                               "inserted_at": ORIGINAL_ENTITY_COUNT, "inserted_count": len(RELAYS),
                               "original_static_records_retained_at": [33, 34, 35, 36]},
            "controllers": [
                {"entity": ORIGINAL_ENTITY_COUNT + index, "ring_action_owner": relay.ring,
                 "relay": relay.label, "operator_xz": [relay.x, relay.z],
                 "walkmesh_triangle": relay.triangle, "walkmesh_material_flags": 0,
                 "half_extents": [HALF_WIDTH * 2, HALF_DEPTH * 2],
                 "init_pc": editor.get_script_pointer(ORIGINAL_ENTITY_COUNT + index, 0),
                 "action_pc": editor.get_script_pointer(ORIGINAL_ENTITY_COUNT + index, 2)}
                for index, relay in enumerate(RELAYS)]}
