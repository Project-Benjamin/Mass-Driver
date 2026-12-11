"""Native Sorting occlusion and unreachable-belt target regressions.

These are geometry/preservation checks. Actual Sony-core finite input runs
are recorded separately under work/.../native-extra/visibility-controls.
"""
from dataclasses import replace
import struct
import unittest

from modules.soylent_system import base, build as campaign, encounters
from modules.soylent_system.tests.disc_fixtures import source_disc_path
from modules.soylent_system.tools import surface_soylent_arrival as arrival
from modules.soylent_system.tools import surface_soylent_canonical_dialogue as wording
from modules.soylent_system.tools import surface_soylent_native_title as native
from modules.soylent_system.tools import surface_soylent_sorting_floor as fix
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


class SortingFloorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source, donor = source_disc_path("mass_driver_base"), source_disc_path("pw_disc1")
        if not source.is_file() or not donor.is_file():
            raise unittest.SkipTest("Configured chapter discs are unavailable")
        fields, _, _ = campaign._prepare_v240_foundation(source, donor, include_title=False)
        cls.other = next(item for item in fields if item.spec.identity.scene != 624)
        before = next(item for item in fields if item.spec.identity.scene == 624)
        # Reconstruct this adapter's exact final-layer input without invoking
        # the public wrapper, which applies the adapter during normal builds.
        before = wording.prepare_canonical_dialogue(before)
        before = arrival.prepare_arrival(before)
        before = native.prepare_native_save_field(before)
        cls.before = encounters.prepare_encounters(before)
        cls.after = fix.prepare_sorting_floor(cls.before)
        cls.old = AtelScript(cls.before.components[5])
        cls.new = AtelScript(cls.after.components[5])

    def test_only_roof_native_visibility_bit_changes_in_entire_header(self):
        expected = bytearray(self.before.header)
        struct.pack_into("<H", expected, fix.ROOF_RECORD_OFFSET, 0x20)
        # Recompression shifts the transport offsets of later streams. Only
        # that nine-u32 offset table and the reviewed render bit may change.
        self.assertEqual(self.after.header[:0x130], bytes(expected[:0x130]))
        self.assertEqual(self.after.header[0x154:], bytes(expected[0x154:]))
        parsed = parse_field(self.after.bundle)
        self.assertEqual(struct.unpack_from("<9I", self.after.header, 0x130),
                         tuple(part.offset for part in parsed.parts))
        self.assertEqual(self.before.header[fix.ROOF_RECORD_OFFSET:fix.ROOF_RECORD_OFFSET + 16], fix.ROOF_RECORD)
        self.assertEqual(struct.unpack_from("<H", self.after.header, 0x18C)[0], 129)
        self.assertEqual(self.after.header[fix.ROOF_RECORD_OFFSET + 14:fix.ROOF_RECORD_OFFSET + 16], b"\x0C\x00")
        self.assertEqual(len(self.before.header), len(self.after.header))
        # Hidden static roof has no actor/sprite or floor initialization edit.
        self.assertEqual(self.old.entity_count, self.new.entity_count)

    def test_only_two_ghost_init_coordinates_change_and_all_actions_survive(self):
        expected = bytearray(self.before.components[5])
        for pc, console in zip(fix.INIT_PCS, fix.FLOOR_CONSOLES, strict=True):
            struct.pack_into("<hh", expected, self.old.bytecode_offset + pc + 4, console.x, console.z)
        self.assertEqual(self.after.components[5], bytes(expected))
        differences = [i for i, (a, b) in enumerate(zip(self.old.bytecode, self.new.bytecode)) if a != b]
        self.assertEqual(differences, [0x136E, 0x136F, 0x13E8, 0x13E9])
        for entity in range(self.old.entity_count):
            for slot in range(32):
                self.assertEqual(self.old.get_script_pointer(entity, slot), self.new.get_script_pointer(entity, slot))
        for part in range(9):
            if part != 5:
                self.assertEqual(self.before.components[part], self.after.components[part])
        self.assertEqual(self.before.graphics, self.after.graphics)
        self.assertEqual([part.data for part in parse_field(self.after.bundle).parts], list(self.after.components))

    def test_native_approaches_are_on_connected_original_floor_with_reachable_targets(self):
        mesh = self.after.components[1]
        triangles = base._walkmesh_layer(mesh, 0)
        tri_offset, material_offset = struct.unpack_from("<I", mesh, 0x18)[0], struct.unpack_from("<I", mesh, 0x14)[0]
        rows = [struct.unpack_from("<7H", mesh, tri_offset + i * 14) for i in range(len(triangles))]
        ordinary = {i for i, row in enumerate(rows)
                    if struct.unpack_from("<I", mesh, material_offset + row[6] * 4)[0] == 0
                    and all(vertex[1] == -207 for vertex in triangles[i])}
        connected, queue = {34}, [34]
        while queue:
            current = queue.pop()
            for neighbor in rows[current][3:6]:
                if neighbor in ordinary and neighbor not in connected:
                    connected.add(neighbor); queue.append(neighbor)
        # Both existing doors, every approach, and new floor anchors share the
        # native maintenance T. No belt permission or height lift is needed.
        self.assertTrue({6, 13, 34, 35}.issubset(connected))
        for point, triangle, console in zip(fix.NATIVE_APPROACHES, fix.APPROACH_TRIANGLES, fix.FLOOR_CONSOLES, strict=True):
            self.assertTrue(base._point_inside_triangle(point, triangles[triangle]))
            self.assertIn(triangle, connected)
            self.assertLessEqual(abs(point[0] - console.x), 64)
            self.assertLessEqual(abs(point[1] - console.z), 64)
        self.assertTrue(base._point_inside_triangle((265, -528), triangles[34]))
        self.assertTrue(base._point_inside_triangle((-1103, 0), triangles[13]))
        # The old A/C equipment anchors are blocked F8 conveyor triangles,
        # separated from ordinary floor by more than the original64 reach.
        for console in (campaign.SORTER_CONSOLES[0], campaign.SORTER_CONSOLES[2]):
            self.assertEqual(struct.unpack_from("<I", mesh, material_offset + rows[console.triangle][6] * 4)[0], 0xF8)
            closest = min(max(max(min(v[0] for v in triangles[i]) - console.x, 0, console.x - max(v[0] for v in triangles[i])),
                              max(min(v[2] for v in triangles[i]) - console.z, 0, console.z - max(v[2] for v in triangles[i])))
                          for i in ordinary)
            self.assertGreater(closest, 64)

    def test_metadata_resolves_checked_old_and_new_carriers_without_state_or_door_changes(self):
        self.assertEqual(fix.floor_console_entities(self.old), (77, 78, 79))
        self.assertEqual(fix.floor_console_entities(self.new), (77, 78, 79))
        metadata = fix.sorting_floor_metadata(self.after)
        self.assertFalse(metadata["walkmesh_and_model_data_changed"])
        self.assertFalse(metadata["static_record_removed"])
        self.assertEqual([row["action_pc"] for row in metadata["controls"]], list(fix.ACTION_PCS))
        self.assertEqual(self.old.bytecode[:0x136A], self.new.bytecode[:0x136A])
        self.assertEqual(self.old.bytecode[0x13FE:], self.new.bytecode[0x13FE:])
        self.assertIs(fix.prepare_sorting_floor(self.other), self.other)

    def test_unreviewed_input_or_repeated_application_fails_closed(self):
        for part in (1, 2, 5):
            components = list(self.before.components)
            changed = bytearray(components[part]); changed[-1] ^= 1; components[part] = bytes(changed)
            with self.subTest(part=part), self.assertRaises(campaign.SurfaceCampaignBuildError):
                fix.prepare_sorting_floor(replace(self.before, components=tuple(components)))
        header = bytearray(self.before.header); header[0x190] ^= 1
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            fix.prepare_sorting_floor(replace(self.before, header=bytes(header)))
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            fix.prepare_sorting_floor(self.after)
        damaged = bytearray(self.after.components[5]); damaged[self.new.bytecode_offset + 0x136A + 5] ^= 1
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            fix.floor_console_entities(AtelScript(damaged))
