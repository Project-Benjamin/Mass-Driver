"""Native title and saved-entry regressions against real prepared resources."""
from __future__ import annotations

from dataclasses import replace
import struct
import unittest
from unittest.mock import patch

from modules.soylent_system import base, build as campaign
from modules.soylent_system.tests.disc_fixtures import source_disc_path
from modules.soylent_system.tests.test_build_surface_soylent_campaign import _run_appointment_vm
from modules.soylent_system.tools import surface_soylent_campaign_title as old_title
from modules.soylent_system.tools import surface_soylent_native_title as native
from shared.tools.xgdisc import Mode2Image
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript


def _title_return(bytecode, result, saved_field, initial):
    """Execute only the native result branch and actual authored reset bytes."""
    values = dict(initial) | {0x46: result, 4: saved_field}
    party, visited, pc = [1, 6], [], 0xB0
    for _ in range(100):
        visited.append(pc)
        opcode = bytecode[pc]
        if opcode == 0x02:
            variable, value, flags, target = struct.unpack_from("<HHBH", bytecode, pc + 1)
            if flags == 0x40:
                passed = values.get(variable, 0) == value
            elif flags == 0x43:
                passed = values.get(variable, 0) < value
            else:
                raise AssertionError((pc, flags))
            pc = pc + 8 if passed else target
        elif opcode == 0x01:
            pc = struct.unpack_from("<H", bytecode, pc + 1)[0]
        elif opcode in (0x35, 0x3E, 0x3B):
            variable, raw, flags = struct.unpack_from("<HHB", bytecode, pc + 1)
            operand = values.get(raw, 0) if flags == 0 else raw
            if opcode == 0x35:
                values[variable] = operand
            elif opcode == 0x3E:
                values[variable] = values.get(variable, 0) & operand
            else:
                if flags != 0x40:
                    raise AssertionError((pc, flags))
                values[variable] = values.get(variable, 0) & ~(1 << raw)
            pc += 6
        elif bytecode[pc:pc + 2] in (b"\xFE\x18", b"\xFE\x19"):
            character = bytecode[pc + 2]
            if bytecode[pc + 1] == 0x19:
                party = [member for member in party if member != character]
            elif character not in party:
                party.append(character)
            pc += 3
        elif bytecode[pc:pc + 2] == b"\xFE\x1A":
            pc += 2
        elif bytecode[pc:pc + 2] == b"\xFE\x83":
            return "continue", struct.unpack_from("<H", bytecode, pc + 2)[0] & 0x7FFF, values, party, visited
        elif opcode == 0x98:
            field, parameter = struct.unpack_from("<HH", bytecode, pc + 1)
            return "new_game", (field & 0x7FFF, parameter & 0x7FFF), values, party, visited
        else:
            raise AssertionError(f"Unexpected title opcode {opcode:02X} at {pc:04X}")
    raise AssertionError("Native title did not return")


class NativeSoylentTitleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.legacy = old_title.transform_title_resources(base.prepare_title_integration(
            source_disc_path("mass_driver_base"), complete_dungeon=True, include_initial_gamestate=True))
        cls.prepared = native.prepare_native_title_resources(cls.legacy,
            retail_disc2=source_disc_path("retail_disc2"))
        cls.before = {item.canonical_id: item for item in cls.legacy}
        cls.after = {item.canonical_id: item for item in cls.prepared}
        image = Mode2Image(source_disc_path("retail_disc2"))
        entries = image.read_index()
        cls.retail = {canonical_id: image.extract_entry(entries[canonical_id - 5])
                      for canonical_id in native.RETAIL_TITLE_IDENTITIES}
        cls.old_script = AtelScript(parse_field(cls.before[1586].data).parts[5].data)
        cls.script = AtelScript(parse_field(cls.after[1586].data).parts[5].data)

    def test_original_cursor_continue_and_sound_overlay_change_only_disc_gate(self):
        expected = bytearray(self.retail[2599])
        expected[0x13B8:0x13BC] = bytes.fromhex("01 00 04 34")
        self.assertEqual(self.after[2599].data, bytes(expected))
        for canonical_id in (1587, 2593):
            self.assertEqual(self.after[canonical_id].data, self.retail[canonical_id])
        self.assertEqual(self.after[2595].data,
                         native.transform_standalone_initial_state(self.before[2595].data))

    def test_standalone_initial_state_restores_only_captured_elly_level_and_vierge(self):
        import hashlib
        before, after = self.before[2595].data, self.after[2595].data
        self.assertEqual(native._identity(before),
                         (old_title.CAMPAIGN_INITIAL_GAMESTATE_SIZE, old_title.CAMPAIGN_INITIAL_GAMESTATE_SHA256))
        differences = {index: (left, right) for index, (left, right) in enumerate(zip(before, after))
                       if left != right}
        self.assertEqual(differences, {0x372: (70, 52), 0x373: (70, 52), 0x3B0: (10, 2)})
        self.assertEqual(len(before), len(after))
        self.assertEqual(hashlib.sha256(after[0x310:0x3B4]).hexdigest(), native.ELLY_CAPTURED_RECORD_SHA256)
        # Both complete other party records, HP/EP/NEXT/stats/equipment, and
        # every on-foot/Gear ability mask remain exactly the frozen input.
        for character in (0, 2):
            start = 0x26C + character * 0xA4
            self.assertEqual(after[start:start + 0xA4], before[start:start + 0xA4])
        self.assertEqual(after[0x16C0:0x1820], before[0x16C0:0x1820])
        for offset in native.ELLY_CAPTURED_RESTORATIONS:
            damaged = bytearray(before); damaged[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(native.NativeTitleError):
                native.transform_standalone_initial_state(bytes(damaged))
        with self.assertRaises(native.NativeTitleError):
            native.transform_standalone_initial_state(after)

    def test_only_new_game_field_dispatch_changes(self):
        expected = bytearray(self.old_script.to_bytes())
        start = self.old_script.bytecode_offset + 0xB8
        expected[start:start + 8] = native.NATIVE_NEW_GAME_DISPATCH
        self.assertEqual(self.script.to_bytes(), bytes(expected))
        before, after = parse_field(self.before[1586].data), parse_field(self.after[1586].data)
        # Recompression changes packed stream sizes/offsets, not field data.
        self.assertEqual(before.header[:0x10C], after.header[:0x10C])
        self.assertEqual(before.header[0x154:], after.header[0x154:])
        for index in range(9):
            if index != 5:
                self.assertEqual(before.parts[index].data, after.parts[index].data)

    def test_new_game_clears_campaign_and_appointment_then_installs_exact_party(self):
        initial = {0x03FA: 0xFFFF, 0x03EE: 0xFFFF, 0x021A: 0xFFFF,
                   0x021C: 0xFFFF, 0x021E: 0xFFFF, 0x0222: 0xFFFF, 0x0402: 1}
        kind, destination, values, party, visited = _title_return(self.script.bytecode, 0, 590, initial)
        self.assertEqual((kind, destination), ("new_game", (623, 0)))
        self.assertEqual(party, [0, 1, 2])
        self.assertEqual(values[0x03FA], 0x000F)
        self.assertEqual(values[0x03EE], 0)
        self.assertEqual(values[0x021A], 0xFCFE)
        self.assertIn(base.SURFACE_STATE_RESET_PC, visited)
        self.assertNotIn(0x171, visited)  # old Mass Driver dispatch is dormant

    def test_continue_preserves_saved_progress_without_party_or_reset(self):
        for field, mode in ((590, 1), (622, 1), (0x0400, 3), (0x8400, 3)):
            for progress in (0x000F, 0x07F0, 0xFFFF):
                with self.subTest(field=field, progress=progress):
                    initial = {0x03FA: progress, 0x03EE: 0xC003, 0x021A: 0xAA55, 0x54: 1}
                    kind, actual, values, party, visited = _title_return(self.script.bytecode, 2, field, initial)
                    self.assertEqual((kind, actual), ("continue", mode))
                    for variable, value in initial.items():
                        self.assertEqual(values[variable], value)
                    self.assertEqual(party, [1, 6])
                    self.assertNotIn(0xB8, visited)
                    self.assertNotIn(base.SURFACE_STATE_RESET_PC, visited)

    def test_wrong_legacy_assets_are_rejected_before_overwrite(self):
        for canonical_id in (1586, 1587, 2593, 2595, 2599):
            item = self.before[canonical_id]
            damaged = bytearray(item.data)
            damaged[-1] ^= 1
            inputs = [replace(value, data=bytes(damaged)) if value is item else value for value in self.legacy]
            with self.subTest(canonical_id=canonical_id), self.assertRaises(native.NativeTitleError):
                native.prepare_native_title_resources(inputs, retail_disc2=source_disc_path("retail_disc2"))
        with self.assertRaises(native.NativeTitleError):
            native.prepare_native_title_resources(self.legacy[:-1], retail_disc2=source_disc_path("retail_disc2"))


class NativeSoylentSaveEntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Full current source preparation includes the actual native save
        # handoffs, production interlocks, finale and shutdown scripts.
        fields, donors, _title = campaign._prepare_v240_foundation(
            source_disc_path("mass_driver_base"), source_disc_path("pw_disc1"), include_title=False)
        cls.sources = {622: next(item for item in fields if item.spec.identity.scene == 622),
                       590: next(item for item in donors if item.identity.scene == 590)}

    def test_each_room_overwrites_stale_return_and_preserves_every_progress_word(self):
        for scene, source in self.sources.items():
            fixed = native.prepare_native_save_field(source)
            editor = AtelScript(fixed.components[5])
            start = editor.get_script_pointer(0, 0)
            # Skip INIT_ENTITY_SCRIPT; stop at its exact old-init continuation.
            continuation = struct.unpack_from("<H", editor.bytecode, start + 8)[0]
            for stale in (0, 1, 2, 3, 7, 0xFFFF):
                initial = {0x54: stale, 0x03FA: 0xFFFF, 0x03EE: 0xC003,
                           0x021A: 0xA55A, 0x021E: 0x55AA}
                with self.subTest(scene=scene, stale=stale):
                    result = _run_appointment_vm(editor.bytecode, start_pc=start + 1,
                                                variables=initial, stop_pcs=(continuation,))
                    self.assertEqual(result["variables"][0x54], native.SAVE_RETURNS[scene][1])
                    for variable, value in initial.items():
                        if variable != 0x54:
                            self.assertEqual(result["variables"][variable], value)
                    self.assertEqual(result["reason"], "target")
                    self.assertEqual(result["battle_ids"], ())
                    self.assertIsNone(result["field_change"])

    def test_append_preserves_all_native_actions_cinematic_and_non_script_assets(self):
        for scene, source in self.sources.items():
            with self.subTest(scene=scene):
                fixed = native.prepare_native_save_field(source)
                before, after = AtelScript(source.components[5]), AtelScript(fixed.components[5])
                self.assertEqual(after.bytecode[:before.bytecode_size], before.bytecode)
                self.assertEqual(after.bytecode[after.get_script_pointer(0, 0)], 0xBC)
                self.assertEqual(after.bytecode[after.get_script_pointer(0, 0) + 8:
                                                after.get_script_pointer(0, 0) + 10],
                                 struct.pack("<H", before.get_script_pointer(0, 0) + 1))
                for entity in range(before.entity_count):
                    for script in range(32):
                        if (entity, script) != (0, 0):
                            self.assertEqual(after.get_script_pointer(entity, script), before.get_script_pointer(entity, script))
                self.assertEqual(source.header[:0x10C], fixed.header[:0x10C])
                self.assertEqual(source.header[0x154:], fixed.header[0x154:])
                self.assertEqual(source.graphics, fixed.graphics)
                for index in range(9):
                    if index != 5:
                        self.assertEqual(source.components[index], fixed.components[index])
                self.assertIs(native.prepare_native_save_field(fixed), fixed)

    def test_native_loader_parameter_has_valid_walkmesh_and_explicit_camera(self):
        for scene, source in self.sources.items():
            fixed = native.prepare_native_save_field(source)
            _bundle_id, parameter, expected, triangle = native.SAVE_RETURNS[scene]
            code = AtelScript(fixed.components[5]).bytecode
            self.assertEqual(code[1 + 7 * parameter:8 + 7 * parameter], expected)
            x, z, layer, direction, camera = struct.unpack("<hhBBB", expected)
            self.assertLess(direction, 8)
            self.assertLess(camera, 8)
            triangles = base._walkmesh_layer(fixed.components[1], layer)
            self.assertTrue(base._point_inside_triangle((x, z), triangles[triangle]))

    def test_unsafe_entry_drift_is_rejected(self):
        for scene, source in self.sources.items():
            components = list(source.components)
            editor = AtelScript(components[5])
            parameter = native.SAVE_RETURNS[scene][1]
            script = bytearray(components[5])
            script[editor.bytecode_offset + 1 + 7 * parameter] ^= 1
            components[5] = bytes(script)
            changed = replace(source, components=tuple(components))
            with self.subTest(scene=scene), self.assertRaisesRegex(native.NativeTitleError, "safe save arrival changed"):
                native.prepare_native_save_field(changed)


class NativeSoylentPublicPreparationTests(unittest.TestCase):
    def test_current_public_preparation_delivers_native_title_and_safe_save_contexts(self):
        fields, donors, title = campaign.prepare_campaign(
            source_disc_path("mass_driver_base"), source_disc_path("pw_disc1"),
            retail_disc2=source_disc_path("retail_disc2"))
        self.assertEqual({item.canonical_id: native._identity(item.data) for item in title},
                         native.NATIVE_TITLE_IDENTITIES)
        code = AtelScript(parse_field(next(item.data for item in title if item.canonical_id == 1586)).parts[5].data).bytecode
        self.assertEqual(_title_return(code, 0, 590, {0x03FA: 0xFFFF, 0x03EE: 0xFFFF})[:2],
                         ("new_game", (623, 0)))
        self.assertEqual(_title_return(code, 2, 622, {0x03FA: 0xFFFF})[:2], ("continue", 1))
        for item in (*fields, *donors):
            scene = item.spec.identity.scene if isinstance(item, base.PreparedField) else item.identity.scene
            if scene in native.SAVE_RETURNS:
                editor = AtelScript(item.components[5])
                start = editor.get_script_pointer(0, 0)
                self.assertEqual(editor.bytecode[start:start + 7],
                                 b"\xBC\x35" + struct.pack("<HHB", 0x54, native.SAVE_RETURNS[scene][1], 0x40))

    def test_title_free_combined_preparation_never_requires_retail_title_disc(self):
        with patch.object(native, "prepare_native_title_resources", side_effect=AssertionError("Unexpected title read")) as title:
            fields, donors, resources = campaign.prepare_campaign(
                source_disc_path("mass_driver_base"), source_disc_path("pw_disc1"),
                include_title=False, retail_disc2="missing-retail-title-disc.bin")
        title.assert_not_called()
        self.assertEqual(resources, ())
        self.assertEqual(len(fields) + len(donors), 18)


if __name__ == "__main__":
    unittest.main()
