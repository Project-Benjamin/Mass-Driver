"""Empty-slot allocation preserves native boot links and all unrelated bytes."""
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from shared.tools import xgallocate as allocate
from shared.tools.xgdialog_name_color import EMBEDDED_FAT_OFFSET, EXE_SIZE, verify_executable_image
from shared.tools.xgdisc import Mode2Image, RAW_SECTOR_SIZE, USER_DATA_OFFSET, USER_DATA_SIZE
from shared.tools.xgmode2 import regenerate_mode2_form1


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixture(path, *, special=None, mirror_error=False, entries=4147):
    """Small complete raw disc with a relocated native-sized boot executable."""
    fat = bytearray(entries * 7)
    fat[17 * 7:18 * 7] = (50).to_bytes(3, 'little') + EXE_SIZE.to_bytes(4, 'little')
    fat[-7:-4] = b'\xff\xff\xff'
    for canonical, (sector, size) in (special or {}).items():
        offset = (canonical - 5) * 7
        fat[offset:offset + 7] = sector.to_bytes(3, 'little') + size.to_bytes(4, 'little')
    executable = bytearray(EXE_SIZE)
    executable[:8] = b'PS-X EXE'
    struct.pack_into('<II', executable, 0x18, 0x80010000, 0x49800)
    executable[EMBEDDED_FAT_OFFSET:EMBEDDED_FAT_OFFSET + len(fat)] = fat
    executable[0x24880:0x24888] = b'GREENEXE'  # pre-existing renderer bytes must survive
    if mirror_error:
        executable[EMBEDDED_FAT_OFFSET + 10] ^= 1
    raw = bytearray().join(allocate._data_sector(lba, bytes(USER_DATA_SIZE), final=False)
                          for lba in range(210))

    def put(sector, data):
        for offset in range(0, len(data), USER_DATA_SIZE):
            start = (sector + offset // USER_DATA_SIZE) * RAW_SECTOR_SIZE
            chunk = bytearray(raw[start:start + RAW_SECTOR_SIZE])
            payload = data[offset:offset + USER_DATA_SIZE]
            chunk[USER_DATA_OFFSET:USER_DATA_OFFSET + len(payload)] = payload
            raw[start:start + RAW_SECTOR_SIZE] = regenerate_mode2_form1(bytes(chunk))

    def record(name, sector, size, flags=0):
        result = bytearray(33 + len(name) + (len(name) % 2 == 0))
        result[0] = len(result)
        struct.pack_into('<I', result, 2, sector)
        struct.pack_into('>I', result, 6, sector)
        struct.pack_into('<I', result, 10, size)
        struct.pack_into('>I', result, 14, size)
        result[25] = flags
        result[32] = len(name)
        result[33:33 + len(name)] = name
        return result

    boot = b'SLUS_006.69;1'
    config = b'BOOT = cdrom:\\' + boot + b'\r\n'
    root = record(b'\0', 20, USER_DATA_SIZE, 2)
    pvd = bytearray(USER_DATA_SIZE)
    pvd[:7] = b'\x01CD001\x01'
    pvd[156:156 + len(root)] = root
    put(16, pvd)
    put(20, root + record(boot, 50, EXE_SIZE) + record(b'SYSTEM.CNF;1', 42, len(config)))
    put(24, fat)
    put(40, bytes(range(122)))
    put(42, config)
    put(50, executable)
    path.write_bytes(raw)
    return bytes(executable)


class EmptyDisc2AllocationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='xgallocate_')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / 'intermediate.bin'
        self.output = self.root / 'final.bin'

    def run_allocation(self, replacements):
        return allocate.materialize_empty_disc2_resources(
            self.source, replacements, output_path=self.output,
            expected_image_sha256=digest(self.source))

    def test_appends_all_nine_resources_with_valid_fat_boot_mirror_and_sector_parity(self):
        executable = fixture(self.source)
        before = self.source.read_bytes()
        payloads = {canonical: bytes((canonical % 255,)) * (2048 + canonical % 17 + 1)
                    for canonical in range(2553, 2562)}
        report = self.run_allocation(payloads)
        image = Mode2Image(self.output)
        entries = image.read_index()
        self.assertEqual(len(entries), 4147)
        self.assertEqual(image.sector_count, 228)
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(report['input_sha256'], hashlib.sha256(before).hexdigest())
        self.assertEqual(report['output_sha256'], digest(self.output))
        self.assertEqual(report['output_bytes'], self.output.stat().st_size)
        self.assertEqual(report['allocations'][0]['sector'], 210)
        self.assertEqual(report['boot_executable']['boot_file'], 'SLUS_006.69;1')
        self.assertEqual(verify_executable_image(self.output, 2, executable)['sector'], 50)
        actual = self.output.read_bytes()
        repaired = set(report['repaired_sector_lbas'])
        self.assertEqual(len(repaired), 2)
        for lba in range(210):
            start = lba * RAW_SECTOR_SIZE
            if lba not in repaired:
                self.assertEqual(actual[start:start + RAW_SECTOR_SIZE], before[start:start + RAW_SECTOR_SIZE])
        for allocation in report['allocations']:
            entry = entries[allocation['physical_id']]
            self.assertEqual(image.extract_entry(entry), payloads[allocation['canonical_id']])
            for relative in range(allocation['sectors']):
                lba = allocation['sector'] + relative
                raw = actual[lba * RAW_SECTOR_SIZE:(lba + 1) * RAW_SECTOR_SIZE]
                self.assertEqual(regenerate_mode2_form1(raw), raw)
                expected_submode = 0x89 if relative == allocation['sectors'] - 1 else 8
                self.assertEqual(raw[16:24], bytes((0, 0, expected_submode, 0)) * 2)
        for lba in repaired:
            raw = actual[lba * RAW_SECTOR_SIZE:(lba + 1) * RAW_SECTOR_SIZE]
            self.assertEqual(regenerate_mode2_form1(raw), raw)
        # ISO PVD, root boot links, custom directory table, and EXE code survive.
        for lba in (16, 20, 40, 42):
            start = lba * RAW_SECTOR_SIZE
            self.assertEqual(actual[start:start + RAW_SECTOR_SIZE], before[start:start + RAW_SECTOR_SIZE])
        self.assertEqual(image.extract_entry(entries[17])[0x24880:0x24888], b'GREENEXE')
        self.assertEqual(list(self.root.glob('.*.allocate-*.bin')), [])

    def test_rejects_nonempty_or_half_written_xenoiso_metadata_records(self):
        for sector, size in ((0, 77344), (100, 1), (100, 0)):
            with self.subTest(sector=sector, size=size):
                fixture(self.source, special={2553: (sector, size)})
                before = digest(self.source)
                with self.assertRaisesRegex(allocate.AllocationError, 'exactly empty'):
                    self.run_allocation({2553: b'new data'})
                self.assertFalse(self.output.exists())
                self.assertEqual(digest(self.source), before)

    def test_rejects_unlisted_slots_empty_payloads_wrong_hash_and_existing_output(self):
        fixture(self.source)
        for replacements in ({2552: b'x'}, {2562: b'x'}, {True: b'x'}, {2553: b''}, {2553: bytearray(b'x')}, {}):
            with self.subTest(replacements=replacements):
                with self.assertRaises(allocate.AllocationError):
                    self.run_allocation(replacements)
                self.assertFalse(self.output.exists())
        for expected in ('0' * 64, 'not a hash'):
            with self.assertRaises(allocate.AllocationError):
                allocate.materialize_empty_disc2_resources(self.source, {2553: b'x'},
                    output_path=self.output, expected_image_sha256=expected)
        with self.assertRaisesRegex(allocate.AllocationError, 'distinct'):
            allocate.materialize_empty_disc2_resources(self.source, {2553: b'x'},
                output_path=self.source, expected_image_sha256=digest(self.source))
        self.output.write_bytes(b'existing user output')
        with self.assertRaisesRegex(allocate.AllocationError, 'must not exist'):
            self.run_allocation({2553: b'x'})
        self.assertEqual(self.output.read_bytes(), b'existing user output')

    def test_rejects_changed_fat_mirror_wrong_disc_and_invalid_existing_sector_parity(self):
        fixture(self.source, mirror_error=True)
        with self.assertRaisesRegex(ValueError, 'embedded FAT'):
            self.run_allocation({2553: b'x'})
        fixture(self.source, entries=4152)
        with self.assertRaisesRegex(allocate.AllocationError, '4147-entry'):
            self.run_allocation({2553: b'x'})
        fixture(self.source)
        physical = 2553 - 5
        lba = 24 + physical * 7 // USER_DATA_SIZE
        raw = bytearray(self.source.read_bytes())
        raw[(lba + 1) * RAW_SECTOR_SIZE - 1] ^= 1
        self.source.write_bytes(raw)
        with self.assertRaisesRegex(allocate.AllocationError, 'EDC/ECC'):
            self.run_allocation({2553: b'x'})
        self.assertFalse(self.output.exists())

    def test_verification_failure_never_publishes_and_cleans_own_temporary(self):
        fixture(self.source)
        before = digest(self.source)
        with patch.object(allocate, '_verify_preserved_prefix', side_effect=allocate.AllocationError('injected')):
            with self.assertRaisesRegex(allocate.AllocationError, 'injected'):
                self.run_allocation({2553: b'x'})
        self.assertFalse(self.output.exists())
        self.assertEqual(digest(self.source), before)
        self.assertEqual(list(self.root.glob('.*.allocate-*.bin')), [])

    def test_concurrent_destination_is_preserved_and_publication_is_exclusive(self):
        fixture(self.source)

        def race(_temporary, destination):
            Path(destination).write_bytes(b'concurrent user file')
            raise FileExistsError('destination already exists')

        with patch.object(allocate, '_publish_new', side_effect=race):
            with self.assertRaises(FileExistsError):
                self.run_allocation({2553: b'x'})
        self.assertEqual(self.output.read_bytes(), b'concurrent user file')
        self.assertEqual(list(self.root.glob('.*.allocate-*.bin')), [])

    def test_sector_addresses_are_bcd_and_refuse_overflow(self):
        raw = allocate._data_sector(210, b'x', final=True)
        self.assertEqual(raw[12:16], bytes((0, 4, 0x60, 2)))
        for lba, data in ((-1, b'x'), (449850, b'x'), (1, bytes(2049))):
            with self.assertRaises(allocate.AllocationError):
                allocate._data_sector(lba, data, final=True)


if __name__ == '__main__':
    unittest.main()
