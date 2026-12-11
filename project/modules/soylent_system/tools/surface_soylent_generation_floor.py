"""Place Generation's existing controls on its ordinary entrance deck.

The original targets were inside the nonwalkable containment pool. Keep the
native floor, machinery, cameras, save handoff, boss confirmation and canonical
aftermath intact; only move the two invisible interaction carriers to the
illuminated entry landing and its near containment rim.
"""
from __future__ import annotations

from dataclasses import replace
import hashlib
import struct

from modules.soylent_system import base, build as campaign
from shared.tools.xgscript import AtelScript


SCENE = 622
INPUT_SCRIPT = (8954, "2c6fcd74d37d3f377d256b234c58cf57ceeb5932d1ece21e7de3943a7469b75a")
INPUT_HEADER = (1232, "b6e61b9ddff80999f639d714cbc1e0f267780b4db4144816810f75051f9603c6")
INPUT_WALKMESH = (6104, "638125ca7c8a6ff464583ac1264316a6fe7a03ec5180f17e246dd7e0507eba06")
INPUT_MODELS = (67220, "6e0df9476c6496168ef4f7cbeeaedfc29dd454b0127eadb8d1d5dfc43482f73a")
INPUT_DIALOGUE = (6737, "edd1e25c2786ecd89384cdcfc74ecce07026f393e8c1fe1f7eafa06356677927")
ENTITIES = (28, 29)
INIT_PCS = (0x1030, 0x1056)
ACTION_PCS = (0x104D, 0x1A0F)
ORIGINAL_CONSOLES = (campaign.GENERATION_SAVE_CONSOLE, campaign.GENERATION_BOSS_CONSOLE)
FLOOR_CONSOLES = (
    replace(campaign.GENERATION_SAVE_CONSOLE, x=-620, triangle=15),
    replace(campaign.GENERATION_BOSS_CONSOLE, x=-430, triangle=10),
)
APPROACHES = ((-620, -136), (-430, -136))
ENTRY_POINT = (-700, -136)
FLOOR_Y = 0


def _identity(data):
    return len(data), hashlib.sha256(data).hexdigest()


def floor_console_entities(editor: AtelScript) -> tuple[int, ...]:
    """Resolve only the reviewed old/new controls for installed metadata."""
    if editor.entity_count != 32:
        raise campaign.SurfaceCampaignBuildError("Generation actor boundary changed")
    for entity, pc, action, old, new in zip(ENTITIES, INIT_PCS, ACTION_PCS,
                                           ORIGINAL_CONSOLES, FLOOR_CONSOLES, strict=True):
        if (editor.get_script_pointer(entity, 0) != pc
                or editor.get_script_pointer(entity, 2) != action):
            raise campaign.SurfaceCampaignBuildError("Generation control entry points changed")
        size = len(campaign._console_init(old))
        if editor.bytecode[pc:pc + size] not in (
                campaign._console_init(old), campaign._console_init(new)):
            raise campaign.SurfaceCampaignBuildError("Generation control initialization changed")
    return ENTITIES


def _validate_floor(walkmesh):
    triangles = base._walkmesh_layer(walkmesh, 0)
    triangle_offset = struct.unpack_from("<I", walkmesh, 0x18)[0]
    material_offset = struct.unpack_from("<I", walkmesh, 0x14)[0]
    rows = [struct.unpack_from("<7H", walkmesh, triangle_offset + i * 14)
            for i in range(len(triangles))]
    ordinary = {i for i, row in enumerate(rows)
        if struct.unpack_from("<I", walkmesh, material_offset + row[6] * 4)[0] == 0
        and all(vertex[1] == FLOOR_Y for vertex in triangles[i])}
    connected, queue = {15}, [15]
    while queue:
        for neighbor in rows[queue.pop()][3:6]:
            if neighbor in ordinary and neighbor not in connected:
                connected.add(neighbor)
                queue.append(neighbor)
    if not base._point_inside_triangle(ENTRY_POINT, triangles[15]):
        raise campaign.SurfaceCampaignBuildError("Generation entrance left its native landing")
    for point, console in zip(APPROACHES, FLOOR_CONSOLES, strict=True):
        if (console.triangle not in connected
                or not base._point_inside_triangle(point, triangles[console.triangle])
                or not base._point_inside_triangle((console.x, console.z), triangles[console.triangle])
                or abs(point[0] - console.x) > 2 * console.interaction_half_width + 16
                or abs(point[1] - console.z) > 2 * console.interaction_half_depth + 16):
            raise campaign.SurfaceCampaignBuildError("Generation control has no ordinary-floor operator")
        # Arrival cannot activate either control before the player approaches.
        if (abs(ENTRY_POINT[0] - console.x) <= 2 * console.interaction_half_width + 16
                and abs(ENTRY_POINT[1] - console.z) <= 2 * console.interaction_half_depth + 16):
            raise campaign.SurfaceCampaignBuildError("Generation control overlaps its arrival")
    if abs(FLOOR_CONSOLES[0].x - FLOOR_CONSOLES[1].x) <= sum(
            2 * console.interaction_half_width + 16 for console in FLOOR_CONSOLES):
        raise campaign.SurfaceCampaignBuildError("Generation save and boss control volumes overlap")


def prepare_generation_floor(prepared: base.PreparedField) -> base.PreparedField:
    if prepared.spec.identity.scene != SCENE:
        return prepared
    if (prepared.spec.identity.bundle_id, prepared.spec.identity.graphics_id) != (1850, 1851):
        raise campaign.SurfaceCampaignBuildError("Generation canonical allocation changed")
    for label, data, expected in (("script", prepared.components[5], INPUT_SCRIPT),
                                  ("header", prepared.header, INPUT_HEADER),
                                  ("walkmesh", prepared.components[1], INPUT_WALKMESH),
                                  ("models", prepared.components[2], INPUT_MODELS),
                                  ("dialogue", prepared.components[7], INPUT_DIALOGUE)):
        if _identity(data) != expected:
            raise campaign.SurfaceCampaignBuildError(f"Generation floor {label} foundation changed")
    editor = AtelScript(prepared.components[5])
    floor_console_entities(editor)
    _validate_floor(prepared.components[1])
    script = bytearray(prepared.components[5])
    for pc, console in zip(INIT_PCS, FLOOR_CONSOLES, strict=True):
        struct.pack_into("<hh", script, editor.bytecode_offset + pc + 4, console.x, console.z)
    return campaign._rebuild_field(prepared, editor=AtelScript(script),
        role_suffix="Generation save and confrontation operators on the original entrance deck and containment rim")


def generation_floor_metadata(prepared: base.PreparedField) -> dict[str, object]:
    if prepared.spec.identity.scene != SCENE:
        raise campaign.SurfaceCampaignBuildError("Generation floor metadata requires field622")
    editor = AtelScript(prepared.components[5])
    entities = floor_console_entities(editor)
    return {"field": SCENE, "floor_y": FLOOR_Y,
            "walkmesh_models_graphics_changed": False,
            "controls": [{"purpose": purpose, "entity": entity,
                          "position": [console.x, console.z],
                          "approach": list(point), "triangle": console.triangle,
                          "init_pc": editor.get_script_pointer(entity, 0),
                          "action_pc": editor.get_script_pointer(entity, 2)}
                for purpose, entity, console, point in zip(("Save", "Confrontation"),
                    entities, FLOOR_CONSOLES, APPROACHES, strict=True)],
            "placement": ["Illuminated entrance landing", "Near containment-pool rim"],
            "actions_progression_canonical_scene_doors_camera_audio": "Unchanged",
            "arrival_and_other_control_outside_action_volume": True}
