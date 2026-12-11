#!/usr/bin/env python3
"""Build an isolated Mass Driver Guardian enemy resource set.

The retail mechanical ``Pedestal`` enemy is a suitable visual and behavioral
base for the Mass Driver security boss, but its normal resource set ``0x41``
is also used by Disc 2 world-map encounters.  Replacing that set directly
would rename and strengthen every retail Pedestal.

Disc 2 does not reference enemy set ``0x10`` from any field or world-map
formation.  This module therefore clones the checked Pedestal stats/AI and
model resources into set ``0x10`` (canonicals 2650/2651), then changes enemy
record 0's name and current/maximum Gear HP and installs the Guardian battle
script.  Both sources and both outputs are SHA-256 locked so the dungeon
builder cannot silently transform an incompatible translation or model
revision.

Guardian battle script (format: ``docs/research/xenogears-enemy-ai-format.md``)
keeps the retail Pedestal attacks and adds two mechanics:

* Self-repair.  At the start of each Guardian turn it compares its Gear HP
  with the value it recorded at the end of its previous turn.  If the party
  dealt ``REPAIR_THRESHOLD`` damage or less in between, it restores
  ``REPAIR_AMOUNT`` (capped at maximum HP).  Only ``REPAIR_CHARGES`` repairs
  are available, so a low-damage party is slowed down, never locked out.
* Rail countdown.  Every ``BARRAGE_TURN`` turns it fires a four-attack
  barrage.  On the turn before, it holds still (the retail idle command)
  as a visible warning.

The script replaces the space of the seven unused Pedestal-set AI blocks
(set ``0x10`` places only definition 0); their AI offsets are pointed at the
Guardian block.  The file size and the trailing name table do not move.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import struct

from shared.tools.xgbattleai import (
    build_block,
    encode,
    encode_imm,
    parse_stats_file,
    validate_block,
)


PEDESTAL_STATS_CANONICAL_ID = 2748
PEDESTAL_MODEL_CANONICAL_ID = 2749
GUARDIAN_STATS_CANONICAL_ID = 2650
GUARDIAN_MODEL_CANONICAL_ID = 2651
GUARDIAN_RESOURCE_SET_ID = 0x10

PEDESTAL_STATS_SIZE = 4367
PEDESTAL_MODEL_SIZE = 197900
PEDESTAL_STATS_SHA256 = (
    "88f1d4c08bdbdc0355013fb818e375c1fb4c4c632b04bbaac2b968d1be0136d4"
)
PEDESTAL_MODEL_SHA256 = (
    "64dcb01ee940438a8b31657d4805f7679e61da3000b937502646cc743069f1d6"
)

GUARDIAN_STATS_SHA256 = (
    "1bb8d2b7d98fe44498cc34d9c1c5242f16f4d25e16c582daf5a2e58533346b8a"
)
# The model/animation payload is an exact clone; only its destination changes.
GUARDIAN_MODEL_SHA256 = PEDESTAL_MODEL_SHA256

PEDESTAL_HP = 12000
GUARDIAN_HP = 36000
GEAR_CURRENT_HP_OFFSET = 0x136
GEAR_MAXIMUM_HP_OFFSET = 0x13A
ENEMY_NAME_OFFSET = 0x10A2

# Xenogears' single-byte dialogue glyph encoding, without a terminator.
PEDESTAL_NAME = bytes((0x2F, 0x41, 0x40, 0x41, 0x4F, 0x50, 0x3D, 0x48))
GUARDIAN_NAME = bytes((0x26, 0x51, 0x3D, 0x4E, 0x40, 0x45, 0x3D, 0x4A))

# Retail AI layout of the Pedestal set: eight per-definition block offsets at
# 0x00, blocks packed from 0xBB2, then the name table at 0xF9E.
AI_OFFSET_TABLE_OFFSET = 0x00
PEDESTAL_AI_OFFSETS = (
    0x0BB2, 0x0C9A, 0x0D5A, 0x0DFA, 0x0E4E, 0x0EA2, 0x0EF6, 0x0F4A,
)
AI_REGION_START = 0x0BB2
AI_REGION_END = 0x0F9E
NAME_TABLE_POINTER_OFFSET = 0x30

# Battle mechanics.  L-variable constants are stored as imm << 4, so the HP
# values below must be multiples of 16.
REPAIR_THRESHOLD = 4000
REPAIR_AMOUNT = 3200
REPAIR_CHARGES = 4
CHARGE_TURN = 4
BARRAGE_TURN = 5

# Retail Pedestal attacks: (ability id, motion sequence) as its script queues
# them.  Retail uses the first twice per turn, or the second once.
PEDESTAL_ATTACK = (0x33, 0x21)
PEDESTAL_HEAVY_ATTACK = (0x35, 0x20)


class GuardianResourceError(ValueError):
    """Raised when a Guardian source or deterministic output is not audited."""


@dataclass(frozen=True)
class CanonicalResourcePayload:
    """One checked byte payload and the canonical Disc 2 ID it must replace."""

    canonical_id: int
    source_canonical_id: int
    data: bytes
    sha256: str


@dataclass(frozen=True)
class IsolatedGuardianResources:
    """The stats/model pair for isolated enemy resource set ``0x10``."""

    stats: CanonicalResourcePayload
    model: CanonicalResourcePayload

    def canonical_payloads(self) -> tuple[tuple[int, bytes], ...]:
        """Return replacement-friendly ``(canonical_id, data)`` pairs."""

        return (
            (self.stats.canonical_id, self.stats.data),
            (self.model.canonical_id, self.model.data),
        )


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _check_source(
    data: bytes,
    *,
    label: str,
    expected_size: int,
    expected_sha256: str,
) -> None:
    if len(data) != expected_size:
        raise GuardianResourceError(
            f"{label} is {len(data)} bytes; expected {expected_size}"
        )
    actual_sha256 = _sha256(data)
    if actual_sha256 != expected_sha256:
        raise GuardianResourceError(
            f"{label} SHA-256 is {actual_sha256}; expected {expected_sha256}"
        )


def _check_region(
    data: bytes,
    offset: int,
    expected: bytes,
    label: str,
) -> None:
    actual = data[offset : offset + len(expected)]
    if actual != expected:
        raise GuardianResourceError(
            f"{label} at 0x{offset:X} is {actual.hex(' ')}; "
            f"expected {expected.hex(' ')}"
        )


def _long_immediate(value: int) -> int:
    if value % 16 or not 0 <= value >> 4 <= 0xFFFF:
        raise GuardianResourceError(
            f"{value} cannot be stored by AI opcode 06 (imm << 4)"
        )
    return value >> 4


def _queue_attack(
    attack: tuple[int, int],
    *,
    target: int,
    pick: int | None = None,
) -> list[bytes]:
    """Queue one retail attack at W[target]; optionally re-pick the target."""

    ability, sequence = attack
    words = [] if pick is None else [encode(pick, target)]
    words += [
        encode(0x52, 6, target),       # queue target mask = W[target]
        encode(0x01, 1, ability),      # ability id
        encode(0x01, 2, sequence),     # motion sequence
        encode(0x01, 3, 0),
        encode(0x01, 0, 0x01),         # command 01 (attack): commit
    ]
    return words


def guardian_turn_script() -> list[bytes]:
    """Return the Guardian's turn section, one encoded instruction per item.

    Variables: W[0] self, W[1] random Gear target, W[2] random on-foot
    target; B[0] retail coin flip, B[1] turn countdown, B[2] repairs used,
    B[3] baseline recorded, B[4] repaired this turn; L[0] Gear HP, L[1] HP
    after the previous turn, L[2]/L[3] scratch.  The battle loader clears
    every variable when the battle starts (0x801E49E8).
    """

    true, stop = encode(0x80), bytes((0xFD, 0xFF, 0xFF, 0xFF))
    gear_pick, foot_pick = 0x4A, 0x40
    max_hp = _long_immediate(GUARDIAN_HP)
    script: list[bytes] = [
        # Retail opening, then bookkeeping.
        true,
        encode(0x64, 0),               # W[0] = self
        encode(gear_pick, 1),          # W[1] = random Gear pilot
        encode(foot_pick, 2),          # W[2] = random on-foot member
        encode(0x3E, 0, 0xFF),         # B[0] = random(0..255)
        encode(0x0C, 0, 2),            # B[0] %= 2
        encode(0x3D, 6, 0x1F, 0),      # retail command 0F, field 6 = 0x1F
        encode(0x01, 0, 0x0F),
        encode(0x2E, 0, 1, 0),         # L[0] = Gear HP of W[0]
        encode(0x08, 1, 1),            # B[1] += 1
        encode(0x04, 4, 0),            # B[4] = 0
        # First turn: damage is measured from full HP.
        encode(0x81, 3, 0),            # if B[3] == 0
        encode_imm(0x06, 1, max_hp),   # L[1] = maximum HP
        encode(0x04, 3, 1),            # B[3] = 1
        # Damage dealt since the previous Guardian turn.
        true,
        encode(0x6B, 1, 0, 2),         # L[2] = L[1] - L[0]
        encode_imm(0x06, 3, _long_immediate(REPAIR_THRESHOLD)),
        # Repair when damage <= threshold and a charge remains.
        encode(0x94, 2, 3),            # if L[2] <= L[3]
        encode(0x83, 2, REPAIR_CHARGES - 1),  # and B[2] <= charges - 1
        encode_imm(0x06, 2, _long_immediate(REPAIR_AMOUNT)),
        encode(0x6A, 0, 2, 0),         # L[0] = L[0] + L[2]
        encode(0x08, 2, 1),            # B[2] += 1
        encode(0x04, 4, 1),            # B[4] = 1
        encode_imm(0x06, 3, max_hp),   # L[3] = maximum HP
        encode(0x81, 4, 1),            # if repaired
        encode(0x94, 3, 0),            # and L[3] <= L[0]
        encode(0x34, 3, 0),            # L[0] = L[3]  (cap)
        encode(0x81, 4, 1),            # if repaired
        encode(0x2F, 0, 1, 0),         # current Gear HP of W[0] = L[0]
        true,
        encode(0x34, 0, 1),            # L[1] = L[0]
        # Retail fallback when no Gear is targetable: two on-foot attacks.
        encode_imm(0x82, 1, 0),        # if W[1] == 0
        *_queue_attack(PEDESTAL_ATTACK, target=2, pick=foot_pick),
        *_queue_attack(PEDESTAL_ATTACK, target=2, pick=foot_pick),
        stop,
        # Warning turn: hold still.
        encode(0x81, 1, CHARGE_TURN),  # if B[1] == CHARGE_TURN
        encode(0x01, 4, 0),
        encode(0x01, 0, 0x0E),         # retail idle command
        stop,
        # Barrage turn.
        encode(0x85, 1, BARRAGE_TURN),  # if B[1] >= BARRAGE_TURN
        encode(0x04, 1, 0),            # B[1] = 0
        *_queue_attack(PEDESTAL_ATTACK, target=1, pick=gear_pick),
        *_queue_attack(PEDESTAL_ATTACK, target=1, pick=gear_pick),
        *_queue_attack(PEDESTAL_ATTACK, target=1, pick=gear_pick),
        *_queue_attack(PEDESTAL_HEAVY_ATTACK, target=1, pick=gear_pick),
        stop,
        # Retail turn: heavy attack on a coin flip, otherwise two attacks.
        encode(0x81, 0, 0),            # if B[0] == 0
        *_queue_attack(PEDESTAL_HEAVY_ATTACK, target=1),
        stop,
        true,
        *_queue_attack(PEDESTAL_ATTACK, target=1, pick=gear_pick),
        *_queue_attack(PEDESTAL_ATTACK, target=1, pick=gear_pick),
        stop,
    ]
    return script


def guardian_ai_block() -> bytes:
    """Return the complete Guardian AI block (turn section only)."""

    block = build_block([guardian_turn_script()])
    if len(block) > AI_REGION_END - AI_REGION_START:
        raise GuardianResourceError("Guardian AI block exceeds its region")
    return block


def _install_guardian_ai(result: bytearray) -> None:
    offsets = struct.unpack_from("<8H", result, AI_OFFSET_TABLE_OFFSET)
    if offsets != PEDESTAL_AI_OFFSETS:
        raise GuardianResourceError(f"Pedestal AI offsets drifted: {offsets}")
    name_table = struct.unpack_from("<H", result, NAME_TABLE_POINTER_OFFSET)[0]
    if name_table != AI_REGION_END:
        raise GuardianResourceError(
            f"Pedestal name table is at 0x{name_table:X}; "
            f"expected 0x{AI_REGION_END:X}"
        )
    block = guardian_ai_block()
    region = AI_REGION_END - AI_REGION_START
    result[AI_REGION_START:AI_REGION_END] = block + b"\xFF" * (region - len(block))
    struct.pack_into(
        "<8H", result, AI_OFFSET_TABLE_OFFSET, *(AI_REGION_START,) * 8
    )
    installed = parse_stats_file(bytes(result)).ai_block(0)
    warnings = validate_block(installed)
    if installed.to_bytes() != block or warnings:
        raise GuardianResourceError(
            f"Installed Guardian AI does not verify: {warnings}"
        )


def patch_guardian_stats(pedestal_stats: bytes) -> bytes:
    """Return the checked Pedestal stats with Guardian name, HP and AI."""

    source = bytes(pedestal_stats)
    _check_source(
        source,
        label=f"Pedestal stats canonical {PEDESTAL_STATS_CANONICAL_ID}",
        expected_size=PEDESTAL_STATS_SIZE,
        expected_sha256=PEDESTAL_STATS_SHA256,
    )

    native_hp = struct.pack("<I", PEDESTAL_HP)
    _check_region(source, GEAR_CURRENT_HP_OFFSET, native_hp, "current Gear HP")
    _check_region(source, GEAR_MAXIMUM_HP_OFFSET, native_hp, "maximum Gear HP")
    _check_region(source, ENEMY_NAME_OFFSET, PEDESTAL_NAME, "enemy name")

    result = bytearray(source)
    guardian_hp = struct.pack("<I", GUARDIAN_HP)
    result[
        GEAR_CURRENT_HP_OFFSET : GEAR_CURRENT_HP_OFFSET + len(guardian_hp)
    ] = guardian_hp
    result[
        GEAR_MAXIMUM_HP_OFFSET : GEAR_MAXIMUM_HP_OFFSET + len(guardian_hp)
    ] = guardian_hp
    result[ENEMY_NAME_OFFSET : ENEMY_NAME_OFFSET + len(GUARDIAN_NAME)] = (
        GUARDIAN_NAME
    )
    _install_guardian_ai(result)
    output = bytes(result)

    mutable_offsets = frozenset(
        range(GEAR_CURRENT_HP_OFFSET, GEAR_CURRENT_HP_OFFSET + 4)
    ) | frozenset(range(GEAR_MAXIMUM_HP_OFFSET, GEAR_MAXIMUM_HP_OFFSET + 4))
    mutable_offsets |= frozenset(
        range(ENEMY_NAME_OFFSET, ENEMY_NAME_OFFSET + len(GUARDIAN_NAME))
    )
    mutable_offsets |= frozenset(range(AI_OFFSET_TABLE_OFFSET, 16))
    mutable_offsets |= frozenset(range(AI_REGION_START, AI_REGION_END))
    if any(
        source[index] != output[index] and index not in mutable_offsets
        for index in range(len(source))
    ):
        raise GuardianResourceError(
            "Guardian stats changed data outside the audited name/HP/AI regions"
        )

    output_sha256 = _sha256(output)
    if output_sha256 != GUARDIAN_STATS_SHA256:
        raise GuardianResourceError(
            f"Guardian stats SHA-256 is {output_sha256}; "
            f"expected {GUARDIAN_STATS_SHA256}"
        )
    return output


def build_isolated_guardian_resources(
    pedestal_stats: bytes,
    pedestal_model: bytes,
) -> IsolatedGuardianResources:
    """Return the hash-locked Guardian payloads for canonicals 2650 and 2651."""

    model = bytes(pedestal_model)
    _check_source(
        model,
        label=f"Pedestal model canonical {PEDESTAL_MODEL_CANONICAL_ID}",
        expected_size=PEDESTAL_MODEL_SIZE,
        expected_sha256=PEDESTAL_MODEL_SHA256,
    )
    stats = patch_guardian_stats(pedestal_stats)

    if _sha256(model) != GUARDIAN_MODEL_SHA256:
        raise GuardianResourceError("Cloned Guardian model failed its output hash")

    return IsolatedGuardianResources(
        stats=CanonicalResourcePayload(
            canonical_id=GUARDIAN_STATS_CANONICAL_ID,
            source_canonical_id=PEDESTAL_STATS_CANONICAL_ID,
            data=stats,
            sha256=GUARDIAN_STATS_SHA256,
        ),
        model=CanonicalResourcePayload(
            canonical_id=GUARDIAN_MODEL_CANONICAL_ID,
            source_canonical_id=PEDESTAL_MODEL_CANONICAL_ID,
            data=model,
            sha256=GUARDIAN_MODEL_SHA256,
        ),
    )


__all__ = [
    "CanonicalResourcePayload",
    "ENEMY_NAME_OFFSET",
    "GEAR_CURRENT_HP_OFFSET",
    "GEAR_MAXIMUM_HP_OFFSET",
    "GUARDIAN_HP",
    "GUARDIAN_MODEL_CANONICAL_ID",
    "GUARDIAN_MODEL_SHA256",
    "GUARDIAN_NAME",
    "GUARDIAN_RESOURCE_SET_ID",
    "GUARDIAN_STATS_CANONICAL_ID",
    "GUARDIAN_STATS_SHA256",
    "AI_REGION_END",
    "AI_REGION_START",
    "BARRAGE_TURN",
    "CHARGE_TURN",
    "GuardianResourceError",
    "IsolatedGuardianResources",
    "PEDESTAL_HP",
    "PEDESTAL_MODEL_CANONICAL_ID",
    "PEDESTAL_MODEL_SHA256",
    "PEDESTAL_NAME",
    "PEDESTAL_STATS_CANONICAL_ID",
    "PEDESTAL_AI_OFFSETS",
    "PEDESTAL_STATS_SHA256",
    "REPAIR_AMOUNT",
    "REPAIR_CHARGES",
    "REPAIR_THRESHOLD",
    "build_isolated_guardian_resources",
    "guardian_ai_block",
    "guardian_turn_script",
    "patch_guardian_stats",
]
