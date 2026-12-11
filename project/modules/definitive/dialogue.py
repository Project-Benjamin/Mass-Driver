"""Lossless retail field inventory and opt-in colored speaker rows.

This module preserves retail payloads, including unreachable padding after
Close. It never infers a name from capitalisation or rewrites prose/layout.
The green renderer supports verified standalone labels on individual pages;
the legacy yellow option retains its original single-page restrictions.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import struct
from typing import Mapping

from shared.tools.xgdialog import (
    CHARACTER_NAMES, DialogueBlock, DialogueFormatError, MAX_DIALOGUE_SIZE,
    decode_text, encode_text_unchecked,
)
from shared.tools.xgdisc import (
    FIELD_DIRECTORY, FIRST_FIELD_LOCAL_FILE, DiscFormatError, Mode2Image,
    directory_file_fat_index,
)
from shared.tools.xgfield import (
    FieldFormatError, build_field_preserving, parse_field,
)
from shared.tools.xgdialog_name_color import (
    MARKER_BYTES, MARKER_TOKEN, ORDINARY_TOKEN,
)


# Exact labels are deliberately a cast allowlist, not an all-caps heuristic.
# This list establishes identity only when the complete first row is a name.
SPEAKER_LABELS = frozenset({
    *(f"<{name}>" for index, name in CHARACTER_NAMES.items() if index < 11),
    "Fei", "Elly", "Citan", "Bart", "Billy", "Rico", "Emeralda", "Chu-Chu",
    "Maria", "Hammer", "Ramsus", "Miang", "Krelian", "Grahf", "Id", "Lacan",
    "Sophia", "Karen", "Khan", "Wiseman", "Jessie", "Sigurd", "Margie",
    "Maison", "Hammer", "Dan", "Alice", "Timothy", "Yui", "Midori", "Lee",
    "Balthasar", "Taura", "Melchior", "Gaspar", "Nikolai", "Chu-Chu",
    "Dominia", "Tolone", "Seraphita", "Kelvena", "Shakhan", "Stein", "Ziko",
    "Primera", "Franz", "Big Joe", "Doc", "Emperor", "Cain", "Hammer",
    # Explicit labels observed in the configured USA retail dialogue inventory.
    "BP-Exchanger Girl", "Captain", "Receptionist", "Informationist", "Doctor",
    "Zephyr", "Sigmund", "Hans", "Gramps", "Mysterious Woman", "Bluecrystal",
    "Associate", "Imperial City Guard", "Renk", "Ol' man Bal", "Vance", "Stone",
    "Guard", "Stratski", "Soldier", "Vanderkaum", "Subordinate", "Erich",
    "Helmholz", "Rue", "Maitreya", "Battler", "Suzarn", "Shopkeep Johnny",
    "Kim", "Roni", "Emperor Cain", "Rene", "Kanna", "Mystery Girl",
    "Shevat Emissary", "Mysterious old man", "Lance", "Bishop Stone",
    "Imperial Guard", "Shevat Agent", "Informer",
    "<Perso1>", "<Perso2>", "<Perso3>",
})
_LEADING_DELAY = re.compile(r"^(?:<Delay:\d{1,3}>)*")
_TOKEN = re.compile(r"<[^<>]*>")
# Additional explicit labels reviewed against both USA retail field inventories.
# These are labels already printed by the game, including its spelling variants;
# this pass never adds a missing label or reveals an unidentified character.
GREEN_SPEAKER_LABELS = SPEAKER_LABELS | frozenset({
    "'Hammer - the Supplier'", "A man called 'Champ'", "Agnes", "Alice's Aunt",
    "Alice's Uncle", "Amazon Soldier", "Amazoness", "Anna", "Army Cook",
    "Barkeep", "Bartholomew", "Battler Soldier", "Beastoid man", "Broyer",
    "Champ", "Chief Lee", "Chu-chu", "Committee Member Rue", "Diana", "Elder",
    "Elements in unison", "Elly's father Erich", "Elly's mother Medena",
    "Emerald", "Engineer", "Etone", "Executioner", "Falkon", "First Mate",
    "Former Imperial City Guard", "Gate Keeper", "Girl", "Good children",
    "Heinrich", "Jesiah", "Latina", "Leonardo", "Maid", "Man In Black",
    "Masion", "Masked Woman", "Medena", "Mysterious Gear", "Mysterious Voice",
    "Mystery Man", "Mystery woman", "Operator", "Pontiff", "Rattan",
    "Repair Bot", "Rico's Henchman", "Samson", "Self-repairing Robot", "Sigrud",
    "Sister Agnes", "Supervisor", "The lady-doctor Diana", "Timothy's Father",
    "Tool Guy", "Uncle Stone", "Vargas", "Verlaine", "Weapon Lady",
    "Woman called Ms. Cohen", "Woman's subordinate?", "chuchu",
    # Exact labels printed by the native battle-event dialogue archive 3088.
    "Pirate", "Achtzehn", "Spectators", "Referee", "Bart's Officer",
    # Literal speaker headers reviewed in the native scale and campaign scenes.
    "A-ton Weight Scale", "Patient", "Physician", "Solaris Guard",
    "LAUNCH DIRECTOR", "SYSTEMS OFFICER", "MIANG",
})
_LEADING_PRESENTATION = re.compile(
    r"^(?:<Delay:\d{1,3}>|<Opcode:(?:01|0E):[0-9A-F]{2}>)*")
_TERMINAL = re.compile(r"<Close>|<Opcode:02:[0-9A-F]{2}>")


@dataclass(frozen=True)
class SpeakerDecision:
    status: str
    speaker: str | None = None
    first_row: str = ""
    page_statuses: tuple[str, ...] = ()
    marked_pages: tuple[int, ...] = ()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def retail_blocks(data: bytes) -> tuple[DialogueBlock, ...]:
    """Read the native directory, preserving every byte between its offsets.

    Unlike the authored-text validator, this allows unreachable data following
    Close, which occurs on retail discs. Structural offsets remain strict.
    """
    if len(data) < 8 or len(data) > MAX_DIALOGUE_SIZE:
        raise DialogueFormatError("Retail dialogue size is outside 8..65535")
    count = struct.unpack_from("<I", data)[0] + 1
    header_size = 4 + count * 4
    if header_size >= len(data):
        raise DialogueFormatError("Retail dialogue directory exceeds component")
    offsets = struct.unpack_from(f"<{count}H", data, 4)
    if offsets[0] != header_size or list(offsets) != sorted(offsets):
        raise DialogueFormatError("Retail dialogue offsets are not a monotonic directory")
    if offsets[-1] >= len(data):
        raise DialogueFormatError("Retail dialogue offset exceeds component")
    result = []
    dimensions = 4 + count * 2
    unique_offsets = sorted(set(offsets))
    ends = dict(zip(unique_offsets, unique_offsets[1:] + [len(data)]))
    for index, start in enumerate(offsets):
        end = ends[start]
        payload = data[start:end]
        text = decode_text(payload)
        if encode_text_unchecked(text) != payload:
            raise DialogueFormatError(f"Retail block {index} does not round-trip")
        width, height = data[dimensions + index * 2:dimensions + index * 2 + 2]
        result.append(DialogueBlock(index, width, height, start, payload, text))
    return tuple(result)


def speaker_decision(block: DialogueBlock, *, name_color: str = "yellow") -> SpeakerDecision:
    """Classify a row without touching names in prose, menus, or later pages."""
    if name_color == "green":
        return _green_plan(block)[0]
    if name_color != "yellow":
        raise ValueError("Expected name_color 'yellow' or 'green'")
    if "<Close>" not in block.text:
        return SpeakerDecision("terminal_control_review", first_row=block.text.split("\n")[0])
    live = block.text.split("<Close>", 1)[0]
    marked = live.startswith(MARKER_TOKEN)
    if marked:
        live = live[len(MARKER_TOKEN):]
    prefix = _LEADING_DELAY.match(live).end()
    head, separator, _body = live[prefix:].partition("\n")
    row = head.strip()
    if "<Opcode:01:" in live or "<Byte:05>" in live:
        return SpeakerDecision("choice", first_row=row)
    if "<New>" in live:
        return SpeakerDecision("multipage_review", first_row=row)
    if "<Opcode:0B:" in live or MARKER_TOKEN in live:
        return SpeakerDecision("existing_control_review", first_row=row)
    if not separator or row not in SPEAKER_LABELS:
        return SpeakerDecision("unidentified", first_row=row)
    # A native renamed party member occupies up to nine displayed characters.
    # This matters only for detecting a wrapped label: no dimensions change.
    label = _TOKEN.sub(lambda match: "X" * 9, row)
    if 2 * (len(label) + len(head) - len(head.lstrip())) > (block.width | 1):
        return SpeakerDecision("name_width_review", row, row)
    return SpeakerDecision("already_marked" if marked else "eligible", row, row)


def _green_plan(block: DialogueBlock) -> tuple[SpeakerDecision, bytes]:
    """Insert page markers without changing native page, speed or close controls.

    Native New optionally consumes one immediately following newline. Keep that
    newline before the inserted marker, so the original byte is still consumed.
    The FD marker makes unnamed continuation pages ordinary, even if they follow
    a named page. Native scrolling is independently guarded by the green helper.
    """
    terminal = _TERMINAL.search(block.text)
    if terminal is None:
        return SpeakerDecision("terminal_control_review", first_row=block.text.split("\n")[0]), block.payload
    live, tail = block.text[:terminal.start()], block.text[terminal.start():]
    pages = live.split("<New>")
    records = []
    for index, original in enumerate(pages):
        consumed = "\n" if index and original.startswith("\n") else ""
        page = original[len(consumed):]
        existing = ""
        for marker in (MARKER_TOKEN, ORDINARY_TOKEN):
            if page.startswith(marker):
                existing, page = marker, page[len(marker):]
                break
        # Native escape-0B has variable consumption. Never reinterpret an
        # existing control outside our exact, page-leading marker convention.
        if "<Opcode:0B:" in page:
            return SpeakerDecision("existing_control_review"), block.payload
        prefix = _LEADING_PRESENTATION.match(page).end()
        head, separator, _body = page[prefix:].partition("\n")
        row = head.strip()
        status = "unidentified"
        if separator and row in GREEN_SPEAKER_LABELS:
            label = _TOKEN.sub(lambda match: "X" * 9, row)
            status = ("name_width_review" if
                      2 * (len(label) + len(head) - len(head.lstrip())) > (block.width | 1)
                      else "eligible")
        elif any(row.startswith(label + ':') or row.startswith(label + ' "')
                 for label in GREEN_SPEAKER_LABELS):
            status = "inline_name_review"
        records.append((consumed, page, existing, row, status))
    named = tuple(index for index, row in enumerate(records) if row[4] == "eligible")
    statuses = tuple(row[4] for row in records)
    if not named:
        status = next((candidate for candidate in ("name_width_review", "inline_name_review")
                       if candidate in statuses), "unidentified")
        return SpeakerDecision(status, first_row=records[0][3], page_statuses=statuses), block.payload
    replacement = "<New>".join(
        consumed + (MARKER_TOKEN if status == "eligible" else ORDINARY_TOKEN) + page
        for consumed, page, _existing, _row, status in records) + tail
    payload = encode_text_unchecked(replacement)
    return SpeakerDecision("already_marked" if payload == block.payload else "eligible",
                           records[named[0]][3], records[0][3], statuses, named), payload


def mark_dialogue(
    data: bytes, *, enabled: bool = True, name_color: str = "yellow",
) -> tuple[bytes, dict]:
    """Add markers only; preserve original dimensions, IDs and all payload bytes."""
    blocks = retail_blocks(data)
    decisions = [speaker_decision(block, name_color=name_color) for block in blocks]
    replacements = {
        block.block_id: (_green_plan(block)[1] if name_color == "green"
                         else MARKER_BYTES + block.payload)
        for block, decision in zip(blocks, decisions) if decision.status == "eligible"}
    groups = {}
    for block in blocks:
        groups.setdefault(block.offset, []).append(block.block_id)
    for indices in groups.values():
        if (any(decisions[index].status != "eligible" for index in indices)
                or len({replacements[index] for index in indices if index in replacements}) > 1):
            for index in indices:
                if decisions[index].status == "eligible":
                    decisions[index] = SpeakerDecision("alias_review", decisions[index].speaker,
                                                       decisions[index].first_row)
    changed = [block.block_id for block, decision in zip(blocks, decisions)
               if enabled and decision.status == "eligible"]
    audit = {"blocks": len(blocks), "status_counts": dict(Counter(
        decision.status for decision in decisions)), "marked_block_ids": changed,
        "source_sha256": sha256(data)}
    if name_color == "green":
        audit["page_status_counts"] = dict(Counter(
            status for decision in decisions for status in decision.page_statuses))
        audit["named_pages"] = sum(len(decision.marked_pages) for decision in decisions)
    if not changed:
        audit["result_sha256"] = audit["source_sha256"]
        return data, audit
    changed_offsets = {blocks[index].offset for index in changed}
    by_offset = {block.offset: block for block in blocks}
    size = len(data) + sum(len(replacements[by_offset[offset].block_id]) -
                           len(by_offset[offset].payload) for offset in changed_offsets)
    if size > MAX_DIALOGUE_SIZE:
        raise DialogueFormatError(f"Colored names would exceed u16 dialogue size: {size}")
    count = len(blocks)
    result = bytearray(data[:4 + count * 4])
    selected = set(changed)
    relocated = {}
    for block in blocks:
        if block.offset not in relocated:
            relocated[block.offset] = len(result)
            if block.offset in changed_offsets:
                result.extend(replacements[block.block_id])
            else:
                result.extend(block.payload)
        struct.pack_into("<H", result, 4 + block.block_id * 2, relocated[block.offset])
    output = bytes(result)
    for before, after in zip(blocks, retail_blocks(output)):
        expected = replacements[before.block_id] if before.block_id in selected else before.payload
        if after.payload != expected or (before.width, before.height) != (after.width, after.height):
            raise DialogueFormatError("Colored-name rebuild changed existing content")
    audit["result_sha256"] = sha256(output)
    return output, audit


def field_entries(image: Mode2Image):
    """Resolve all complete field pairs using the disc's own directory table."""
    entries = image.read_index()
    directories = image.read_directories()
    start = directories[FIELD_DIRECTORY].first_file
    base = directory_file_fat_index(start, FIRST_FIELD_LOCAL_FILE)
    next_directory = min((item.first_file for item in directories if item.first_file > start),
                         default=len(entries))
    stop = next_directory - 1
    if stop <= base or stop > len(entries):
        raise DiscFormatError("Invalid field-directory extent")
    # Some retail tables have a final unpaired empty pad entry before directory
    # 16. Never treat the next directory's first record as field graphics.
    if (stop - base) % 2 and entries[stop - 1].kind != "empty":
        raise DiscFormatError("Field directory has an unpaired nonempty record")
    result = []
    for scene, index in enumerate(range(base, stop - 1, 2)):
        if entries[index].kind == "metadata":
            break  # Retail scene 768 starts the next archive resource group.
        result.append((scene, entries[index]))
    return result


def patch_disc_dialogue(
    image_path: Path | str, disc: int, *, green_names: bool = False, yellow_names: bool = False,
    replacements: Mapping[int, bytes] | None = None, include_text: bool = False,
) -> tuple[dict[int, bytes], dict]:
    """Return canonical replacements and complete field audit without writing.

    Replacements supplied by a translation pass are used instead of donor
    bundles and carried forward, so optional presentation composes with text.
    The caller installs the shared executable renderer when enabling markers.
    """
    if disc not in (1, 2):
        raise ValueError("Expected disc 1 or 2")
    if green_names and yellow_names:
        raise ValueError("Green and yellow names cannot both be enabled")
    name_color = "green" if green_names else "yellow"
    image = Mode2Image(image_path)
    output = dict(replacements or {})
    fields = []
    statuses = Counter()
    block_statuses = Counter()
    page_statuses = Counter()
    named_pages = 0
    for scene, entry in field_entries(image):
        canonical = entry.index + (5 if disc == 2 else 0)
        record = {"field": scene, "canonical_id": canonical, "physical_id": entry.index}
        if entry.kind != "file" and canonical not in output:
            record["status"] = entry.kind
        else:
            source = output.get(canonical)
            if source is None:
                source = image.extract_entry(entry)
            record["bundle_sha256"] = sha256(source)
            try:
                if source == b"It's CDMAKE Dummy !\r\n\r\n ":
                    record["status"] = "disc_placeholder"
                    statuses.update([record["status"]])
                    fields.append(record)
                    continue
                parsed = parse_field(source)
                component = parsed.parts[7].data
                if not component or component[:4] == bytes.fromhex("ff ff 00 00"):
                    record["status"] = "no_dialogue"
                else:
                    result, details = mark_dialogue(component, enabled=green_names or yellow_names,
                                                   name_color=name_color)
                    record.update(details)
                    block_statuses.update(details["status_counts"])
                    page_statuses.update(details.get("page_status_counts", {}))
                    named_pages += details.get("named_pages", 0)
                    record["status"] = "changed" if result != component else "audited"
                    if include_text:
                        record["dialogue"] = [
                            {"block_id": block.block_id, "width": block.width,
                             "height": block.height, "text": block.text,
                             "payload_sha256": sha256(block.payload),
                             "speaker_status": speaker_decision(block, name_color=name_color).status,
                             "speaker_pages": list(speaker_decision(
                                 block, name_color=name_color).marked_pages)}
                            for block in retail_blocks(component)]
                    if result != component:
                        parts = [part.data for part in parsed.parts]
                        parts[7] = result
                        output[canonical] = build_field_preserving(
                            source, parts, {7}, compact_changed=True)
                        record["result_bundle_sha256"] = sha256(output[canonical])
            except (FieldFormatError, DialogueFormatError) as exc:
                record["status"] = "review_required"
                record["error"] = str(exc)
        statuses.update([record["status"]])
        fields.append(record)
    audit = {"format": "xenogears-definitive-dialogue-audit-v1", "disc": disc,
             "image": str(image.path), "green_names": green_names, "yellow_names": yellow_names,
             "name_color": name_color if green_names or yellow_names else None,
             "field_slots": len(fields), "field_status_counts": dict(statuses),
             "block_status_counts": dict(block_statuses), "fields": fields,
             "page_status_counts": dict(page_statuses), "named_pages": named_pages,
             "coverage_note": "Existing standalone field speaker labels only; green supports "
                              "individual pages and scrolling. Inline labels, unlabelled dialogue, "
                              "menus, battle text and movie subtitles are not rewritten.",
             "runtime_status": "not_playtested"}
    return output, audit


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--disc", type=int, choices=(1, 2), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--include-text", action="store_true")
    colors = parser.add_mutually_exclusive_group()
    colors.add_argument("--green-names", action="store_true")
    colors.add_argument("--yellow-names", action="store_true")
    args = parser.parse_args(argv)
    _, audit = patch_disc_dialogue(args.image, args.disc, green_names=args.green_names,
                                 yellow_names=args.yellow_names, include_text=args.include_text)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in audit.items() if key != "fields"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
