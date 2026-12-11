"""Expose Sorting's native maintenance catwalk and reachable feed operators.

The retail field was a directed camera scene. Its roof-only static model12
occludes the new playable party, while the original A/C ghost targets were
on nonwalkable conveyor triangles. Hide that one static roof node using the
native render bit, and place those two existing targets on the authentic
maintenance floor. No floor, model data, production action or state changes.
"""
from __future__ import annotations

from dataclasses import replace
import hashlib
import struct

from modules.soylent_system import base, build as campaign
from shared.tools.xgscript import AtelScript


SCENE = 624
# Reviewed after the patrol policy makes this camera-derived machinery room
# quiet. Only its appended encounter initializer changes from the R4 source.
INPUT_SCRIPT = (12824, "e40cbd47870ea4814d103acd2598df691b492d19b8cb94c32a10166bf47b9b21")
INPUT_HEADER = (2464, "a2d05e00aa1839636162e85be8b860281564c80c3afa4dcca72d44d2f317a3d6")
INPUT_WALKMESH = (3316, "bad199f7c4b1d50c56eeca601e61bfad1fdea5154df08a88b872aa7d2d77b157")
INPUT_MODELS = (90568, "2851fe5ba5707c668e60e30f12616cc50f1d23a73e19a5fa04a619b497f9fed6")
ROOF_NODE = 125
ROOF_RECORD_OFFSET = 0x190 + ROOF_NODE * 16
ROOF_RECORD = bytes.fromhex("00 00 00 00 F9 0F 00 00 00 00 9C FF FA FF 0C 00")
NATIVE_HIDE_FLAG = 0x20
ENTITIES = (77, 78, 79)
INIT_PCS = (0x136A, 0x13A6, 0x13E2)
ACTION_PCS = (0x14F2, 0x1659, 0x17C0)
FLOOR_Y = -207
FLOOR_CONSOLES = tuple(replace(console, x=x, z=z, triangle=triangle)
    for console, (x, z, triangle) in zip(campaign.SORTER_CONSOLES,
        ((265, -528, 34), (-492, -131, 73), (-1103, 0, 13)), strict=True))
# B keeps its native equipment anchor. Its original action is reachable from
# the ordinary aisle; A/C require new floor anchors to avoid blocked belts.
NATIVE_APPROACHES = ((265, -531), (-480, -76), (-1100, -1))
APPROACH_TRIANGLES = (34, 6, 13)


def _identity(data):
    return len(data), hashlib.sha256(data).hexdigest()


def floor_console_entities(editor: AtelScript) -> tuple[int, ...]:
    """Resolve only checked old/new initializers, for final puzzle metadata."""
    if editor.entity_count != 82:
        raise campaign.SurfaceCampaignBuildError("Sorting script actor boundary changed")
    for entity, pc, action, old, new in zip(ENTITIES, INIT_PCS, ACTION_PCS,
                                           campaign.SORTER_CONSOLES, FLOOR_CONSOLES, strict=True):
        if (editor.get_script_pointer(entity, 0) != pc
                or editor.get_script_pointer(entity, 2) != action):
            raise campaign.SurfaceCampaignBuildError("Sorting feed entry points changed")
        size = len(campaign._console_init(old))
        if editor.bytecode[pc:pc + size] not in (campaign._console_init(old), campaign._console_init(new)):
            raise campaign.SurfaceCampaignBuildError("Sorting feed initialization changed")
    return ENTITIES


def _validate_floor(walkmesh):
    triangles = base._walkmesh_layer(walkmesh, 0)
    triangle_offset = struct.unpack_from("<I", walkmesh, 0x18)[0]
    material_offset = struct.unpack_from("<I", walkmesh, 0x14)[0]
    for point, triangle_id, console in zip(NATIVE_APPROACHES, APPROACH_TRIANGLES, FLOOR_CONSOLES, strict=True):
        triangle = triangles[triangle_id]
        material = struct.unpack_from("<H", walkmesh, triangle_offset + triangle_id * 14 + 12)[0]
        flags = struct.unpack_from("<I", walkmesh, material_offset + material * 4)[0]
        if (not base._point_inside_triangle(point, triangle)
                or any(vertex[1] != FLOOR_Y for vertex in triangle) or flags != 0
                or abs(point[0] - console.x) > 2 * console.interaction_half_width + 16
                or abs(point[1] - console.z) > 2 * console.interaction_half_depth + 16):
            raise campaign.SurfaceCampaignBuildError("Sorting feed has no reachable ordinary-floor operator")


def prepare_sorting_floor(prepared: base.PreparedField) -> base.PreparedField:
    if prepared.spec.identity.scene != SCENE:
        return prepared
    if (prepared.spec.identity.bundle_id, prepared.spec.identity.graphics_id) != (1854, 1855):
        raise campaign.SurfaceCampaignBuildError("Sorting canonical allocation changed")
    for label, data, expected in (("script", prepared.components[5], INPUT_SCRIPT),
                                  ("header", prepared.header, INPUT_HEADER),
                                  ("walkmesh", prepared.components[1], INPUT_WALKMESH),
                                  ("models", prepared.components[2], INPUT_MODELS)):
        if _identity(data) != expected:
            raise campaign.SurfaceCampaignBuildError(f"Sorting floor {label} foundation changed")
    editor = AtelScript(prepared.components[5])
    floor_console_entities(editor)
    _validate_floor(prepared.components[1])
    if (struct.unpack_from("<H", prepared.header, 0x18C)[0] != 129
            or prepared.header[ROOF_RECORD_OFFSET:ROOF_RECORD_OFFSET + 16] != ROOF_RECORD):
        raise campaign.SurfaceCampaignBuildError("Sorting roof/static-node mapping changed")
    header = bytearray(prepared.header)
    struct.pack_into("<H", header, ROOF_RECORD_OFFSET, NATIVE_HIDE_FLAG)
    script = bytearray(prepared.components[5])
    for pc, console in zip(INIT_PCS, FLOOR_CONSOLES, strict=True):
        struct.pack_into("<hh", script, editor.bytecode_offset + pc + 4, console.x, console.z)
    return campaign._rebuild_field(prepared, editor=AtelScript(script), header=bytes(header),
        role_suffix="native roof-node cutaway exposes original maintenance floor; feed A/C ghost operators reachable on the catwalk")


def sorting_floor_metadata(prepared: base.PreparedField) -> dict[str, object]:
    if prepared.spec.identity.scene != SCENE:
        raise campaign.SurfaceCampaignBuildError("Sorting floor metadata requires field624")
    editor = AtelScript(prepared.components[5])
    entities = floor_console_entities(editor)
    return {"field": SCENE, "roof_static_node": ROOF_NODE, "roof_model": 12,
            "header_visibility_flag": "0x0020", "actor_count": 129,
            "static_record_removed": False, "original_maintenance_floor_y": FLOOR_Y,
            "walkmesh_and_model_data_changed": False,
            "console_entities": list(entities),
            "controls": [{"entity": entity, "position": [console.x, console.z],
                          "reachable_approach": list(point), "approach_triangle": triangle,
                          "init_pc": editor.get_script_pointer(entity, 0),
                          "action_pc": editor.get_script_pointer(entity, 2)}
                for entity, console, point, triangle in zip(entities, FLOOR_CONSOLES,
                    NATIVE_APPROACHES, APPROACH_TRIANGLES, strict=True)],
            "production_actions_state_doors_camera_audio": "Unchanged",
            "native_evidence": "Sony BIOS cold-card entry; standing party visible, all3 feed actions, safe commit to626 and ordinary return to590"}
