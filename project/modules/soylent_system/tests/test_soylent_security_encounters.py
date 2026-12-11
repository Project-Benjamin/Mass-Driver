"""Prove the shipped encounter selection cannot select patients or story bosses."""
import unittest
from dataclasses import replace
import hashlib

from modules.soylent_system import base, build as campaign, encounters
from modules.soylent_system.tests.disc_fixtures import source_disc_path
from modules.soylent_system.tests.test_build_surface_soylent_campaign import _run_appointment_vm
from shared.tools.xgencounter import EncounterTable
from shared.tools.xgscript import AtelScript


class SecurityEncounterTests(unittest.TestCase):
    def test_patrol_initializer_uses_shutdown_without_writing_story_state(self):
        pc = 0x400
        code = bytes(pc) + encounters.initializer(pc)
        for state in (0, 0x1000, 0x4000, 0x7FFF, 0x8000, 0xFFFF):
            with self.subTest(state=hex(state)):
                result = _run_appointment_vm(code, start_pc=pc,
                    variables={campaign.STATE_OPERAND: state}, stop_pcs=(pc + 8, pc + 14))
                self.assertEqual(result['pc'], pc + (8 if state & campaign.SECURED_BIT_MASK else 14))
                self.assertEqual(result['variables'][campaign.STATE_OPERAND], state)
                self.assertEqual(result['bit_writes'], ())
        self.assertEqual(code[pc + 8:pc + 14], b'\xF7\xB0\x84\x00\x80\x5B')
        self.assertEqual(code[pc + 14:pc + 20], b'\xF7\xB0\x84\x01\x80\x5B')

    def test_unreviewed_encounter_component_is_rejected(self):
        with self.assertRaisesRegex(base.SurfaceSoylentBuildError, 'foundation changed'):
            encounters.curate_table(bytes(528), 624)
        with self.assertRaisesRegex(base.SurfaceSoylentBuildError, 'Unknown'):
            encounters.curate_table(bytes(528), 0)

    def test_quiet_sorting_explicitly_clears_carried_native_timers(self):
        self.assertEqual(encounters.quiet_initializer(), b'\xF7\xB0\x84\x00\x80\x5B')
        self.assertEqual(encounters.COMBAT_ROOMS, {565})
        self.assertEqual(encounters.TIMER_CLEAR_ROOMS, {624})
        self.assertTrue({625, 626}.isdisjoint(encounters.INITIALIZER_INPUTS))


class CompiledSecurityEncounterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source, donor = source_disc_path('mass_driver_base'), source_disc_path('pw_disc1')
        if not source.is_file() or not donor.is_file():
            raise unittest.SkipTest('Configured chapter discs are unavailable')
        # The public API still requires the separately reviewed output contract.
        # Exercise these new bytes before the release owner records that review.
        fields, donors, _ = campaign._prepare_canonical_candidate(source, donor, include_title=False)
        cls.rooms = {item.spec.identity.scene: item for item in fields}
        cls.rooms.update({item.identity.scene: item for item in donors})
        # Timer preservation belongs to the encounter adapter's own boundary.
        # Later Sorting legitimately moves A/C operators in the final script.
        # The earlier final passes leave these two scripts/encounter streams
        # unchanged; prepare_encounters checks their complete input identities.
        fields, donors, _ = campaign._prepare_v240_foundation(source, donor, include_title=False)
        timer_rooms = {item.spec.identity.scene: item for item in fields}
        timer_rooms.update({item.identity.scene: item for item in donors})
        cls.timer_inputs = {scene: timer_rooms[scene] for scene in encounters.INITIALIZER_INPUTS}
        cls.timer_outputs = {scene: encounters.prepare_encounters(item)
                             for scene, item in cls.timer_inputs.items()}
        encounters.validate_sources(source, donor)

    def test_only_service_corridors_select_security_and_all_patrols_are_escapable(self):
        self.assertEqual(set(self.rooms), encounters.ROOMS)
        for scene, item in self.rooms.items():
            with self.subTest(scene=scene):
                table = EncounterTable(item.components[6])
                weighted = [slot for slot in range(16) if table.get_weight(slot)]
                self.assertEqual(weighted, [0, 1] if scene == 565 else [])
                for slot in weighted:
                    self.assertEqual(table.formation(slot), encounters.FORMATIONS[slot])
                    self.assertEqual(table.get_weight(slot), (3, 1)[slot])
                    self.assertFalse(table.formation(slot)[1] & 0x80)
                    enemies = [table.get_enemy(slot, index) for index in range(8)]
                    self.assertEqual(sum(enemy.enemy_id != 0x7F for enemy in enemies), (2, 4)[slot])
                    self.assertTrue(all(enemy.enemy_id == 0x7F or
                                        (enemy.enemy_id == 2 and not enemy.is_gear) for enemy in enemies))

    def test_timer_adapters_preserve_all_native_work_and_other_script_entries(self):
        for scene, (old_pc, size, digest) in encounters.INITIALIZER_INPUTS.items():
            with self.subTest(scene=scene):
                data = self.timer_outputs[scene].components[5]
                new = AtelScript(data)
                appended = new.get_script_pointer(0, 1)
                suffix = encounters.initializer(appended) if scene == 565 else encounters.quiet_initializer()
                self.assertEqual(new.bytecode[appended:], suffix)
                restored = AtelScript(data)
                restored.set_script_pointer(0, 1, old_pc)
                restored = AtelScript(restored.to_bytes()[:-len(suffix)])
                original = restored.to_bytes()
                self.assertEqual(len(original), size)
                self.assertEqual(hashlib.sha256(original).hexdigest(), digest)
                self.assertEqual(original, self.timer_inputs[scene].components[5])
                self.assertEqual(restored.bytecode[old_pc], 0)
                self.assertEqual(new.get_script_pointer(0, 0), restored.get_script_pointer(0, 0))
                self.assertEqual(new.bytecode[:appended], restored.bytecode)
                for entity in range(new.entity_count):
                    for slot in range(32):
                        if (entity, slot) != (0, 1):
                            self.assertEqual(new.get_script_pointer(entity, slot), restored.get_script_pointer(entity, slot))

    def test_changed_native_update_cannot_be_discarded(self):
        item = self.timer_inputs[565]
        editor = AtelScript(item.components[5])
        components = list(item.components)
        changed = bytearray(editor.to_bytes())
        changed[editor.bytecode_offset + encounters.INITIALIZER_INPUTS[565][0]] = 0x5B
        components[5] = bytes(changed)
        # Keep the original encounter stream so the update guard itself is
        # tested; a separate guard rejects a changed encounter table.
        with self.assertRaisesRegex(base.SurfaceSoylentBuildError, 'update foundation changed'):
            encounters.prepare_encounters(replace(item, components=tuple(components)))

    def test_native_fixed_fights_never_enter_random_selection(self):
        clinic = EncounterTable(self.rooms[550].components[6])
        boss = EncounterTable(self.rooms[622].components[6])
        self.assertEqual(clinic.formation(15), campaign.CLINIC_SECURITY_FORMATION)
        self.assertEqual(clinic.get_weight(15), 0)
        self.assertEqual(boss.formation(9), bytes.fromhex(
            '2C C0 34 00 00 00 00 00 84 03 03 03 03 FF FF FF '
            '00 00 00 00 00 FF FF FF 00 00 00 00 00 FF FF FF'))
        self.assertEqual(boss.get_weight(9), 0)


if __name__ == '__main__':
    unittest.main()
