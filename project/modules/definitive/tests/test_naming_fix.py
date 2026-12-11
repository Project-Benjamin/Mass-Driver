"""Run the original and repaired name writer, including complete saved records."""
import hashlib
import importlib.util
import struct
import unittest

from modules.definitive import naming_fix
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_mechanics import _retail_sources
from shared.tools.xgdialog import PLAIN_ENCODE

KERNEL, CONTEXT, STACK = 0x8006D634, 0x80100000, 0x801FE000


def encoded(text):
    return bytes(PLAIN_ENCODE[char] for char in text)


@unittest.skipUnless(len(_retail_sources()) == 2, "Both local USA retail discs required")
class NamingBinaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = [(disc, RetailDisc(path, disc).read(2600))
                       for disc, path in _retail_sources()]

    def test_exact_one_byte_patch_on_both_discs(self):
        for disc, original in self.sources:
            with self.subTest(disc=disc):
                output, audit = naming_fix.build_naming_replacements({2600: original}.__getitem__)
                self.assertEqual(set(output), {2600})
                self.assertEqual([i for i, (a, b) in enumerate(zip(original, output[2600])) if a != b], [0x6BD8])
                self.assertEqual(hashlib.sha256(output[2600]).hexdigest(), naming_fix.OUTPUT_SHA256)
                self.assertEqual(audit['changed_bytes'], [0x6BD8])

    def test_unknown_truncated_and_already_patched_sources_refused(self):
        original = self.sources[0][1]
        unknown = bytearray(original)
        unknown[0x200] ^= 1
        for source in (bytes(unknown), original[:-1], naming_fix.patch_naming(original)):
            with self.assertRaises(naming_fix.NamingFixError):
                naming_fix.patch_naming(source)


@unittest.skipUnless(importlib.util.find_spec("unicorn") and len(_retail_sources()) == 2,
                     "Unicorn and both local USA retail discs required")
class NamingNativeCpuTests(unittest.TestCase):
    def test_original_failure_and_fixed_writer_preserve_full_kernel(self):
        from modules.definitive.cpu_audit import Machine
        specs = []
        for slot in range(31):
            for name in ('Boss', 'ss', 's', 'Citan', 'Citan ', '12345678s'):
                specs.append(((slot, slot, slot), encoded(name)))
        for slot in (0, 11):
            for glyph in sorted(PLAIN_ENCODE):
                if len(glyph) == 1:
                    specs.append(((slot, slot, slot), encoded('Q'+glyph)))
        for aliases in ((0, 11, 29), (2, 9, 2), (30, 0, 30)):
            for name in ('Boss', 'Kislevs', 's', 'ss', 'Citan', 'Citan ', 'Boss  ',
                         's s', 'ss ', '', ' ', '   ', 'S', 'SS', 'sBoss',
                         'sBossS', '12345678s', 'sssssssss'):
                specs.append((aliases, encoded(name)))
        for length in range(19):
            for tail in ('s', ' '):
                specs.append(((0, 11, 29), encoded('A'+tail*length)))
        original_kernel = bytes((i*37+13) & 255 for i in range(0x2358))
        cases = 0
        for disc, path in _retail_sources():
            retail = RetailDisc(path, disc).read(2600)
            for variant, data, padding in (("retail", retail, 0x4F),
                                            ("fixed", naming_fix.patch_naming(retail), 0x10)):
                machine = Machine(data, 0x801C5000)
                machine.write(0x800625A0, struct.pack('<I', CONTEXT))
                for aliases, source in specs:
                    with self.subTest(disc=disc, variant=variant, aliases=aliases, source=source.hex()):
                        machine.write(KERNEL, original_kernel)
                        machine.write(CONTEXT+0x1E28, bytes(aliases))
                        machine.write(STACK+0x40, (source+b'\0'+bytes(32))[:32])
                        machine.reg('sp', STACK)
                        machine.run(0x801CBBC4, 0x801CBCE4, max_instructions=10000)
                        content = source.split(b'\0')[0][:18]
                        trimmed = content.rstrip(bytes([padding]))
                        if not trimmed and content:
                            trimmed = content[:1]  # preserve original all-padding behavior
                        record = (trimmed+bytes(20))[:20]
                        expected = bytearray(original_kernel)
                        for slot in set(aliases):
                            expected[slot*20:slot*20+20] = record
                        self.assertEqual(machine.read(KERNEL, len(expected)), expected)
                        if source == encoded('Boss'):
                            self.assertEqual(record.split(b'\0')[0], encoded('Bo' if variant == 'retail' else 'Boss'))
                        cases += 1
        self.assertEqual(cases, 1768)


if __name__ == '__main__':
    unittest.main()
