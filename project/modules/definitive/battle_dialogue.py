"""Green speaker rows in the native two-disc battle-event dialogue archive.

Native battleEventEntry loads event script/string pairs from directory 0x20,
local file 2 (canonical 3088). Odd members use the same indexed dialogue and
kernel renderer as fields. Only their page-leading presentation markers and
string/archive offsets change; scripts, prose, controls and dimensions stay.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping
import hashlib

from modules.definitive.dialogue import mark_dialogue
from modules.definitive.item_spell_audit import archive_members, decode_member
from modules.definitive.mass_driver_campaign import _repack_archive
from shared.tools.xgfield import compress_lzss_retail


CANONICAL_ID = 3088
ARCHIVE_SHA256 = 'cffb36a5065025cd16d810a1c6dbfb058ef8162fd9e1d1ac69610a85c344e6ad'
MEMBER_COUNT = 96
EMPTY_MEMBER_IDS = frozenset({47, 51, 61, 63, 65, 91, 93})
EMPTY_DIALOGUE = bytes.fromhex('ffff000000000000')


class BattleDialogueError(ValueError):
    pass


def patch_battle_dialogue(
    read_canonical: Callable[[int], bytes], replacements: Mapping[int, bytes] | None = None,
) -> tuple[dict[int, bytes], dict]:
    """Compose green names with exact retail battle data on either USA disc.

    The legacy yellow option never calls this helper. Unknown existing edits
    to archive 3088 are rejected; an exact already-produced result is accepted.
    Existing replacements for every other resource are carried through intact.
    """
    source = read_canonical(CANONICAL_ID)
    if hashlib.sha256(source).hexdigest() != ARCHIVE_SHA256:
        raise BattleDialogueError('Exact clean USA battle-event archive 3088 is required')
    originals = archive_members(source, MEMBER_COUNT)
    members = list(originals)
    records = []
    block_statuses = Counter()
    page_statuses = Counter()
    for member in range(1, MEMBER_COUNT, 2):
        decoded = decode_member(originals[member])
        record = {'event': member // 2, 'dialogue_member': member,
                  'source_decoded_sha256': hashlib.sha256(decoded).hexdigest()}
        if member in EMPTY_MEMBER_IDS:
            if decoded != EMPTY_DIALOGUE:
                raise BattleDialogueError(f'Known empty battle dialogue {member} changed')
            record['status'] = 'empty_placeholder_preserved'
        else:
            changed, details = mark_dialogue(decoded, name_color='green')
            record.update(details)
            block_statuses.update(details['status_counts'])
            page_statuses.update(details['page_status_counts'])
            record['status'] = 'changed' if changed != decoded else 'audited'
            if changed != decoded:
                packed = compress_lzss_retail(changed)
                round_trip = decode_member(packed)
                if (round_trip[:len(changed)] != changed
                        or not 0 <= len(round_trip) - len(changed) <= 7
                        or any(round_trip[len(changed):])):
                    raise BattleDialogueError('Battle dialogue failed native LZSS round trip')
                members[member] = packed
                record['allocation_padding_added'] = len(round_trip) - len(changed)
        records.append(record)
    patched = _repack_archive(source, members)
    verified = archive_members(patched, MEMBER_COUNT)
    selected = {row['dialogue_member'] for row in records if row['status'] == 'changed'}
    for member in range(MEMBER_COUNT):
        if member not in selected and verified[member] != originals[member]:
            raise BattleDialogueError(f'Unselected battle archive member {member} changed')
    result = dict(replacements or {})
    if CANONICAL_ID in result and result[CANONICAL_ID] not in (source, patched):
        raise BattleDialogueError('Unknown preceding battle-event archive replacement')
    result[CANONICAL_ID] = patched
    return result, {
        'format': 'xenogears-battle-green-names-v1', 'canonical_id': CANONICAL_ID,
        'native_directory': '0x20', 'native_local_file': 2,
        'source_sha256': ARCHIVE_SHA256, 'patched_sha256': hashlib.sha256(patched).hexdigest(),
        'events': MEMBER_COUNT // 2, 'blocks': sum(row.get('blocks', 0) for row in records),
        'named_pages': sum(row.get('named_pages', 0) for row in records),
        'changed_dialogue_members': sorted(selected),
        'empty_dialogue_members_preserved': sorted(EMPTY_MEMBER_IDS),
        'block_status_counts': dict(block_statuses), 'page_status_counts': dict(page_statuses),
        'scripts_and_unselected_members_byte_exact': True,
        'uses_existing_kernel_green_renderer': True, 'battle_overlay_38_unchanged': True,
        'text_controls_dimensions_and_event_ids_preserved': True,
        'legacy_yellow_behavior_unchanged': True,
        'scope': 'Existing standalone speaker labels in native battle-event dialogue; no guessed labels, menus or narration colored',
        'runtime_status': 'not_playtested', 'members': records,
    }
