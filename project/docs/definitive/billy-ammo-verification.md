# Billy ammunition repair

2026-10-23. The Definitive `bug_fixes` selection now includes a guarded repair
for Billy's ordinary Ether shots using a stale element after changing ammo.
It applies to the identical USA retail battle overlay on both discs.

The retail attack setup at decoded resource 38 `0x24878..0x248C0` checks
attack indices 4 and 5, then reads their cached character element bytes.
Billy's initial cached Wind/Fire elements survive an ammunition change.
The active attack's element byte at `+0x22` therefore receives the old element.

The replacement retains the preceding native Billy command-loadout check and
the two attack-index checks. For each shot it reads the currently equipped
ammo byte at character `+0x70` or `+0x71`, then reads that weapon's native
element byte at record `+0x0C`. Battle archive 2614 member 36 supplies those
16-byte weapon records. The native loader copies records 50–97 to
`0x800D2500`; the six Ether ammo records 67–72 encode Wind, Earth, Fire,
Water, Light and Dark.

The repair occupies exactly the original 72-byte allocation. It adds no
code cave, state, initializer relocation or overlay growth. Character caches,
ammo quantities, prices, attack power, equipment restrictions and damage
formulas keep their existing code/data. Every changed load has an independent
instruction before the first use of its result, including the final element
load before its store. The branch retains an explicit safe delay slot.

The patcher requires the exact clean USA retail overlay. The Deus camera
repair accepts only retail plus the explicitly recognized mechanics spans;
it normalizes each span at its full length before verifying the retail hash.
Foreign edits and repeated patching fail closed.

The [upstream author's Billy repair](https://github.com/PWBuild-Team/Perfect_Works_Build/commit/7a9f6e74826c623e028793194a5017a71d320a8b)
identified the stale-ammo dependency. This implementation resolves the active
element directly inside the original allocation. The upstream initializer
compaction and helper routine are not copied. That avoids the load-delay
hazards recorded in the historical
[remaining-bug audit](remaining-bug-verification.md).

## Verification

`python -m unittest modules.definitive.tests.test_billy_ammo -v` executes four
tests:

- Both retail discs retain every byte outside the selected 72-byte span,
  including the complete native initializer that upstream relocated.
- Every modified load and branch has a checked R3000A delay slot.
- All 36 previous/current element combinations, both Ether shots and all
  three party slots execute the real native attack-setup code: retail fails
  180 of 216 expected-element cases; the repair fails none. Every other
  character byte, active-attack byte and ammo-table byte is preserved.
- All 11 command loadouts and 256 attack indices execute the native gate.
  Only Billy's indices 4/5 change the active element.

The optional audit dependency is pinned Unicorn 2.1.4. These are bounded CPU
instruction checks, not complete PlayStation gameplay, GPU/UI checks, memory
card I/O or a finished campaign test. The installed-media CPU auditor also
checks the Billy transitions on the exact images named by a release receipt.
It does not upgrade the release's gameplay status.

Native regression results for the complete in-memory repair bundle are in
`work/definitive-mechanics-20261023/retail-repairs-native-cpu.json`.
Release-specific installation and gameplay evidence must be recorded separately.
The composed campaign now has finite native field/Gear battle and Save/Continue
coverage, including first-Deus playback, as summarized in the
[campaign acceptance record](../campaign-native-acceptance.md). Those ordinary
battles do not establish a controlled native Billy ammunition-change regression;
that specific gameplay case remains open. R5 results are historical, not r6 passes.

## Weight and other item fixes

The existing [weight verification](weight-verification.md) establishes that
Gear accessory load already affects native agility and ATB. Body weight has
working item, food, display and save paths, but an original intended combat
formula has not been recovered. The repair bundle fixes Bulimy gain items
lowering weight above the inventory cap; it adds no invented combat curve.
The aggregate weight audit now fails when that reproduced gain bug remains.

The campaign can separately select the user's new
[per-character body-weight design](body-weight-design.md). Its legitimate meal,
native Save/cold Continue and post-meal battle checks do not convert that new
curve into an original developer formula or a retail repair.

The bundle also retains the separately guarded Charger, Def Up, Gear-shop
Ether amplifier and Deus camera fixes, plus the
[Hob-Meat/Hob-Steak description corrections](item-spell-verification.md).
Other item effects, status interactions, field events and disc transitions
still need individual acceptance cases. This report is not an all-bugs claim.
