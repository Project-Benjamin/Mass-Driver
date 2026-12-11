# V241 patrol placement and native acceptance

The Service Manifold (565) owns the random Security Cube patrols. It is a
restricted machinery corridor, with no patients or treatment procedures. Its
native two-Cube and four-Cube formations retain resource set `0x21`, arena
`0x3B`, ordinary Escape, and weights `3:1`. The existing explicit one-hit test
setting remains unchanged.

Sorting (624) is a quiet machinery puzzle. A one-shot `F7` with count zero
clears any inherited movement timer. Core (626) and Meld (625) have zero
random weights; their separate scene directors own their timer clearing.
The encounter pass leaves those directors' script update slots untouched.
The existing secured flag also clears the Service Manifold patrol timer on
completed revisits. No new progression state is allocated.

## Native evidence before the integrated release build

A private compiled R4 derivative changed only the Service Manifold's encounter
stream and its empty entity-0 update entry. It was loaded through a fresh Sony
firmware boot and a normal memory-card Continue, then reached from the Ward
through ordinary controller input. No serialized CPU state was converted from
another emulator or disc variant. All combat inputs were native pad callbacks;
no game RAM, registers, enemy records or battle outcomes were patched.

The private image SHA256 is
`5f5f482786dbf15868a21bd77fc72c102c1d50a8f533414e6fce1af4630c426b`.
This is an experiment, not an activated release. The reviewed PCSX-ReARMed
core (`07ca19b6…`) used Sony USA firmware (`71af94d1…`), normal DRC, and enabled
CDDA/XA decoding. Its field-565 script matches the revised encounter pass:
4951 bytes, SHA256
`b92ebdf4f526913ce009b17f56b3d7f722715dac549ff8b5d15329e18958eead`.

Native acceptance in the isolated private `service-qa` directory established:

| Case | Evidence |
| --- | --- |
| Natural two-Cube battle | `natural-patrol/frame-02399.png` |
| Two-Cube victory | `victory-native-results/frame-00999.png`, native EXP1000 for each party member |
| Two-Cube Escape | `escape-radial-selection` then `ordinary-escape-success`, normal return to565 |
| Subsequent natural four-Cube battle | `next-patrol-cycle/frame-02399.png` |
| Four-Cube victory | `four-cube-native-results/frame-01299.png`, native EXP2000 for each party member |
| Four-Cube Escape | `four-cube-escape-select` then `four-cube-escape-success`, normal return to565 |

Returned field states preserve campaign `0x0BF0`, appointment `0x4005`, and
Fei/Elly/Citan. The initial user card was copied into an isolated directory and
remains unchanged. The detailed private ledger is in
`work/soylent-development-20261019/v241-service-patrol-native-qa-ledger.json`.
These are finite combat checks; they do not constitute a new full playthrough
of the later integrated release candidate.

## Sorting limitation found during QA

R4 random encounters in624 repeatedly exited the PCSX-ReARMed DRC host during
the native battle handoff. Replaying the same legitimate state and inputs on
C: with more than140GB free reproduced the failure, so disk exhaustion was not
its sole cause. Successful prefixes bracketed the failure between frames1988
and2000 of that input replay. Interpreter mode stalled at the field image.
An independent fresh-card Beetle run also stalled after a natural trigger,
although that core warned that the supplied original Sony1001 firmware did
not match its recommended5501 hash. That comparison is diagnostic evidence,
not an accepted Beetle playthrough.

Missing or altered Cube/arena assets were not established as the cause:
resource2685 and both arena3B resources2893/2894 are identical across the
official Perfect Works0.10.2 Disc1 source, pinned normalizedV166 and retail
Disc2. A private cold-card arena30-only substitution still failed. A separate
private129-to128 header-record reduction still failed. The original arena and
enemy formations therefore remain unchanged; neither experiment is treated as
a validated repair. Unchanged626 could enter and win a natural Cube battle,
and565 passed both formation sizes, victories and Escape.

The precise624 engine handoff fault remains unresolved. The release avoids
that unvalidated path by keeping Sorting quiet and placing patrols in565.

## Source guards

The encounter adapter accepts565's exact4931-byte native script
`6856522f442c67b5d752ca9c099cc367d3501c7f40a3137a1efad721a5f11510`
and its empty update STOP atPC019B. It preserves the complete native
initializer, all old bytecode, and all other script pointers. A changed update
body is rejected, so unrelated work cannot silently be discarded.

Sorting's exact pre-encounter script is12818 bytes,
`a64492212e145df9406d9aeef9156716efdbca2fd9ac692e4660c944a6ff24d0`.
The quiet adapter appends `F7 B0 84 00 80 5B` atPC1D0E and changes only its
entity-0 update pointer. Its output is12824 bytes,
`e40cbd47870ea4814d103acd2598df691b492d19b8cb94c32a10166bf47b9b21`.
Later reviewed Sorting staging must guard this new identity explicitly.

Seven focused encounter tests pass, including strict source rejection,
original-script preservation, fixed-boss exclusion, native Cube selection,
weights, Escape flags, shutdown behavior and explicit quiet-timer clearing.
