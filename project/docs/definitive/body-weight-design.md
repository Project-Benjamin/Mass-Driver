# Optional body-weight combat design

This is a new balance feature requested for the campaign, not a recovered
developer formula. It uses the original weight bytes, food, weight items and
save format. Every character's original starting weight is neutral on both
USA retail discs.

For native character IDs 0 through 10, the neutral mutable-weight bytes are
`50,20,50,50,30,80,75,10,10,50,75`. Sword Citan and adult Emeralda share the
neutral values of their other forms. The fixed body-weight byte does not
change during weight gain or loss, so the calculation uses the difference
from each character's mutable baseline plus the native fractional byte:

```
delta = clamp(10 * (mutable - character_baseline) + tenths, -200, 200)
physical_attack = floor(native_physical_attack * (1000 + delta) / 1000)
pre_jitter_atb_ticks = max(4, native_pre_jitter_ticks + trunc(delta / 20))
```

Gaining weight increases physical Attack and slows ATB; losing weight reduces
physical Attack and speeds ATB. The multiplier is bounded at 80–120%, and the
ATB adjustment at minus or plus ten ticks before the lower bound. The four
existing weight items change the mutable byte by `-2,-4,+2,+4`, respectively.
Their fractional weight is retained. Native integer rounding still applies.

The native ATB RNG call and jitter remain intact. A four-tick lower bound
prevents the original minus-three jitter extreme from creating a zero or
negative timer. The audited native 5–165 tick input yields a final byte in
1–179. Gears, enemies and the Ether component use their original behavior.
The status screen continues to display its original base Attack stat; the
weight adjustment is applied when the physical damage component is computed.

Selecting the feature also installs the separate Bulimy gain-cap repair in
all four menu copies. A gain item cannot reduce a character already above
the native mutable cap of 200 or wrap the byte. Food and weight-loss code
retain their native behavior.

## Native implementation and composition

`modules.definitive.body_weight.build_body_weight_replacements(read_canonical,
replacements=None)` returns the composed replacements and an audit record.
Its new resource writes are limited to battle overlay 38 and menu copies
39, 2597, 2599 and 2603. It does not modify initial character resource 2595
or saved character records.

Two exact-preimage hooks in decoded battle overlay 38 call a shared 260-byte
helper at `0x8009B368`: physical hook offset `0x275D8` and ATB hook offset
`0x29134`. Their native delay-slot instructions are retained. The helper uses
the real battle-character ID vector at `0x800D2D24`, checks the three player
slots and native Gear-mode flag, and reads the existing weight bytes. It
writes no RAM. The distinct exact caller return addresses select physical
versus ATB execution. The ATB path tail-calls the original RNG routine.

The space comes from the existing shared tool's audited, equivalent retail
initializer compaction. The legacy shared weight feature and its output
hashes are unchanged. Battle input must be byte-exact clean retail after
normalizing only the reviewed Charger, DefUp, Billy and Aegissol fixes and the
coherent three-block Deus repair. Unknown edits, partial Deus repairs and
already-patched body-weight inputs are rejected. Existing menu inputs must
be original retail or the exact gain-cap correction.

## Verification and finite native acceptance

The dedicated body-weight suite executes both real hook instructions through
a bounded R3000A model that checks load delays, branch delay slots and HI/LO
hazards. It covers all eleven IDs, all three player slots, fractions, all
four item changes and extreme bytes; rejects invalid IDs; and confirms Gear
and enemy bypasses. Native CPU tests execute the original ATB function with
all eight RNG jitter values, the original physical/Ether selector, the four
actual weight-item paths and the compacted initializer. Both discs' original
records are verified neutral and unchanged. Existing repair spans and every
unallocated overlay byte are checked for preservation.

An independent review executed 33,792 hook cases covering all eleven IDs,
three slots, all 256 mutable bytes and fractions 0 and 9. It also reran the
Charger, DefUp, Billy and Deus native CPU proofs on the same composed overlay;
all passed. These instruction checks remain distinct from native presentation
and a full campaign playthrough.

Exact campaign-r3 Disc 1 now has a fresh Sony New Game route through legitimate
egg acquisition, Yui's gift and the original dinner. Fei changes from
`[26,50,0]` to `[26,60,0]`; the other 10 character records retain their weights.
A genuine native Save and wholly fresh Sony card-only Continue preserve that
change, and the native Status screen shows 189.2 lb. An ordinary post-meal field
battle executes the live helper, displays 44 physical damage and ends in normal
victory; a second native Save completes afterward.

This is not a controlled before/after damage or RNG-jitter comparison. The
four weight items were not acquired or used in this route; their actual item
paths retain CPU coverage. The second Save was not separately cold-verified.
See the [native food/weight ledger](../../work/campaign-20261023/native-r3-disc1/body-food-native-verification.json)
and [campaign acceptance limits](../campaign-native-acceptance.md).
R5 is historical and pending r6 changes require exact-r6 acceptance. Build
receipt runtime statuses are not rewritten by this documentation.
