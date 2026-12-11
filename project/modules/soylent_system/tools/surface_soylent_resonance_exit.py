"""Guarded return reach for the Resonance and Interface annexes.

Their original36-unit Cross reach was smaller than each44-unit physical seal.
Widen only the live hidden action carriers, and move arrivals farther along
their existing interior rays so held Cross cannot immediately return again.
No physical seal, facing policy, leaf animation or exit action is changed.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import struct

from modules.soylent_system import base, build as campaign
from shared.tools.xgscript import AtelScript


@dataclass(frozen=True)
class ReturnSpec:
    scene: int
    script_identity: tuple[int, str]
    walkmesh_identity: tuple[int, str]
    door: int
    init: int
    action: int
    seal: int
    position: tuple[int, int]
    old_arrival: tuple[int, int, int, int, int]
    arrival: tuple[int, int, int, int, int]
    old_triangle: int
    triangle: int

    @property
    def bounds_operands(self):
        return self.init + 16, self.init + 17

    @property
    def seal_init(self):
        return self.init + 24


SPECS = {
    589: ReturnSpec(589,
        (4230, "2fbca096ecea72b2d6da89b0fa2b51782af81f6f55d86eea8eddd74b8a7fdb49"),
        (3652, "7225aa79f5322bf48b733be007a8404fdec15126f5b594d0ff3bcc9df02b7024"),
        4, 0x0A30, 0x0A67, 21, (380, 160), (340, 120, 0, 5, 5), (300, 80, 0, 5, 5), 57, 53),
    588: ReturnSpec(588,
        (4841, "4e44b3b150b4d49eb4c05ad4474b86004a3c0e1506bd0b844069ed60c710123a"),
        (2864, "bd0bc67697da4c5fcaefb5a0477d7bc58d6a26cb22b34db959a3c5b6a03cccc8"),
        17, 0x0A93, 0x0ACA, 29, (-45, -266), (-85, -230, 0, 7, 7), (-125, -190, 0, 7, 7), 14, 14),
}
OLD_HALF_BOUND = 0x0A
NEW_HALF_BOUND = 0x18


def _init_body(spec):
    return (b"\xBC\x19" + struct.pack("<hh", *spec.position)
            + bytes.fromhex("C0 F8 00 00 20 F8 07 04 00 18 0A 0A 1E 00 20 01 80 00"))


def _seal_body(spec):
    return (bytes.fromhex("0B 00 80 19") + struct.pack("<hh", *spec.position)
            + bytes.fromhex("C0 1A 00 F8 04 00 20 F8 07 04 00 18 00 00 64 0E F8 00 10 00 2A 23 00"))


def prepare_resonance_exit(prepared):
    identity = prepared.spec.identity if isinstance(prepared, base.PreparedField) else prepared.identity
    if identity.scene not in SPECS:
        return prepared
    spec = SPECS[identity.scene]
    if not isinstance(prepared, base.PreparedDonorField):
        raise campaign.SurfaceCampaignBuildError("Annex return fix requires its canonical donor carrier")
    if (identity.bundle_id, identity.graphics_id) != (606 + 2 * spec.scene, 607 + 2 * spec.scene):
        raise campaign.SurfaceCampaignBuildError("Annex return canonical allocation changed")
    source = prepared.components[campaign.SCRIPT_INDEX]
    if (len(source), hashlib.sha256(source).hexdigest()) != spec.script_identity:
        raise campaign.SurfaceCampaignBuildError("Annex return requires the exact prior final script")
    walkmesh = prepared.components[1]
    if (len(walkmesh), hashlib.sha256(walkmesh).hexdigest()) != spec.walkmesh_identity:
        raise campaign.SurfaceCampaignBuildError("Annex return arrival walkmesh changed")
    editor = AtelScript(source)
    if (editor.get_script_pointer(spec.door, 0), editor.get_script_pointer(spec.door, 2),
        editor.get_script_pointer(spec.seal, 0)) != (spec.init, spec.action, spec.seal_init):
        raise campaign.SurfaceCampaignBuildError("Annex return or seal entrypoints changed")
    if (editor.bytecode[spec.init:spec.init + 24] != _init_body(spec)
            or editor.bytecode[spec.seal_init:spec.action] != _seal_body(spec)):
        raise campaign.SurfaceCampaignBuildError("Annex return action bounds or physical seal changed")
    if (editor.bytecode[1:8] != struct.pack("<hhBBB", *spec.old_arrival)
            or (0, spec.old_triangle) not in prepared.entry_triangles):
        raise campaign.SurfaceCampaignBuildError("Annex return original arrival changed")
    triangles = base._walkmesh_layer(walkmesh, 0)
    if not base._point_inside_triangle(spec.arrival[:2], triangles[spec.triangle]):
        raise campaign.SurfaceCampaignBuildError("Annex return safe arrival left its floor")
    if not all(abs(a - b) > NEW_HALF_BOUND * 2 + 16 for a, b in zip(spec.arrival[:2], spec.position)):
        raise campaign.SurfaceCampaignBuildError("Annex return arrival permits held-Cross bounce")
    # AtelScript exposes immutable bytecode. Patch only checked component
    # offsets, then reparse so the canonical editor validates every pointer.
    modified = bytearray(source)
    for pc in spec.bounds_operands:
        modified[editor.bytecode_offset + pc] = NEW_HALF_BOUND
    modified[editor.bytecode_offset + 1:editor.bytecode_offset + 8] = struct.pack("<hhBBB", *spec.arrival)
    editor = AtelScript(bytes(modified))
    return campaign._rebuild_donor(prepared, editor=editor,
        entry_triangles=tuple((entry, spec.triangle if entry == 0 else triangle)
                              for entry, triangle in prepared.entry_triangles),
        role_suffix="annex return Cross reach covers unchanged seal; safe held-Cross arrival")


def exit_metadata():
    return {str(scene): {"field": scene, "entity": spec.door, "init_pc": spec.init,
            "position": list(spec.position), "changed_bounds_operands": list(spec.bounds_operands),
            "old_half_bounds": [OLD_HALF_BOUND] * 2, "half_bounds": [NEW_HALF_BOUND] * 2,
            "effective_cross_reach": 64, "physical_seal_effective_radius": 44,
            "seal_action_animation_and_facing_changed": False,
            "old_arrival": list(spec.old_arrival), "arrival": list(spec.arrival),
            "arrival_triangle": spec.triangle, "player_halo": 16,
            "held_cross_arrival": "Both door deltas exceed64-unit Cross reach"}
            for scene, spec in SPECS.items()}
