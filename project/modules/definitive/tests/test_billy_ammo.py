"""Validate the bounded retail repair, including R3000A load-delay spacing."""
from importlib.util import find_spec
from pathlib import Path
import struct
import unittest

from modules.definitive import mechanics, deus_fix
from modules.definitive.build import RetailDisc
from modules.definitive.cpu_audit import Machine, BATTLE_BASE, billy_ammo_cases
from modules.definitive.item_spell_audit import archive_members, decode_member
from modules.definitive.tests.test_mechanics import _retail_sources
from modules.definitive.tests.test_deus_fix import _reads


@unittest.skipUnless(_retail_sources(), "Configured USA retail disc required")
class BillyAmmoBinaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = [RetailDisc(path, disc) for disc, path in _retail_sources()]
        cls.fix = next(f for f in mechanics.BATTLE_FIXES if f.id == "billy_equipped_ether_ammo")

    def test_both_discs_only_change_the_existing_instruction_allocation(self):
        for source in self.sources:
            with self.subTest(disc=source.disc):
                before = deus_fix._decode(source.read(38))
                after = mechanics.patch_decoded_battle_overlay(before, (self.fix.id,))
                start, end = self.fix.offset, self.fix.offset + len(self.fix.after)
                self.assertEqual((start, end), (0x24878, 0x248C0))
                self.assertEqual(before[:start], after[:start])
                self.assertEqual(before[end:], after[end:])
                self.assertEqual(len(after), len(before))
                self.assertEqual(after[start:end], self.fix.after)
                # Initializers that the upstream repair compacted stay exact.
                self.assertEqual(after[0x2B6F4:0x2B97C], before[0x2B6F4:0x2B97C])

    def test_every_load_has_a_safe_r3000_delay_and_the_native_gate_is_retained(self):
        data = self.fix.after
        for offset in range(0, len(data) - 4, 4):
            word, following = struct.unpack_from("<II", data, offset)
            if word >> 26 in (32, 33, 35, 36, 37):
                self.assertNotIn((word >> 16) & 31, _reads(following),
                                 f"R3000A load delay at {self.fix.offset + offset:#x}")
        branch = struct.unpack_from("<I", data, 7 * 4)[0]
        self.assertEqual(branch, 0x1060000A)
        self.assertEqual(self.fix.offset + 7 * 4 + 4 + (branch & 0xFFFF) * 4, 0x248C0)
        self.assertEqual(struct.unpack_from("<I", data, 8 * 4)[0], 0x00821021)


@unittest.skipUnless(find_spec("unicorn") and _retail_sources(),
                     "Unicorn and configured USA retail disc required")
class BillyAmmoCpuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        disc, path = _retail_sources()[0]
        source = RetailDisc(path, disc)
        cls.before = deus_fix._decode(source.read(38))
        cls.after = mechanics.patch_decoded_battle_overlay(cls.before)
        cls.ammo = decode_member(archive_members(source.read(2614), 38)[36])

    def test_native_stale_cache_regression_and_all_six_element_switches(self):
        before = billy_ammo_cases(self.before, self.ammo)
        after = billy_ammo_cases(self.after, self.ammo)
        self.assertEqual(len(after), 216)
        self.assertEqual(sum(not row["passed"] for row in before), 180)
        self.assertTrue(all(row["passed"] for row in after))

    def test_every_actor_and_attack_index_preserves_the_native_billy_gate(self):
        machine = Machine(self.after, BATTLE_BASE)
        machine.write(0x800D2500, self.ammo[800:1568])
        machine.write(0x800C34B0, struct.pack("<I", 0x80110000))
        machine.write(0x800C3E00, struct.pack("<I", 0x80100000))
        machine.write(0x800C3DFC, struct.pack("<I", 0x80120000))
        for actor in range(11):
            for index in range(256):
                record = bytearray([0x55] * 0xA4)
                record[0x56] = actor
                record[0x70:0x72] = bytes((67, 72))
                machine.write(0x80100000, record)
                machine.write(0x80115FC2, bytes([index]))
                expected = bytearray([0x55] * 40)
                machine.write(0x80120000, expected)
                machine.run(BATTLE_BASE + 0x2485C, BATTLE_BASE + 0x248C0)
                if actor == 4 and index in (4, 5):
                    expected[0x22] = self.ammo[(67 if index == 4 else 72) * 16 + 0xC]
                with self.subTest(actor=actor, attack=index):
                    self.assertEqual(machine.read(0x80120000, 40), expected)
                    self.assertEqual(machine.read(0x80100000, 0xA4), record)


if __name__ == "__main__":
    unittest.main()
