# Status consumables and accessory tooltip verification

October 24, 2026. These guarded source repairs apply to both USA retail discs.
Native CPU regressions pass. Exact campaign r8 also verifies normal shop
purchase, targeting and consumption for all three repaired items, physical
immunity3F7C from Igissol and mental immunityFFFE from Aegissol. No active
ailment was present during Physimentsol use; a live cure or enemy rejection
case is not claimed. See the [native item ledger](../../work/campaign-20261023/native-r8-consumables-live/consumable-native-verification.json).

## Physimentsol

Physimentsol, item 14, advertises removal of both ailment groups but its native
effect mask is `0x1000`, identical to Mentsol. Physisol uses `0x2000`.
The original battle handler dispatches those bits independently:

- Canonical 38 `0x2923C..0x299A8` loads the selected native item record.
- Runtime `0x80098EDC..0x80098F00` handles `0x2000`, clearing the physical-status
  word at target `+0x7C` while retaining KO `0x8000`.
- Runtime `0x80098F00..0x80098F24` handles `0x1000`, clearing the mental-status
  word at `+0x80` and its associated command lock.

`modules/definitive/consumable_fixes.py` changes Physimentsol's mask to `0x3000`
in both item-table copies: canonical 2594/member 0 and 2614/member 2. Records
are 16 bytes; only decoded byte `0xEB` changes, from `0x10` to `0x30`.
Price, potency, target flags, animation, other items and native handlers retain
their bytes. The normal Gear rejection and KO preservation remain in force.

All three ailment cures keep availability byte `+6 = 0x40`. Menu 2599's original
use gate at `0x16920..0x169E4` requires bit `0x80`; it sends these cures to the
unusable path at runtime `0x801DBD14` before targeting or consumption. The repair
does not make them usable outside battle. Synchronizing the menu table avoids
conflicting data copies; it is not a new menu cure feature.

The API is `build_consumable_replacements(read_canonical, replacements=None)`.
It returns a copied, fully composed replacement dictionary and an audit with
`runtime_status: untested`. `restoration.build_restoration_replacements` calls
it after description/gain-cap repairs and before chapter adapters, reporting
it under `repairs.consumables`. No additional patcher option is needed.

Sources must match the complete known retail archives and battle executable.
The existing 2594 input may be retail or the exact current guarded description
output; foreign, partial and repeated repairs fail closed. Only item members
0/2 are recompressed for data. All 55/37 unselected packed members remain exact, including
the prior accessory descriptions. Complete native compression groups and zero
allocation suffixes are verified. Mass Driver subsequently preserves the cure
and all tooltips while changing its own item-109 description.

## Igissol and Aegissol

Retail Igissol23 and Aegissol24 confer no immunity. Igissol's mask0080 enters
the Play Dead category, but its zero argument has no effect. Aegissol's0040
has no applicable branch. Their repaired masks0020/0010 select the existing
physical/mental immunity branches. Only decoded low mask bytes17A and18A
change in each item table; Physimentsol's separate high byteEB stays repaired.

The physical branch ORs3F7C into target+7E. The mental branch originally also
reads/writes+7E, while native mental immunity checks use+82. The guarded
`aegissol_mental_immunity_target` mechanics fix changes only those two operands:
runtime80099168/80099174, resource38 offsets29678/29684,7E→82. The complete
16-byte preimage and instruction spacing are guarded. Existing ailments, KO,
support words, the opposite immunity category and Gear rejection remain exact.

Native mask checks stay20/10. Retargeting them to80/40 would incorrectly grant
immunity with working Tragedienne/Comedienne21/22. Actual native success and
cancel controls prove Play Dead and its command restoration survive. All three
corrected consumables retain availability40 and cannot be used from the field
item menu. Their existing descriptions remain.

The same helper API ensures the native destination correction when called
alone, returning38 alongside2594/2614. In the full pipeline, mechanics already
supplies it. The helper preserves that packed38 exactly and accepts only retail
plus recognized mechanics and a complete or absent Deus patch. Foreign spans,
partial Deus patches and repeated data repairs fail closed. Verified zero
allocation cushions are removed before item-table recompression so complete
LZSS groups cannot inflate the declared allocation beyond150rows+7zero bytes.

## Three tooltip corrections

| Item | Corrected description | Unchanged native behavior |
| --- | --- | --- |
| Goddess Robe 32 | Ether / Eth Def values + 10 | Modifier `0x180A` adds Ether +10 and Ether Defense +10; physical Defense receives no +10 modifier. Its base armor value remains separate. |
| Mermaid Ring 140 | Ether and Eth Def values +10 | The same `0x180A` bonus. |
| Life Stone 112 | Doubles battle HP recovery | Equipment sets target `+0x86 & 0x80`; battle item/healing paths double HP recovery. Native menu recovery is unchanged. |

The first two strings replace Defense with Eth Def in the exact original
allocations. Life Stone uses trailing spaces to retain its allocation. Every
string offset, width and height and every equipment/effect record stays exact.
The patcher guards the original stat consumer at menu `0x1E858..0x1E978`, the
Life Stone battle-item path and the post-healing consumer. These changes do
not rebalance equipment or extend an effect into a new context.

## Checks and limits

```text
python -m unittest modules.definitive.tests.test_consumable_fixes modules.definitive.tests.test_immunity_consumables modules.definitive.tests.test_mechanics modules.definitive.tests.test_deus_fix modules.definitive.tests.test_restoration modules.definitive.tests.test_mass_driver_campaign modules.definitive.tests.test_body_weight -v
```

Current focused verification covers55 distinct passing tests, with affected
checks rerun after corrections. This is separate from the root's full campaign
suite. The earlier tooltip/Physimentsol pass ran34 tests. Actual native
instructions execute 6,336 original/repaired status cases, including all 11
target slots, mixed ailments, KO, Gear rejection and whole-record preservation.
Twenty-four native menu-gate cases preserve unusable cures/protections, an Aquasol control,
inventory quantities and target records. Accessory tests add 30 stat cases and
92 equipment/menu/battle-item healing cases. Existing food/ring regressions,
foreign-input guards, restoration composition and all 14 Mass Driver campaign
tests pass. Igissol/Aegissol add704 complete target-record cases,256 native
status-gate cases,72 unchanged item controls and12 genuine Play Dead success/
cancel controls. Composed body-weight tests preserve the new native span,
Billy/Def Up/Charger and all three Deus blocks. These are isolated CPU and binary checks, not a complete battle,
native tooltip rendering or a whole-game playthrough.

Before chapter-specific changes, both discs generate these identities:

| Resource | SHA-256 |
| --- | --- |
| Description-only 2594 | `e92759bd8918d3b99ea07257a644715e5f4f437db9ec1b700b0b7e45db8c9a17` |
| Complete repair 2594 | `bdac635a791c0b2aa54d1ad3fc790cb8023377d8de5062eafd058f7fcd5f398c` |
| Repaired battle data 2614 | `71c9467efc660b640bf13f64a172353845f782d3c3ac9a74666097b8174d7373` |
| Mechanics plus Deus38, before optional body weight | `bb8a46d780125a1ba255ae5629ffd66d2d6ecff04755c46ad498bc2cde20b40a` |

Private research and generated reports remain under
`work/campaign-20261023/item-accessory-audit/`. Black Rose removes its actual
temporary equipment-support group in 54 additional native research cases;
no repair is justified there. Coin of Fate's event/animation behavior and the
broader status/item queue remain unresolved. See [campaign acceptance limits](../campaign-native-acceptance.md).
