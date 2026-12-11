"""Materialize explicitly allocated empty Disc 2 FAT slots in a new image.

Xenoiso cannot turn an empty record into a file. This final build pass appends
ordinary MODE2/Form1 data, updates the custom FAT and its boot-EXE mirror, and
publishes a distinct output only after verifying all preserved bytes. It never
writes the input image, changes ISO boot extents, or extends the FAT itself.
"""
from __future__ import annotations

from collections.abc import Mapping
import hashlib
import os
from pathlib import Path
import re
import shutil
import tempfile

from shared.tools.xgdialog_name_color import (
    EMBEDDED_FAT_OFFSET, EXE_SIZE, FAT_ENTRY_COUNTS, verify_executable_image,
)
from shared.tools.xgdisc import (
    DIRECTORY_SECTOR, DIRECTORY_TABLE_SIZE, INDEX_ENTRY_SIZE, INDEX_SECTOR,
    Mode2Image, RAW_SECTOR_SIZE, USER_DATA_OFFSET, USER_DATA_SIZE,
)
from shared.tools.xgmode2 import regenerate_mode2_form1


ALLOWED_CANONICAL_IDS = frozenset(range(2553, 2562))
COPY_CHUNK = 8 * 1024 * 1024


class AllocationError(ValueError):
    """The rebuilt image or requested allocation violates its exact contract."""


def _digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(COPY_CHUNK), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _bcd(value: int) -> int:
    return (value // 10) * 16 + value % 10


def _data_sector(lba: int, data: bytes, *, final: bool) -> bytes:
    """Construct the native ordinary-file subheader, address and sector parity."""
    frame = lba + 150
    minutes, remainder = divmod(frame, 75 * 60)
    seconds, frames = divmod(remainder, 75)
    if not 0 <= lba or minutes > 99 or len(data) > USER_DATA_SIZE:
        raise AllocationError('Appended extent exceeds a raw CD sector address')
    raw = bytearray(RAW_SECTOR_SIZE)
    raw[:12] = b'\x00' + b'\xff' * 10 + b'\x00'
    raw[12:16] = bytes((_bcd(minutes), _bcd(seconds), _bcd(frames), 2))
    subheader = bytes((0, 0, 0x89 if final else 8, 0))
    raw[16:24] = subheader * 2
    raw[USER_DATA_OFFSET:USER_DATA_OFFSET + len(data)] = data
    return regenerate_mode2_form1(bytes(raw))


def _patch_user_bytes(
    image: Mode2Image, base_sector: int, offset: int, data: bytes,
    sectors: dict[int, bytearray],
) -> None:
    with image.path.open('rb') as source:
        while data:
            relative_sector, inner = divmod(offset, USER_DATA_SIZE)
            lba = base_sector + relative_sector
            if not 0 <= lba < image.sector_count:
                raise AllocationError('FAT patch extends beyond the rebuilt image')
            if lba not in sectors:
                source.seek(lba * RAW_SECTOR_SIZE)
                raw = source.read(RAW_SECTOR_SIZE)
                if regenerate_mode2_form1(raw) != raw:
                    raise AllocationError(f'Existing FAT sector {lba} has invalid EDC/ECC')
                sectors[lba] = bytearray(raw)
            take = min(len(data), USER_DATA_SIZE - inner)
            start = USER_DATA_OFFSET + inner
            sectors[lba][start:start + take] = data[:take]
            data = data[take:]
            offset += take


def _verify_preserved_prefix(
    source: Path, candidate: Path, byte_count: int, repaired: Mapping[int, bytes],
) -> None:
    """Compare every original byte, substituting only known repaired sectors."""
    with source.open('rb') as before, candidate.open('rb') as after:
        offset = 0
        while offset < byte_count:
            take = min(COPY_CHUNK, byte_count - offset)
            expected = bytearray(before.read(take))
            actual = after.read(take)
            if len(expected) != take or len(actual) != take:
                raise AllocationError('Short read while checking preserved image bytes')
            for lba, raw in repaired.items():
                sector_start = lba * RAW_SECTOR_SIZE
                left, right = max(offset, sector_start), min(offset + take, sector_start + RAW_SECTOR_SIZE)
                if left < right:
                    expected[left - offset:right - offset] = raw[left - sector_start:right - sector_start]
            if actual != expected:
                first = next(index for index, pair in enumerate(zip(actual, expected)) if pair[0] != pair[1])
                raise AllocationError(f'Unrelated rebuilt image byte changed at {offset + first:#x}')
            offset += take


def _publish_new(temporary: Path, output: Path) -> None:
    # Windows rename is atomic and refuses an existing destination. POSIX
    # rename may replace one, so use exclusive hard-link publication there.
    if os.name == 'nt':
        os.rename(temporary, output)
    else:
        os.link(temporary, output)


def materialize_empty_disc2_resources(
    image_path: Path | str, replacements: Mapping[int, bytes], *,
    output_path: Path | str, expected_image_sha256: str,
) -> dict:
    """Append the authorized canonical slots to a separate, absent output BIN.

    The caller must exclude these slots from the preceding Xenoiso invocation:
    every selected input record must still be exactly sector=0,size=0. Existing
    files, metadata records and any slot outside 2553..2561 are rejected. A
    complete input hash and verified boot-EXE FAT mirror bind this operation to
    the caller's actual intermediate build, including any renderer patches.
    """
    source_path = Path(image_path).resolve()
    requested_output = Path(output_path)
    if requested_output.is_symlink():
        raise AllocationError('Output must be a new regular file, not a symlink')
    output = requested_output.resolve()
    if output == source_path or output.exists():
        raise AllocationError('Output must be distinct from the input and must not exist')
    if not output.parent.is_dir():
        raise AllocationError('Output parent directory must already exist')
    if not isinstance(expected_image_sha256, str) or not re.fullmatch(r'[0-9a-f]{64}', expected_image_sha256):
        raise AllocationError('A lowercase SHA-256 of the rebuilt input image is required')
    if not isinstance(replacements, Mapping) or not replacements:
        raise AllocationError('At least one explicitly allocated replacement is required')
    for canonical, payload in replacements.items():
        if type(canonical) is not int or canonical not in ALLOWED_CANONICAL_IDS:
            raise AllocationError(f'Canonical slot {canonical!r} is not authorized for allocation')
        if not isinstance(payload, bytes) or not 0 < len(payload) < 0xFF000000:
            raise AllocationError(f'Canonical slot {canonical} requires nonempty ordinary file bytes')
    image = Mode2Image(source_path)
    before_size = source_path.stat().st_size
    if _digest(source_path) != expected_image_sha256:
        raise AllocationError('Rebuilt input SHA-256 does not match the requested image')
    entries = image.read_index()
    if len(entries) != FAT_ENTRY_COUNTS[2]:
        raise AllocationError('Expected the existing 4147-entry USA Disc 2 FAT')
    exe_entry = entries[22 - 5]
    if exe_entry.kind != 'file' or exe_entry.size != EXE_SIZE:
        raise AllocationError('Canonical 22 is not the complete USA Disc 2 boot executable')
    executable = image.extract_entry(exe_entry)
    # Also verifies SYSTEM.CNF, SLUS_006.69;1, both ISO endian copies, and the
    # complete mirrored FAT before any temporary output is written.
    verify_executable_image(source_path, 2, executable)
    directory = image.read_user_data(DIRECTORY_SECTOR, DIRECTORY_TABLE_SIZE)
    allocations = []
    next_lba = image.sector_count
    sectors: dict[int, bytearray] = {}
    for canonical, payload in sorted(replacements.items()):
        physical = canonical - 5
        entry = entries[physical]
        if entry.kind != 'empty' or entry.sector != 0 or entry.size != 0:
            raise AllocationError(f'Canonical slot {canonical} is not exactly empty')
        count = (len(payload) + USER_DATA_SIZE - 1) // USER_DATA_SIZE
        _data_sector(next_lba + count - 1, b'', final=True)  # address validation
        encoded = next_lba.to_bytes(3, 'little') + len(payload).to_bytes(4, 'little')
        offset = physical * INDEX_ENTRY_SIZE
        _patch_user_bytes(image, INDEX_SECTOR, offset, encoded, sectors)
        _patch_user_bytes(image, exe_entry.sector, EMBEDDED_FAT_OFFSET + offset, encoded, sectors)
        allocations.append({'canonical_id': canonical, 'physical_id': physical,
                            'sector': next_lba, 'size': len(payload), 'sectors': count,
                            'sha256': hashlib.sha256(payload).hexdigest()})
        next_lba += count
    repaired = {lba: regenerate_mode2_form1(bytes(raw)) for lba, raw in sectors.items()}
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(prefix=f'.{output.name}.allocate-', suffix='.bin',
                                         dir=output.parent, delete=False) as target:
            temporary = Path(target.name)
            with source_path.open('rb') as original:
                shutil.copyfileobj(original, target, COPY_CHUNK)
            for lba, raw in repaired.items():
                target.seek(lba * RAW_SECTOR_SIZE)
                target.write(raw)
            target.seek(before_size)
            for allocation in allocations:
                payload = replacements[allocation['canonical_id']]
                for relative in range(allocation['sectors']):
                    chunk = payload[relative * USER_DATA_SIZE:(relative + 1) * USER_DATA_SIZE]
                    target.write(_data_sector(allocation['sector'] + relative, chunk,
                                              final=relative == allocation['sectors'] - 1))
            target.flush()
            os.fsync(target.fileno())
        rebuilt = Mode2Image(temporary)
        rebuilt_entries = rebuilt.read_index()
        if len(rebuilt_entries) != len(entries) or rebuilt.sector_count != next_lba:
            raise AllocationError('Output image/FAT size does not match appended extents')
        allocated = {row['physical_id'] for row in allocations}
        if any(old != new for old, new in zip(entries, rebuilt_entries) if old.index not in allocated):
            raise AllocationError('Unallocated FAT record changed')
        for allocation in allocations:
            entry = rebuilt_entries[allocation['physical_id']]
            if (entry.kind != 'file' or entry.sector != allocation['sector']
                    or entry.size != allocation['size']
                    or rebuilt.extract_entry(entry) != replacements[allocation['canonical_id']]):
                raise AllocationError('Appended resource differs from its requested payload')
        boot = verify_executable_image(temporary, 2, executable)
        if rebuilt.read_user_data(DIRECTORY_SECTOR, DIRECTORY_TABLE_SIZE) != directory:
            raise AllocationError('Native directory table changed')
        _verify_preserved_prefix(source_path, temporary, before_size, repaired)
        after_hash = _digest(temporary)
        if _digest(source_path) != expected_image_sha256:
            raise AllocationError('Input image changed during allocation; refusing publication')
        report = {'format': 'xenogears-empty-disc2-allocation-v1', 'disc': 2,
                  'input_image': str(source_path), 'output_image': str(output),
                  'input_sha256': expected_image_sha256, 'output_sha256': after_hash,
                  'input_bytes': before_size, 'output_bytes': next_lba * RAW_SECTOR_SIZE,
                  'input_sectors': image.sector_count, 'output_sectors': next_lba,
                  'allocations': allocations, 'repaired_sector_lbas': sorted(repaired),
                  'preserved_original_bytes': before_size - len(repaired) * RAW_SECTOR_SIZE,
                  'boot_executable': boot, 'native_directory_preserved': True,
                  'runtime_status': 'not_playtested'}
        # Same-directory publication is atomic and exclusive on both OSes.
        _publish_new(temporary, output)
        return report
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
