"""Apply reviewed wording after V240's frozen construction and layout passes.

Only authored dialogue blocks named in the revision ledger may change. Native
dialogue, including field 622's original story blocks 0--21, is excluded. No
script, actor, camera, door, battle, inventory or progression data is changed.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from types import MappingProxyType

from modules.soylent_system import base, build as campaign
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue
from shared.tools.xgscript import AtelScript


REVISION_PATH = Path(__file__).resolve().parents[1] / "content" / "soylent_dialogue_revision.json"
FORMAT = "xenogears-soylent-canonical-dialogue-v1"
PROTECTED_NATIVE_IDS = MappingProxyType({622: frozenset(range(22))})


class CanonicalDialogueError(base.SurfaceSoylentBuildError):
    """The reviewed authored-text target or its native layout has changed."""


def _text_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _logic_controls(text: str) -> tuple[str, ...]:
    """Page breaks may reflow prose; command, name and timing tokens may not."""
    return tuple(token for token in re.findall(r"<[^>]+>", text) if token != "<New>")


def _load_revision() -> dict:
    document = json.loads(REVISION_PATH.read_text(encoding="utf-8"))
    if document.get("format") != FORMAT:
        raise CanonicalDialogueError("Unrecognized Soylent dialogue revision format")
    for field, changes in document["fields"].items():
        scene = int(field)
        ids = set()
        for item in changes:
            block_id = item["id"]
            if block_id in ids or block_id in PROTECTED_NATIVE_IDS.get(scene, ()):
                raise CanonicalDialogueError(f"Field {scene} revision targets duplicate/protected dialogue {block_id}")
            ids.add(block_id)
            if _text_sha(item["expected_text"]) != item["expected_text_sha256"]:
                raise CanonicalDialogueError(f"Field {scene} dialogue {block_id} baseline hash disagrees")
            if item["text"] == item["expected_text"]:
                raise CanonicalDialogueError(f"Field {scene} dialogue {block_id} is an empty revision")
            if _logic_controls(item["text"]) != _logic_controls(item["expected_text"]):
                raise CanonicalDialogueError(f"Field {scene} dialogue {block_id} changes a non-layout control")
            # This pass deliberately leaves every native choice menu intact.
            if "<Opcode:01:" in item["expected_text"]:
                raise CanonicalDialogueError(f"Field {scene} dialogue {block_id} is a choice menu")
            block = parse_dialogue(encode_dialogue((DialogueBlockSpec(
                0, item["width"], item["height"], item["text"],
            ),))).blocks[0]
            issues = campaign._campaign_dialogue_layout_issues(block)
            if issues:
                raise CanonicalDialogueError(f"Field {scene} dialogue {block_id} exceeds its native grid: {issues}")
    return document


REVISION = _load_revision()
CHANGES = MappingProxyType({int(field): tuple(items) for field, items in REVISION["fields"].items()})


def revise_dialogue(scene: int, dialogue: bytes) -> bytes:
    """Guard exact V240 targets, preserve every other block and all dimensions."""
    changes = CHANGES.get(scene)
    if not changes:
        return dialogue
    parsed = parse_dialogue(dialogue)
    replacements = {}
    seen_old = seen_new = False
    for item in changes:
        block_id = item["id"]
        if block_id >= len(parsed.blocks):
            raise CanonicalDialogueError(f"Field {scene} dialogue {block_id} is missing")
        block = parsed.blocks[block_id]
        if (block.width, block.height) != (item["width"], item["height"]):
            raise CanonicalDialogueError(f"Field {scene} dialogue {block_id} dimensions changed")
        if _text_sha(block.text) == item["expected_text_sha256"] and block.text == item["expected_text"]:
            seen_old = True
        elif block.text == item["text"]:
            seen_new = True
        else:
            raise CanonicalDialogueError(f"Field {scene} dialogue {block_id} differs from the reviewed baseline")
        replacements[block_id] = item["text"]
    if seen_old and seen_new:
        raise CanonicalDialogueError(f"Field {scene} has a partially applied dialogue revision")
    if seen_new:
        return dialogue
    rebuilt = encode_dialogue(tuple(DialogueBlockSpec(
        block.block_id, block.width, block.height,
        replacements.get(block.block_id, block.text),
    ) for block in parsed.blocks))
    revised = parse_dialogue(rebuilt)
    if len(revised.blocks) != len(parsed.blocks):
        raise CanonicalDialogueError(f"Field {scene} dialogue count changed")
    for old, new in zip(parsed.blocks, revised.blocks, strict=True):
        if (old.width, old.height) != (new.width, new.height):
            raise CanonicalDialogueError(f"Field {scene} dialogue {old.block_id} dimensions changed on encoding")
        if old.block_id not in replacements and old.payload != new.payload:
            raise CanonicalDialogueError(f"Field {scene} unowned dialogue {old.block_id} changed")
    return rebuilt


def prepare_canonical_dialogue(prepared):
    """Accept either current field dataclass, changing only component seven."""
    if not isinstance(prepared, (base.PreparedField, base.PreparedDonorField)):
        raise TypeError("Expected a canonical Soylent prepared field or donor")
    scene = prepared.spec.identity.scene if isinstance(prepared, base.PreparedField) else prepared.identity.scene
    dialogue = revise_dialogue(scene, prepared.components[7])
    if dialogue == prepared.components[7]:
        return prepared
    rebuild = campaign._rebuild_field if isinstance(prepared, base.PreparedField) else campaign._rebuild_donor
    result = rebuild(prepared, editor=AtelScript(prepared.components[base.SCRIPT_INDEX]),
                     dialogue=dialogue, role_suffix="reviewed canonical dialogue tone and guidance")
    # Repacking can change compressed offsets, never the script/scene payloads.
    for index, (old, new) in enumerate(zip(prepared.components, result.components, strict=True)):
        if index != 7 and old != new:
            raise CanonicalDialogueError(f"Field {scene} non-dialogue component {index} changed")
    return result


def resolve_text(scene: int, original_text: str) -> str:
    """Resolve a pre-polish metadata constant to the final installed wording."""
    for item in CHANGES.get(scene, ()):
        if original_text == item["expected_text"] or original_text == item["text"]:
            return item["text"]
    return original_text


def dialogue_id_for_text(scene: int, blocks, original_text: str) -> int:
    """Resolve metadata both before and after the final pass, without guessing."""
    target = resolve_text(scene, original_text)
    matches = [block.block_id for block in blocks if block.text in (original_text, target)]
    if len(matches) != 1:
        raise CanonicalDialogueError(f"Field {scene} metadata text has {len(matches)} installed matches")
    return matches[0]


def installed_text(scene: int, blocks, original_text: str) -> str:
    """Return the actual block words for metadata on either supported stage."""
    return blocks[dialogue_id_for_text(scene, blocks, original_text)].text


def revision_metadata() -> dict:
    return {
        "format": FORMAT, "basis": REVISION["basis"],
        "field_count": len(CHANGES), "block_count": sum(map(len, CHANGES.values())),
        "fields": {str(scene): [item["id"] for item in changes] for scene, changes in CHANGES.items()},
        "native_dialogue_changed": False, "scripts_or_progression_changed": False,
        "menus_and_non_layout_controls_changed": False,
    }
