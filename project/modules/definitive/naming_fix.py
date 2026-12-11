"""Keep trailing lowercase s when the native naming screen commits a name."""
from __future__ import annotations

import hashlib

RESOURCE = 2600
SIZE = 28980
RETAIL_SHA256 = "6ce24a96a62ac897e83dff7d0bb4bb22bcafdef11b6d577ef8e1e30533bbba4b"
OUTPUT_SHA256 = "12164bf4c2273a9963960c19f2b749abdb7c4333f411c5cd12533ffb8de646e3"
OFFSET = 0x6BD8
BEFORE = bytes.fromhex("4f000934")  # ori t1,zero,0x4f (lowercase s)
AFTER = bytes.fromhex("10000934")   # ori t1,zero,0x10 (native space)


class NamingFixError(ValueError):
    pass


def patch_naming(source: bytes) -> bytes:
    if len(source) != SIZE or hashlib.sha256(source).hexdigest() != RETAIL_SHA256:
        raise NamingFixError("Clean USA retail naming overlay2600 required")
    if source[OFFSET:OFFSET+4] != BEFORE:
        raise NamingFixError("Native naming trim instruction changed")
    output = source[:OFFSET] + AFTER + source[OFFSET+4:]
    if hashlib.sha256(output).hexdigest() != OUTPUT_SHA256:
        raise NamingFixError("Naming repair output identity mismatch")
    return output


def build_naming_replacements(read_canonical):
    original = read_canonical(RESOURCE)
    output = patch_naming(original)
    return {RESOURCE: output}, {
        "id": "naming_trailing_lowercase_s",
        "behavior": "Trim native spaces instead of deleting final lowercase s characters",
        "canonical_id": RESOURCE,
        "source_sha256": RETAIL_SHA256,
        "output_sha256": OUTPUT_SHA256,
        "changed_bytes": [OFFSET],
        "native_instruction_address": "0x801CBBD8",
        "before": BEFORE.hex(), "after": AFTER.hex(),
        "unchanged": ["name encoding", "three alias writes", "18-byte input limit",
                      "20-byte name records", "save format", "all-padding behavior"],
        "validation": "Bounded native commit-loop CPU checks; native naming UI/save acceptance pending",
    }
