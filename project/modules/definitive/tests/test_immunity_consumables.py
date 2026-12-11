"""Original ineffective protections versus composed repair and native status gates."""
from importlib.util import find_spec
from pathlib import Path
import struct
import unittest

from modules.definitive import restoration
from modules.definitive.build import RetailDisc
from modules.definitive.item_spell_audit import archive_members, decode_member, record_rows
from shared.project_registry import load_registry

ROOT = Path(__file__).resolve().parents[3]
ENTITIES, ITEMS = 0x800CCCE8, 0x800D2200


@unittest.skipUnless(find_spec("unicorn"), "native CPU audit requires requirements-audit.txt")
class ImmunityConsumableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = []
        registry = load_registry(ROOT)
        for disc in (1, 2):
            path = Path(registry["sources"][f"retail_disc{disc}"]["path"])
            if not path.is_absolute(): path = ROOT / path
            if not path.is_file(): raise unittest.SkipTest("Both local USA retail discs required")
            source = RetailDisc(path, disc)
            repaired, _ = restoration.build_restoration_replacements(source.read)
            cls.sources.append((source, repaired))

    def machine(self, source, repaired=None):
        from modules.definitive.cpu_audit import Machine, BATTLE_BASE
        read = lambda cid: (repaired or {}).get(cid, source.read(cid))
        machine = Machine(decode_member(read(38)), BATTLE_BASE)
        rows = record_rows(decode_member(archive_members(read(2614), 38)[2]), 16, 150)
        machine.write(ITEMS, b"".join(rows))
        machine.write(0x800C34B0, struct.pack("<I", ENTITIES))
        return machine

    def use(self, machine, item, slot=0):
        machine.reg("a0", slot); machine.reg("a1", item); machine.reg("sp", 0x801FF000)
        machine.end, machine.reached = 0x80099474, False
        machine.cpu.emu_start(0x80098D2C, 0, count=1500)
        self.assertTrue(machine.reached, hex(machine.reg("pc")))

    def blocked(self, machine, address, word, bit):
        from unicorn import UC_HOOK_CODE
        machine.write(0x800C3E34, struct.pack("<I", address))
        machine.reg("s1", bit); machine.reg("s2", 0)
        reached = []
        def boundary(cpu, pc, size, data):
            if pc in (0x80097BD0, 0x80097CEC):
                reached.append(pc); cpu.emu_stop()
        hook = machine.cpu.hook_add(UC_HOOK_CODE, boundary)
        machine.end = None
        machine.cpu.emu_start(0x80097A28 if word == 0x7E else 0x80097A68, 0, count=100)
        machine.cpu.hook_del(hook)
        self.assertEqual(len(reached), 1)
        return reached[0] == 0x80097CEC

    def test_actual_item_dispatch_preserves_full_records_and_gear_rejection(self):
        for source, repaired in self.sources:
            for variant, changes in (("retail", None), ("repaired", repaired)):
                machine = self.machine(source, changes)
                for item, offset, mask in ((23, 0x7E, 0x3F7C), (24, 0x82, 0xFFFE)):
                    for slot in range(11):
                        for gear in (0, 0x80):
                            for prior in (0, 1, 0x1200, 0xFFFF):
                                record = bytearray(0x170)
                                for at, value in ((0x7C, 0x8000), (0x80, 0xA000),
                                                  (0x7E, prior), (0x82, prior),
                                                  (0x84, 0x1234), (0x88, 0x5678), (0x8C, 0x9012)):
                                    struct.pack_into("<H", record, at, value)
                                record[0x15A] = gear
                                address = ENTITIES + slot*0x170
                                machine.write(address, record)
                                self.use(machine, item, slot)
                                expected = bytearray(record)
                                if variant == "repaired" and not gear:
                                    struct.pack_into("<H", expected, offset, prior | mask)
                                self.assertEqual(machine.read(address, len(record)), expected,
                                                 (source.disc, variant, item, slot, gear, prior))

    def test_native_status_application_rejects_advertised_category_only_after_item(self):
        for source, repaired in self.sources:
            for variant, changes in (("retail", None), ("repaired", repaired)):
                machine = self.machine(source, changes)
                for item in (23, 24):
                    machine.write(ENTITIES, bytes(0x170))
                    self.use(machine, item)
                    pristine = machine.read(ENTITIES, 0x170)
                    for word in (0x7E, 0x82):
                        immunity = struct.unpack_from("<H", pristine, word)[0]
                        for power in range(16):
                            machine.write(ENTITIES, pristine)
                            bit = 1 << power
                            expected = bool(immunity & bit & (0xFFFD if word == 0x7E else 0xFFFF))
                            self.assertEqual(self.blocked(machine, ENTITIES, word, bit), expected,
                                             (source.disc, variant, item, word, bit))
                    if variant == "retail": self.assertEqual(pristine, bytes(0x170))

    def test_other_status_items_and_actual_play_dead_success_cancel_stay_native(self):
        for source, repaired in self.sources:
            original, fixed = self.machine(source), self.machine(source, repaired)
            for item in (12, 13, *range(15, 23), *range(25, 33)):
                for gear in (0, 0x80):
                    record = bytearray(0x170)
                    for at in range(0x7A, 0x90, 2): struct.pack_into("<H", record, at, 0x1234)
                    record[0x15A] = gear
                    outputs = []
                    for machine in (original, fixed):
                        machine.write(ENTITIES, record)
                        self.use(machine, item)
                        outputs.append(machine.read(ENTITIES, len(record)))
                    self.assertEqual(*outputs, (source.disc, item, gear))
            for machine in (original, fixed):
                for slot in range(3):
                    machine.write(ENTITIES, bytes(11*0x170))
                    machine.write(0x800C34AD, b"\x02")
                    address = ENTITIES + slot*0x170
                    record = bytearray(0x170)
                    struct.pack_into("<H", record, 0x7A, 0xFFFF)
                    machine.write(address, record)
                    machine.write(0x800C3AA4 + slot*2, struct.pack("<H", 0x2345))
                    self.use(machine, 21, slot)
                    struct.pack_into("<H", record, 0x7C, 2)
                    struct.pack_into("<H", record, 0x7A, 0xFFEF)
                    self.assertEqual(machine.read(address, len(record)), record)
                    self.use(machine, 22, slot)
                    struct.pack_into("<H", record, 0x7C, 0)
                    struct.pack_into("<H", record, 0x7A, 0x2345)
                    self.assertEqual(machine.read(address, len(record)), record)


if __name__ == "__main__":
    unittest.main()
