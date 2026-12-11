"""Native stat and healing evidence for the guarded accessory tooltip repairs."""
from importlib.util import find_spec
from pathlib import Path
import struct
import unittest

from modules.definitive.build import RetailDisc
from modules.definitive.description_fixes import build_description_replacements
from modules.definitive.item_spell_audit import AuditError, archive_members, decode_member, record_rows
from shared.project_registry import load_registry
from shared.tools.xgfield import compress_lzss_retail

ROOT = Path(__file__).resolve().parents[3]


class AccessoryDescriptionTests(unittest.TestCase):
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

    def test_changed_native_stat_or_healing_consumers_reject_tooltip_claims(self):
        source = self.discs[0]
        for cid, offset in ((2599, 0x1E858), (38, 0x292B0), (38, 0x250C8)):
            code = bytearray(source.read(cid) if cid == 2599 else decode_member(source.read(cid)))
            code[offset] ^= 1
            changed = bytes(code) if cid == 2599 else compress_lzss_retail(bytes(code))
            with self.subTest(cid=cid, offset=offset), self.assertRaisesRegex(AuditError, "stat or healing"):
                build_description_replacements(lambda request: changed if request == cid else source.read(request))

    @unittest.skipUnless(find_spec("unicorn"), "native CPU audit requires requirements-audit.txt")
    def test_goddess_and_mermaid_raise_ether_defense_not_physical_defense(self):
        from modules.definitive.cpu_audit import Machine
        for source in self.discs:
            accessories = record_rows(decode_member(archive_members(source.read(2594), 56)[2]), 16, 200)
            machine = Machine(source.read(2599), 0x801C5000)
            # Independently named control effects establish the stat mapping.
            for accessory, offsets, amount in ((31, (0x2C, 0x2F), 10),
                                                (32, (0x2B, 0x2C), 10),
                                                (116, (0x28, 0x2C), 10),
                                                (117, (0x28, 0x2D), 5),
                                                (140, (0x2B, 0x2C), 10)):
                for before in (0, 5, 100):
                    record = bytearray([0x55] * 0xA4)
                    record[0x28:0x30] = bytes([before] * 8)
                    machine.write(0x80100000, record)
                    machine.write(0x80101000, accessories[accessory])
                    machine.reg("a1", 0x80100000)
                    machine.reg("a2", 0x80101000)
                    machine.run(0x801E3858, 0x801E3978)
                    expected = bytearray(record)
                    for offset in offsets:
                        expected[offset] += amount
                    self.assertEqual(machine.read(0x80100000, len(record)), expected,
                                     (source.disc, accessory, before))

    @unittest.skipUnless(find_spec("unicorn"), "native CPU audit requires requirements-audit.txt")
    def test_life_stone_doubles_battle_item_healing_but_not_menu_recovery(self):
        from modules.definitive.cpu_audit import Machine, BATTLE_BASE
        for source in self.discs:
            archive = archive_members(source.read(2594), 56)
            items = record_rows(decode_member(archive[0]), 16, 150)
            accessories = record_rows(decode_member(archive[2]), 16, 200)
            menu = Machine(source.read(2599), 0x801C5000)
            for previous in (0, 1, 0x80, 0x4000):
                record = bytearray(0xA4)
                struct.pack_into("<H", record, 0x86, previous)
                menu.write(0x80100000, record)
                menu.write(0x80101000, accessories[112])
                menu.reg("a1", 0x80100000)
                menu.reg("a2", 0x80101000)
                menu.run(0x801E376C, 0x801E3858)
                expected = bytearray(record)
                struct.pack_into("<H", expected, 0x86, previous | 0x80)
                self.assertEqual(menu.read(0x80100000, len(record)), expected)

            menu.write(0x8010001C, struct.pack("<I", 0x80101000))
            menu.write(0x80101000, b"".join(items))
            for item in (1, 4, 57):
                for hp in (1, 100, 850):
                    for life in (0, 0x80):
                        record = bytearray(0xA4)
                        struct.pack_into("<HHHH", record, 0x4C, hp, 900, 10, 99)
                        struct.pack_into("<H", record, 0x86, life)
                        menu.write(0x8006D8A0, record)
                        menu.reg("a0", 0x80100000)
                        menu.reg("a1", 0)
                        menu.reg("a2", item)
                        menu.reg("sp", 0x801FF000)
                        menu.run(0x801E31C0, 0x801E32F0)
                        expected = bytearray(record)
                        struct.pack_into("<H", expected, 0x4C, min(900, hp + items[item][8] * 50))
                        self.assertEqual(menu.read(0x8006D8A0, len(record)), expected)

            entities, item_address = 0x800CCCE8, 0x800D2200
            battle = Machine(decode_member(source.read(38)), BATTLE_BASE)
            battle.write(0x800C34B0, struct.pack("<I", entities))
            battle.write(item_address, b"".join(items))
            for item in (1, 2, 3, 4):
                for slot in range(3):
                    for life in (0, 0x80):
                        record = bytearray(0x170)
                        struct.pack_into("<H", record, 0x86, life)
                        address = entities + slot * 0x170
                        battle.write(address, record)
                        battle.reg("a0", slot)
                        battle.reg("a1", item)
                        battle.reg("sp", 0x801FF000)
                        battle.run(0x80098D2C, 0x80098E24)
                        heal = struct.unpack("<I", battle.read(entities + 0x5F6C + slot * 4, 4))[0]
                        self.assertEqual(heal, items[item][8] * 50 * (2 if life else 1))
                        self.assertEqual(battle.read(address, len(record)), record)


if __name__ == "__main__":
    unittest.main()
