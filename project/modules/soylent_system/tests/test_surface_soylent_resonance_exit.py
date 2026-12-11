"""Reach/preservation regressions from recorded native blocked approaches."""
from dataclasses import replace
import math
import struct
import unittest

from modules.soylent_system import base, build as campaign
from modules.soylent_system.tests.disc_fixtures import source_disc_path
from modules.soylent_system.tools import surface_soylent_resonance_exit as fix
from shared.tools.xgscript import AtelScript


class ResonanceExitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source, donor = source_disc_path("mass_driver_base"), source_disc_path("pw_disc1")
        if not source.is_file() or not donor.is_file():
            raise unittest.SkipTest("Configured chapter discs are unavailable")
        fields, donors, _ = campaign._prepare_v240_foundation(source, donor, include_title=False)
        cls.before = {item.identity.scene: item for item in donors if item.identity.scene in fix.SPECS}
        cls.after = {scene: fix.prepare_resonance_exit(item) for scene, item in cls.before.items()}
        cls.other = fields[0]

    def test_native_ordinary_approaches_and_seal_perimeters_are_inside_cross_reach(self):
        for scene, point in ((589, (353.63, 120.34)), (588, (-84.72, -240.70))):
            spec = fix.SPECS[scene]
            def reachable(point, half_bound):
                # Native16.16 positions use signed high words, floor for
                # negative coordinates; retain the captured exact stop.
                x, z = (math.floor(value) for value in point)
                reach = half_bound * 2 + 16
                return abs(x - spec.position[0]) <= reach and abs(z - spec.position[1]) <= reach
            with self.subTest(scene=scene):
                self.assertFalse(reachable(point, fix.OLD_HALF_BOUND))
                self.assertTrue(reachable(point, fix.NEW_HALF_BOUND))
                for dx, dz in ((-44, 0), (44, 0), (0, -44), (0, 44),
                               (-47, 0), (47, 0), (0, -47), (0, 47)):
                    self.assertTrue(reachable((spec.position[0] + dx, spec.position[1] + dz), fix.NEW_HALF_BOUND))

    def test_only_live_half_bounds_and_arrival_coordinates_change(self):
        for scene, before in self.before.items():
            after, spec = self.after[scene], fix.SPECS[scene]
            old, new = AtelScript(before.components[5]), AtelScript(after.components[5])
            with self.subTest(scene=scene):
                expected = bytearray(old.bytecode)
                expected[1:8] = struct.pack("<hhBBB", *spec.arrival)
                for pc in spec.bounds_operands: expected[pc] = 0x18
                self.assertEqual(new.bytecode, bytes(expected))
                self.assertEqual(len(before.components[5]), len(after.components[5]))
                for entity in range(old.entity_count):
                    for slot in range(32):
                        self.assertEqual(old.get_script_pointer(entity, slot), new.get_script_pointer(entity, slot))
                self.assertEqual(old.bytecode[1:8], struct.pack("<hhBBB", *spec.old_arrival))
                self.assertEqual(old.bytecode[5:8], new.bytecode[5:8])
                self.assertEqual(old.bytecode[spec.seal_init:spec.action], new.bytecode[spec.seal_init:spec.action])
                self.assertEqual(old.bytecode[spec.action:], new.bytecode[spec.action:])
                self.assertEqual(before.graphics, after.graphics)
                for part in range(9):
                    if part != 5: self.assertEqual(before.components[part], after.components[part])
        self.assertIs(fix.prepare_resonance_exit(self.other), self.other)

    def test_arrivals_have_continuous16_unit_clearance_and_no_held_cross_bounce(self):
        for scene, after in self.after.items():
            spec, point = fix.SPECS[scene], fix.SPECS[scene].arrival[:2]
            with self.subTest(scene=scene):
                self.assertTrue(all(abs(a - b) > 64 for a, b in zip(point, spec.position)))
                self.assertIn((0, spec.triangle), after.entry_triangles)
                # Check the complete continuous halo against every outer edge
                # of the connected flat native floor, not only its triangle.
                walkmesh = after.components[1]
                triangles = base._walkmesh_layer(walkmesh, 0)
                offset = struct.unpack_from("<I", walkmesh, 0x18)[0]
                rows = [struct.unpack_from("<7H", walkmesh, offset + 14 * i) for i in range(len(triangles))]
                connected, queue = {spec.triangle}, [spec.triangle]
                while queue:
                    i = queue.pop()
                    for j in rows[i][3:6]:
                        if j != 0xFFFF and j not in connected and rows[j][6] == 1 and all(v[1] == 0 for v in triangles[j]):
                            connected.add(j); queue.append(j)
                self.assertTrue(base._point_inside_triangle(point, triangles[spec.triangle]))
                distances = []
                for i in connected:
                    for edge, neighbor in enumerate(rows[i][3:6]):
                        if neighbor in connected: continue
                        a, b = triangles[i][edge], triangles[i][(edge + 1) % 3]
                        vx, vz = b[0] - a[0], b[2] - a[2]
                        dx, dz = point[0] - a[0], point[1] - a[2]
                        t = max(0, min(1, (dx * vx + dz * vz) / (vx * vx + vz * vz)))
                        distances.append(math.hypot(dx - t * vx, dz - t * vz))
                self.assertGreater(min(distances), 16)

    def test_changed_or_duplicate_baselines_are_rejected(self):
        for scene, before in self.before.items():
            parts = list(before.components)
            damaged = bytearray(parts[5]); damaged[-1] ^= 1; parts[5] = bytes(damaged)
            with self.subTest(scene=scene), self.assertRaises(campaign.SurfaceCampaignBuildError):
                fix.prepare_resonance_exit(replace(before, components=tuple(parts)))
            with self.subTest(duplicate=scene), self.assertRaises(campaign.SurfaceCampaignBuildError):
                fix.prepare_resonance_exit(self.after[scene])
