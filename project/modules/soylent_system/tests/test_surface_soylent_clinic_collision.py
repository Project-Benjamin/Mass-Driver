"""Regression for a native scheduler collision, not a rendered runtime test."""
from dataclasses import replace
import struct
import unittest

from modules.soylent_system import base, build as campaign
from modules.soylent_system.tests.disc_fixtures import source_disc_path
from modules.soylent_system.tools import surface_soylent_clinic_collision as fix
from modules.soylent_system.tools import surface_soylent_canonical_dialogue as wording
from shared.tools.xgscript import AtelScript


class ClinicCollisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source, donor = source_disc_path("mass_driver_base"), source_disc_path("pw_disc1")
        if not source.is_file() or not donor.is_file():
            raise unittest.SkipTest("Configured chapter discs are unavailable")
        fields, donors, _ = campaign._prepare_v240_foundation(source, donor, include_title=False)
        cls.before = next(item for item in donors if item.identity.scene == 550)
        cls.after = fix.prepare_clinic_collision(cls.before)
        cls.old = AtelScript(cls.before.components[5])
        cls.new = AtelScript(cls.after.components[5])
        cls.other = fields[0]

    def test_only_physician_init_pointer_and_four_appended_bytes_change(self):
        self.assertEqual(self.new.bytecode[:self.old.bytecode_size], self.old.bytecode)
        self.assertEqual(self.new.bytecode[self.old.bytecode_size:], b"\xCD\x01\xB5\x06")
        self.assertEqual(self.new.get_script_pointer(16, 0), self.old.bytecode_size)
        for entity in range(self.old.entity_count):
            for slot in range(32):
                if (entity, slot) != (16, 0):
                    self.assertEqual(self.new.get_script_pointer(entity, slot), self.old.get_script_pointer(entity, slot))
        for part in range(9):
            if part != 5:
                self.assertEqual(self.before.components[part], self.after.components[part])
        self.assertEqual(self.before.graphics, self.after.graphics)

    def test_unused_touch_stop_cannot_preempt_update_but_cross_remains_available(self):
        # Native r2 capture: physician flags0x2130; slot0 update priority7
        # paused at09AA, while repeated contact3/STOP priority4 wins each tick.
        # The engine gates contact withA20000, and Cross with220000.
        flags = 0x2130
        def scheduled_priority(current, cross=False):
            priorities = [7]
            if not current & (0x220000 if cross else 0xA20000):
                priorities.append(3 if cross else 4)
            return min(priorities)
        self.assertEqual(scheduled_priority(flags), 4)
        wrapper = self.new.bytecode[self.new.get_script_pointer(16, 0):]
        self.assertEqual(wrapper[0], 0xCD)
        flags |= fix.CONTACT_ONLY_FLAG  # Exact native CD operation.
        self.assertEqual(scheduled_priority(flags), 7)
        self.assertEqual(scheduled_priority(flags, cross=True), 3)
        # CD suppresses activation, not physical solidity or action bytecode.
        self.assertEqual(self.new.get_script_pointer(16, 2), fix.ACTION_PC)
        self.assertEqual(self.new.get_script_pointer(16, 3), fix.CONTACT_PC)
        self.assertEqual(flags & 0x80, 0)

    def test_original_init_cannot_clear_contact_suppression(self):
        # Walk the complete frozen init with explicit opcode lengths and native
        # m0 mutations. All branches are followed in isolation; no unknown skip.
        code = self.new.bytecode
        work = [(self.new.get_script_pointer(16, 0), 0xB0)]
        seen, endings = set(), []
        while work:
            pc, flags = work.pop()
            if (pc, flags) in seen:
                continue
            seen.add((pc, flags))
            op = code[pc]
            if op == 0:
                endings.append(flags)
                continue
            if op == 1:
                work.append((struct.unpack_from("<H", code, pc + 1)[0], flags))
                continue
            if op == 2:
                work.extend(((pc + 8, flags), (struct.unpack_from("<H", code, pc + 6)[0], flags)))
                continue
            if op == 0xCD:
                flags |= 0x800000
                size = 1
            elif op == 0x0B:  # INIT_NPC retains flags; sprite initialization.
                flags = (flags & ~0x80) | 0x100
                size = 3
            elif op == 0xF8:
                mode, value = code[pc + 1], struct.unpack_from("<H", code, pc + 2)[0]
                if mode == 0: flags |= value
                elif mode == 7: pass  # Clears m4 upper flags, not m0.
                else: raise AssertionError((pc, mode))
                size = 4
            elif op == 0x20:
                # Checked init uses transit1 or stationary12; both native
                # masks preserve the collision-event suppression high bit.
                self.assertIn(code[pc + 1:pc + 3], (b"\x01\x80", b"\x0C\x80"))
                flags &= ~0x080000BC
                size = 3
            elif op == 0x23:
                size = 1
            elif op in (0x19, 0x35, 0x3E): size = 6
            elif op in (0x1A, 0x24): size = 2
            elif op == 0x69: size = 3
            elif op == 0x18: size = 5
            else: raise AssertionError(f"Unmodeled physician init opcode{op:02X} at{pc:04X}")
            work.append((pc + size, flags))
        self.assertTrue(endings)
        self.assertTrue(all(flags & fix.CONTACT_ONLY_FLAG for flags in endings))
        self.assertTrue(all(not flags & 0x220000 for flags in endings))

    def test_revised_dialogue_is_preserved_and_other_fields_are_unchanged(self):
        revised = wording.prepare_canonical_dialogue(self.before)
        result = fix.prepare_clinic_collision(revised)
        self.assertEqual(result.components[7], revised.components[7])
        self.assertEqual(result.components[5], self.after.components[5])
        self.assertIs(fix.prepare_clinic_collision(self.other), self.other)

    def test_modified_or_already_patched_input_is_rejected(self):
        parts = list(self.before.components)
        damaged = bytearray(parts[5]); damaged[-1] ^= 1; parts[5] = bytes(damaged)
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            fix.prepare_clinic_collision(replace(self.before, components=tuple(parts)))
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            fix.prepare_clinic_collision(self.after)
