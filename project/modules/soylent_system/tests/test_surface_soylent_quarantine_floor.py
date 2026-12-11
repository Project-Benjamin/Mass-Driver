"""Floor relays must work through their original action owners and geometry."""
from dataclasses import replace
import hashlib
import struct
import unittest

from modules.soylent_system import base, build as campaign, encounters
from modules.soylent_system.tests.disc_fixtures import source_disc_path
from modules.soylent_system.tests.test_build_surface_soylent_campaign import _run_appointment_vm
from modules.soylent_system.tools import surface_soylent_canonical_dialogue as wording
from modules.soylent_system.tools import surface_soylent_quarantine_floor as floor
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


class QuarantineFloorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fields, _donors, _title = campaign._prepare_v240_foundation(
            source_disc_path("mass_driver_base"), source_disc_path("pw_disc1"), include_title=False)
        cls.before = encounters.prepare_encounters(wording.prepare_canonical_dialogue(
            next(item for item in fields if item.spec.identity.scene == 620)))
        cls.after = floor.prepare_quarantine_floor(cls.before)
        cls.old = AtelScript(cls.before.components[5])
        cls.new = AtelScript(cls.after.components[5])

    def test_four_operator_points_are_flat_material_zero_ordinary_floor(self):
        walkmesh = self.after.components[1]
        triangles = base._walkmesh_layer(walkmesh, 0)
        triangle_offset = struct.unpack_from("<I", walkmesh, 0x18)[0]
        material_offset = struct.unpack_from("<I", walkmesh, 0x14)[0]
        for relay in floor.RELAYS:
            with self.subTest(relay=relay.label):
                triangle = triangles[relay.triangle]
                self.assertTrue(base._point_inside_triangle((relay.x, relay.z), triangle))
                self.assertEqual({vertex[1] for vertex in triangle}, {-3})
                material = walkmesh[triangle_offset + 14 * relay.triangle + 12]
                self.assertEqual(struct.unpack_from("<I", walkmesh, material_offset + 4 * material)[0], 0)
                # Native vertical overlap uses feet-minus-height, not a box
                # centred on the scenic ring. Both new feet are on -3.
                self.assertLessEqual(-3 - 64, floor.FLOOR_Y)
                self.assertLessEqual(floor.FLOOR_Y - 200, -3)
        # The two known stationary patients must not occupy operator centres.
        for target, patient in ((floor.RELAYS[0], (229, 24)), (floor.RELAYS[1], (-109, -13))):
            self.assertTrue(abs(target.x - patient[0]) > 32 or abs(target.z - patient[1]) > 32)

    def test_floor_controllers_are_hidden_ghost_npcs_and_call_original_owner_once(self):
        for index, relay in enumerate(floor.RELAYS):
            entity = 29 + index
            start = self.new.get_script_pointer(entity, 0)
            action = self.new.get_script_pointer(entity, 2)
            body = self.new.bytecode[start:action]
            with self.subTest(entity=entity):
                self.assertTrue(body.startswith(b"\x0B\x00\x80\x19" + struct.pack("<hh", relay.x, relay.z) + b"\xC0\x1A\x00"))
                self.assertIn(bytes.fromhex("F8 00 00 20 F8 07 04 00"), body)
                self.assertTrue(body.endswith(bytes.fromhex("20 01 80 23 00")))
                result = _run_appointment_vm(self.new.bytecode, start_pc=action,
                    variables={0x03FA: 0xF0, 0x07D0: 0})
                self.assertEqual(result["blocking_calls"], ((relay.ring, 0xC2),))
                self.assertEqual(result["variables"], {0x03FA: 0xF0, 0x07D0: 0})
                self.assertEqual(result["bit_writes"], ())
                self.assertEqual(result["bit_clears"], ())
                self.assertEqual(result["dialogue_ids"], ())

    def test_original_first_use_receipt_and_local_toggles_are_preserved(self):
        for relay, bit in zip(floor.RELAYS, (0x10, 0x20, 0x40, 0x80), strict=True):
            pointer = self.new.get_script_pointer(relay.ring, 2)
            initial = {0x03FA: 0xF0, 0x03EE: 0x4005, 0x07D0: 0}
            first = _run_appointment_vm(self.new.bytecode, start_pc=pointer, variables=initial)
            with self.subTest(relay=relay.label):
                self.assertEqual(first["variables"][0x07D0], bit)
                # Original first-use instructions acknowledge existing bit9;
                # the proxy adds no state of its own or new clearance flag.
                self.assertEqual(first["variables"][0x03FA], 0x2F0)
                self.assertEqual(first["variables"][0x03EE], 0x4005)
                second = _run_appointment_vm(self.new.bytecode, start_pc=pointer, variables=first["variables"])
                self.assertEqual(second["variables"][0x07D0], 0)
                self.assertEqual(second["variables"][0x03FA], 0x2F0)

    def test_original_scripts_positions_animation_tint_and_actions_are_exact(self):
        self.assertEqual(self.new.entity_count, self.old.entity_count + 4)
        self.assertEqual(self.new.bytecode[:self.old.bytecode_size], self.old.bytecode)
        for entity in range(self.old.entity_count):
            for slot in range(32):
                self.assertEqual(self.new.get_script_pointer(entity, slot), self.old.get_script_pointer(entity, slot))
        self.assertEqual(self.after.components[5][:0x80], self.before.components[5][:0x80])

    def test_blank_header_insertion_retains_every_original_model_record(self):
        old, new = self.before.header, self.after.header
        self.assertEqual((len(old), len(new)), (928, 992))
        self.assertEqual(struct.unpack_from("<H", old, 0x18C)[0], 33)
        self.assertEqual(struct.unpack_from("<H", new, 0x18C)[0], 37)
        self.assertEqual(old[:0x10C], new[:0x10C])
        self.assertEqual(old[0x154:0x18C], new[0x154:0x18C])
        boundary = 0x190 + 29 * 16
        self.assertEqual(old[0x190:boundary], new[0x190:boundary])
        self.assertEqual(old[boundary:], new[boundary + 64:])
        for index, relay in enumerate(floor.RELAYS):
            self.assertEqual(new[boundary + index * 16:boundary + (index + 1) * 16],
                base.mass_driver._field_actor_record(0x01E0, relay.x, relay.z, 0))
        self.assertEqual(self.after.graphics, self.before.graphics)
        for index in range(9):
            if index != 5:
                self.assertEqual(self.after.components[index], self.before.components[index])
        self.assertEqual(tuple(part.data for part in parse_field(self.after.bundle).parts), self.after.components)

    def test_repeated_wrong_or_drifted_input_fails_closed(self):
        with self.assertRaisesRegex(campaign.SurfaceCampaignBuildError, "foundation changed"):
            floor.prepare_quarantine_floor(self.after)
        for index in (1, 5):
            components = list(self.before.components)
            components[index] += b"\x00"
            with self.subTest(index=index), self.assertRaises(campaign.SurfaceCampaignBuildError):
                floor.prepare_quarantine_floor(replace(self.before, components=tuple(components)))

    def test_metadata_identifies_native_action_owner_and_no_new_progression(self):
        metadata = floor.quarantine_floor_metadata(self.after)
        self.assertEqual([item["entity"] for item in metadata["controllers"]], [29, 30, 31, 32])
        self.assertEqual([item["ring_action_owner"] for item in metadata["controllers"]], [17, 18, 19, 20])
        self.assertFalse(metadata["new_persistent_state"])
        self.assertFalse(metadata["geometry_changed"])


if __name__ == "__main__":
    unittest.main()
