"""Generation controls stay reachable without admitting the containment pool."""
from dataclasses import replace
import struct
import unittest

from modules.soylent_system import base, build as campaign, encounters
from modules.soylent_system.tests.disc_fixtures import source_disc_path
from modules.soylent_system.tools import surface_soylent_canonical_dialogue as wording
from modules.soylent_system.tools import surface_soylent_canonical_scene as scene
from modules.soylent_system.tools import surface_soylent_generation_floor as fix
from modules.soylent_system.tools import surface_soylent_native_title as native
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


class GenerationFloorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source, donor = source_disc_path("mass_driver_base"), source_disc_path("pw_disc1")
        if not source.is_file() or not donor.is_file():
            raise unittest.SkipTest("Configured chapter discs are unavailable")
        fields, _, _ = campaign._prepare_v240_foundation(source, donor, include_title=False)
        cls.other = next(item for item in fields if item.spec.identity.scene != 622)
        before = next(item for item in fields if item.spec.identity.scene == 622)
        before = scene.prepare_canonical_scene(wording.prepare_canonical_dialogue(before))
        cls.before = encounters.prepare_encounters(native.prepare_native_save_field(before))
        cls.after = fix.prepare_generation_floor(cls.before)
        cls.old, cls.new = AtelScript(cls.before.components[5]), AtelScript(cls.after.components[5])

    def test_only_four_coordinate_bytes_change_and_all_action_pointers_survive(self):
        expected = bytearray(self.before.components[5])
        for pc, console in zip(fix.INIT_PCS, fix.FLOOR_CONSOLES, strict=True):
            struct.pack_into("<hh", expected, self.old.bytecode_offset + pc + 4, console.x, console.z)
        self.assertEqual(self.after.components[5], bytes(expected))
        differences = [i for i, (old, new) in enumerate(zip(self.old.bytecode, self.new.bytecode)) if old != new]
        self.assertEqual(differences, [0x1034, 0x1035, 0x105A, 0x105B])
        for entity in range(self.old.entity_count):
            for slot in range(32):
                self.assertEqual(self.old.get_script_pointer(entity, slot), self.new.get_script_pointer(entity, slot))
        # Native save, deliberate confrontation, canonical blood-mercy scene,
        # original crowd actions and every progression write remain identical.
        self.assertEqual(self.old.bytecode[:0x1030], self.new.bytecode[:0x1030])
        self.assertEqual(self.old.bytecode[0x1073:], self.new.bytecode[0x1073:])
        self.assertEqual(self.new.bytecode[0x104D:0x1056], bytes.fromhex("33 FE 99 00 FE 55 FE 87 00"))

    def test_geometry_graphics_dialogue_and_nontransport_header_are_exact(self):
        for part in range(9):
            if part != 5:
                self.assertEqual(self.before.components[part], self.after.components[part])
        self.assertEqual(self.before.graphics, self.after.graphics)
        self.assertEqual(self.before.header[:0x130], self.after.header[:0x130])
        self.assertEqual(self.before.header[0x154:], self.after.header[0x154:])
        self.assertEqual([part.data for part in parse_field(self.after.bundle).parts], list(self.after.components))

    def test_operators_share_native_entry_deck_without_pool_permission_or_overlap(self):
        fix._validate_floor(self.after.components[1])
        mesh = self.after.components[1]
        triangles = base._walkmesh_layer(mesh, 0)
        offset, materials = struct.unpack_from("<I", mesh, 0x18)[0], struct.unpack_from("<I", mesh, 0x14)[0]
        for console in fix.FLOOR_CONSOLES:
            row = struct.unpack_from("<7H", mesh, offset + console.triangle * 14)
            self.assertTrue(base._point_inside_triangle((console.x, console.z), triangles[console.triangle]))
            self.assertTrue(all(vertex[1] == 0 for vertex in triangles[console.triangle]))
            self.assertEqual(struct.unpack_from("<I", mesh, materials + row[6] * 4)[0], 0)
        for console in fix.ORIGINAL_CONSOLES:
            row = struct.unpack_from("<7H", mesh, offset + console.triangle * 14)
            self.assertEqual(struct.unpack_from("<I", mesh, materials + row[6] * 4)[0], 0xF8)
        self.assertEqual([(item.x, item.z, item.triangle) for item in fix.FLOOR_CONSOLES],
                         [(-620, -132, 15), (-430, -132, 10)])
        self.assertGreater(abs(-620 - -430), 128)
        self.assertGreater(abs(-700 - -620), 64)

    def test_metadata_resolves_installed_positions_and_frozen_actions(self):
        self.assertEqual(fix.floor_console_entities(self.old), (28, 29))
        self.assertEqual(fix.floor_console_entities(self.new), (28, 29))
        metadata = fix.generation_floor_metadata(self.after)
        self.assertFalse(metadata["walkmesh_models_graphics_changed"])
        self.assertEqual([row["position"] for row in metadata["controls"]], [[-620, -132], [-430, -132]])
        self.assertEqual([row["action_pc"] for row in metadata["controls"]], [0x104D, 0x1A0F])
        self.assertIs(fix.prepare_generation_floor(self.other), self.other)

    def test_changed_input_and_repeat_application_fail_closed(self):
        for part in (1, 2, 5, 7):
            components = list(self.before.components)
            changed = bytearray(components[part]); changed[-1] ^= 1; components[part] = bytes(changed)
            with self.subTest(part=part), self.assertRaises(campaign.SurfaceCampaignBuildError):
                fix.prepare_generation_floor(replace(self.before, components=tuple(components)))
        header = bytearray(self.before.header); header[0x190] ^= 1
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            fix.prepare_generation_floor(replace(self.before, header=bytes(header)))
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            fix.prepare_generation_floor(self.after)
        damaged = bytearray(self.after.components[5]); damaged[self.new.bytecode_offset + 0x1034] ^= 1
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            fix.floor_console_entities(AtelScript(damaged))
