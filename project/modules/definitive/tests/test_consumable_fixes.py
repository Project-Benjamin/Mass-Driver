"""Prove native status-item repairs and archive/composition confinement."""
from importlib.util import find_spec
from pathlib import Path
import hashlib
import struct
import unittest

from modules.definitive import consumable_fixes as fix, restoration, mechanics, deus_fix
from modules.definitive.build import RetailDisc
from modules.definitive.description_fixes import build_description_replacements
from modules.definitive.item_spell_audit import (
    AuditError, archive_members, decode_member, indexed_strings, record_rows,
)
from shared.project_registry import load_registry

ROOT = Path(__file__).resolve().parents[3]


class ConsumableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registry = load_registry(ROOT)
        cls.discs = []
        for disc in (1, 2):
            path = Path(registry["sources"][f"retail_disc{disc}"]["path"])
            if not path.is_absolute():
                path = ROOT / path
            if not path.is_file():
                raise unittest.SkipTest("Both local USA retail discs required")
            cls.discs.append(RetailDisc(path, disc))

    def test_both_copies_change_only_three_masks_and_keep_descriptions(self):
        for source in self.discs:
            with self.subTest(disc=source.disc):
                descriptions, _ = build_description_replacements(source.read)
                descriptions[12345] = b"unrelated owned resource"
                original_input = dict(descriptions)
                output, audit = fix.build_consumable_replacements(source.read, descriptions)
                self.assertEqual(descriptions, original_input)
                self.assertEqual(output[12345], descriptions[12345])
                self.assertEqual(audit["runtime_status"], "untested")
                self.assertEqual([row["canonical"] for row in audit["copies"]], [2594, 2614])
                for cid, count, selected in ((2594, 56, 0), (2614, 38, 2)):
                    before = archive_members(descriptions.get(cid, source.read(cid)), count)
                    after = archive_members(output[cid], count)
                    for member in range(count):
                        if member != selected:
                            self.assertEqual(before[member], after[member])
                    old, new = decode_member(before[selected]), decode_member(after[selected])
                    expected = bytearray(old)
                    for item, _, mask, _ in fix.ITEM_REPAIRS:
                        struct.pack_into("<H", expected, item*16+10, mask)
                    self.assertEqual(new[:len(old)], expected)
                    self.assertLessEqual(len(new) - len(old), 7)
                    self.assertFalse(any(new[len(old):]))
                    self.assertEqual([i for i, (a, b) in enumerate(zip(old, new)) if a != b], [0xEB, 0x17A, 0x18A])
                    rows = record_rows(new, 16, 150)
                    self.assertEqual(int.from_bytes(rows[14][10:12], "little"), 0x3000)
                    self.assertEqual(int.from_bytes(rows[23][10:12], "little"), 0x20)
                    self.assertEqual(int.from_bytes(rows[24][10:12], "little"), 0x10)
                    self.assertEqual(rows[12], record_rows(old, 16, 150)[12])
                    self.assertEqual(rows[13], record_rows(old, 16, 150)[13])
                strings = indexed_strings(decode_member(archive_members(output[2594], 56)[40]))
                self.assertEqual(strings[32]["text"], "Ether / Eth Def values + 10")
                self.assertEqual(strings[112]["text"], "Doubles battle HP recovery")
                self.assertEqual(strings[140]["text"], "Ether and Eth Def values +10")

    def test_clean_source_and_description_composition_have_identical_item_rows(self):
        for source in self.discs:
            clean, _ = fix.build_consumable_replacements(source.read)
            composed, audit = restoration.build_restoration_replacements(source.read)
            self.assertIn("consumables", audit["repairs"])
            for cid, count, member in ((2594, 56, 0), (2614, 38, 2)):
                a = decode_member(archive_members(clean[cid], count)[member])
                b = decode_member(archive_members(composed[cid], count)[member])
                self.assertEqual(a, b)
            # Direct callers receive the required native correction as well.
            code = decode_member(clean[38])
            native = next(f for f in mechanics.BATTLE_FIXES if f.id == fix.IMMUNITY_FIX_ID)
            self.assertEqual(code[native.offset:native.offset+len(native.after)], native.after)
            expected = bytearray(decode_member(source.read(38)))
            expected[native.offset:native.offset+len(native.after)] = native.after
            self.assertEqual(code[:len(expected)], expected)

    def test_unknown_sources_compositions_partial_and_repeated_repairs_fail_closed(self):
        source = self.discs[0]
        patched, _ = fix.build_consumable_replacements(source.read)
        described, _ = build_description_replacements(source.read)
        for existing in (patched, {2594: patched[2594]}, {2614: patched[2614]}):
            with self.subTest(repeated=tuple(existing)), self.assertRaises(AuditError):
                fix.build_consumable_replacements(source.read, existing)
        for cid in (2594, 2614):
            data = bytearray(described.get(cid, source.read(cid)))
            data[-8] ^= 1
            with self.subTest(foreign=cid), self.assertRaises(AuditError):
                fix.build_consumable_replacements(source.read, {cid: bytes(data)})
        for cid, offset in ((2594, 100), (2614, 100), (38, 100), (2599, 0x1699C)):
            data = bytearray(source.read(cid))
            data[offset] ^= 1
            with self.subTest(source=cid), self.assertRaises(AuditError):
                fix.build_consumable_replacements(
                    lambda request: bytes(data) if request == cid else source.read(request))

    def test_native_composition_rejects_unknown_partial_and_broken_handler_edits(self):
        from shared.tools.xgfield import compress_lzss_retail
        source = self.discs[0]
        original = decode_member(source.read(38))
        native = next(f for f in mechanics.BATTLE_FIXES if f.id == fix.IMMUNITY_FIX_ID)
        for offset in (100, native.offset, native.offset + 12):
            changed = bytearray(original)
            changed[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(AuditError):
                fix.build_consumable_replacements(source.read, {38: compress_lzss_retail(bytes(changed))})
        partial = bytearray(original)
        offset, _, after = deus_fix.BLOCKS[0]
        partial[offset:offset+len(after)] = after
        with self.assertRaisesRegex(AuditError, "Partial Deus"):
            fix.build_consumable_replacements(source.read, {38: compress_lzss_retail(bytes(partial))})

    @unittest.skipUnless(find_spec("unicorn"), "native CPU audit requires requirements-audit.txt")
    def test_actual_native_handler_reproduces_defect_and_repairs_both_status_groups(self):
        from modules.definitive.cpu_audit import Machine, BATTLE_BASE
        entities, items_address = 0x800CCCE8, 0x800D2200
        for source in self.discs:
            composed, _ = restoration.build_restoration_replacements(source.read)
            for variant, read in (("retail", source.read),
                                  ("repaired", lambda cid: composed.get(cid, source.read(cid)))):
                code = decode_member(read(38))
                normalized = bytearray(code)
                native = next(f for f in mechanics.BATTLE_FIXES if f.id == fix.IMMUNITY_FIX_ID)
                normalized[native.offset:native.offset+len(native.before)] = native.before
                self.assertEqual(hashlib.sha256(normalized[fix.ITEM_HANDLER_START:fix.ITEM_HANDLER_END]).hexdigest(),
                                 fix.ITEM_HANDLER_SHA256)
                rows = record_rows(decode_member(archive_members(read(2614), 38)[2]), 16, 150)
                self.assertEqual(rows, record_rows(decode_member(archive_members(read(2594), 56)[0]), 16, 150))
                machine = Machine(code, BATTLE_BASE)
                machine.write(items_address, b"".join(rows))
                machine.write(0x800C34B0, struct.pack("<I", entities))
                for item in (12, 13, 14):
                    for slot in range(11):
                        for mode in (0, 0x80):
                            for physical in (0, 0x800, 0x1000, 0x2000, 0x8000, 0xFFFF):
                                for mental in (0, 0x1000, 0x2000, 0xFFFF):
                                    record = bytearray(0x170)
                                    for offset, value in ((0x4C, 99), (0x4E, 999), (0x7A, 0xFFFF),
                                                          (0x7C, physical), (0x80, mental),
                                                          (0x84, 0x1234), (0x88, 0x5678)):
                                        struct.pack_into("<H", record, offset, value)
                                    record[0x15A] = mode
                                    address = entities + slot * 0x170
                                    machine.write(address, record)
                                    machine.reg("a0", slot)
                                    machine.reg("a1", item)
                                    machine.reg("sp", 0x801FF000)
                                    machine.end, machine.reached = 0x80099474, False
                                    machine.cpu.emu_start(0x80098D2C, 0, count=1500)
                                    self.assertTrue(machine.reached)
                                    expected = bytearray(record)
                                    if mode == 0:
                                        cures_physical = item == 12 or (item == 14 and variant == "repaired")
                                        cures_mental = item in (13, 14)
                                        if cures_physical:
                                            struct.pack_into("<H", expected, 0x7C, physical & 0x8000)
                                        if cures_mental:
                                            struct.pack_into("<H", expected, 0x7A, 0xFFDF)
                                            struct.pack_into("<H", expected, 0x80, 0)
                                    self.assertEqual(machine.read(address, len(record)), expected,
                                                     (source.disc, variant, item, slot, mode, physical, mental))

    @unittest.skipUnless(find_spec("unicorn"), "native CPU audit requires requirements-audit.txt")
    def test_menu_status_cures_keep_native_unusable_path_and_do_not_consume(self):
        from modules.definitive.cpu_audit import Machine
        for source in self.discs:
            output, _ = restoration.build_restoration_replacements(source.read)
            for variant, read in (("retail", source.read),
                                  ("repaired", lambda cid: output.get(cid, source.read(cid)))):
                machine = Machine(read(2599), 0x801C5000)
                rows = record_rows(decode_member(archive_members(read(2594), 56)[0]), 16, 150)
                machine.write(0x800625A0, struct.pack("<I", 0x80100000))
                machine.write(0x80100330, struct.pack("<I", 0x80101000))
                machine.write(0x8010101C, struct.pack("<I", 0x80102000))
                machine.write(0x80102000, b"".join(rows))
                for item in (1, 12, 13, 14, 23, 24):
                    self.assertEqual(rows[item][6], 0xC0 if item == 1 else 0x40)
                    record = bytes([0x55] * 0xA4)
                    inventory = bytes([5] * 150)
                    machine.write(0x8006D8A0, record)
                    machine.write(0x8006F5C4, inventory)
                    machine.write(0x8006F65A, bytes([item]))
                    machine.reg("a0", 0)
                    machine.reg("a1", 0)
                    machine.reg("sp", 0x801FF000)
                    # This runs the original branch: unavailable cures bypass
                    # target UI/use; Aquasol reaches its native usable path.
                    machine.end = 0x801DB9E4 if item == 1 else 0x801DBD14
                    machine.reached = False
                    machine.cpu.emu_start(0x801DB920, 0, count=300)
                    self.assertTrue(machine.reached, (source.disc, variant, item))
                    self.assertEqual(machine.reg("s3"), 1 if item == 1 else 0)
                    self.assertEqual(machine.read(0x8006D8A0, len(record)), record)
                    self.assertEqual(machine.read(0x8006F5C4, len(inventory)), inventory)


if __name__ == "__main__":
    unittest.main()
