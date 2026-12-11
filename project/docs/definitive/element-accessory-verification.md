# Accessory descriptions

2026-10-23. The four elemental rings, Ether Veiler, two Ether Defense bonuses
and Life Stone now describe their existing native behavior. Their effects, prices, equipment
restrictions, stats and battle instructions are unchanged.

| Item | Previous description | Corrected description |
|---|---|---|
| Wind Ring | Defense vs. Wind Elemental | Earth Ether DEF/Wind weak |
| Earth Ring | Defense vs. Earth Elemental | Wind Ether DEF/Earth weak |
| Fire Ring | Defense vs. Fire Elemental | Water Ether DEF/Fire weak |
| Water Ring | Defense vs. Water Elemental | Fire Ether DEF/Water weak |
| Ether Veiler | Doubles Elemental Defense | Doubles elemental shields |
| Goddess Robe | Ether / Defense values + 10 | Ether / Eth Def values + 10 |
| Mermaid Ring | Ether and Defense values +10 | Ether and Eth Def values +10 |
| Life Stone | Doubles amount of HP restore | Doubles battle HP recovery |

The rings resist the opposite element's Ether attack and increase weakness
to their named element. This follows native instructions and equipment data;
it is not a proposal that a Wind Ring should instead resist Wind. Billy's
corresponding native Shield descriptions already identify the opposite
element that they block.

Ether Veiler has a functioning conditional effect. It strengthens an existing
elemental ring or shield; it provides no elemental resistance by itself. Its
description now makes that dependency clearer.

The two bonus descriptions distinguish native Ether Defense from physical
Defense. Life Stone doubles battle HP recovery, while ordinary menu recovery
ignores that flag. The [consumable/accessory verification](consumable-verification.md)
records the original consumers, controls and CPU cases for these additions.

The new strings fit inside the original allocations. Shorter replacements
use trailing spaces. Every indexed string offset, width and height remains
unchanged. Only accessory description member 40 and the two existing food
description members 14/41 are recompressed in resource 2594. The other 53
compressed members, including all item/equipment/action records, remain exact.
Unselected descriptions keep their bytes, apart from permitted zero allocation
padding after the last string when recompressing a selected member.

## Native evidence

The patcher accepts exact clean USA system data 2594. It additionally checks
the original menu HP/battle-inventory instructions used for the food fixes,
the equipment dispatch at menu 2599 `0x1E76C..0x1E814`, its group-7 jump-table
entry at `0x21C`, and battle 38 `0x269A4..0x26D34`.

Accessory records 128–134 occupy 16 bytes each in 2594 member 2. The native
menu dispatch places group-7 flags into character `+0x8E`. The four rings
set `0x0400`, `0x0800`, `0x0100`, `0x0200`; Ether Veiler sets `0x0004`.
The battle routine combines the target's temporary `+0x8C` and equipment
`+0x8E` flags before checking them against the attack's native element.

With an initial attack operand of 1000 and defense operand of 100:

- Wind Ring changes an Earth Ether attack operand to 700, or to 400 with
  Ether Veiler. A Wind attack instead becomes 1300.
- Earth, Fire and Water rings exhibit the corresponding opposite-element
  resistance and named-element weakness.
- Ether Veiler alone leaves all six tested elemental operands unchanged.
- The resistance reduction applies to Ether attacks. The named-element
  weakness also applies to the tested physical elemental attacks.
- Supplying the same resistance through temporary shield flags gives the
  same conditional Ether Veiler behavior.

These are intermediate attack operands. They must not be advertised as flat
final-damage percentages: later native formulas also use defense and other
modifiers. Combined accessories, immunity, timers, Gear inheritance and every
possible status interaction are outside this bounded test.

## Verification

`python -m unittest modules.definitive.tests.test_item_spell_audit -v` covers
the original food fixes, description confinement and foreign/repeated input
rejection, plus the new native elemental cases. Each disc executes 49
equipment-dispatch cases and 216 element/shield cases through Unicorn 2.1.4.
All pass. The descriptions retain all original indices and dimensions, and
the unselected archive members and effect records remain unchanged.

The in-memory resource 2594 SHA-256 on both discs is
`e92759bd8918d3b99ea07257a644715e5f4f437db9ec1b700b0b7e45db8c9a17`
for the description-only pass. The separate Physimentsol repair subsequently
changes only item-table member 0; the complete repair identity is recorded in
[consumable verification](consumable-verification.md).
The campaign's separate item-109 label can subsequently compose with this
archive; its preservation checks must use the current corrected input.

Private evidence: `work/definitive-mechanics-20261023/element-accessory-native-cpu.json`.
This is native CPU and binary evidence, not installed-media confirmation,
menu rendering, complete battles, memory-card I/O or a whole-game playthrough.

## Remaining status investigation

The private `native-status-research.json` records the original on-foot
consumers commonly discussed as Wither/Weaken. Attack flag `0x10` can reduce
the current defense operand by a quarter unless blocked by target immunity
`+0x82 & 0x40`; the transient flag is consumed. Attack flag `0x20` can set the
target's `+0x80 & 0x80` for a later attack, unless `+0x82 & 0x80` blocks it.
These native paths are present. Their complete use by moves, animations,
timers and enemy scripts still needs investigation before claiming a missing
system has been restored.

Bart's Bracer is named in archive 29 member 3 entry 5; its native battle
action is 2614 member 7 row 12. That action does not carry the standard
Defense-Up status group/argument used by Steel Body. This does not by itself
certify every animation/event side effect, nor establish an original promise
of Defense Up. Importing the upstream rebalanced Bracer would therefore need
an explicit design basis. No Bracer or broad status redesign is installed by
this description correction.
