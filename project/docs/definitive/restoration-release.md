# Restoration verification

Updated October 24, 2026. The September artifact below is historical; the
current campaign's bounded native results are recorded in
[campaign native acceptance](../campaign-native-acceptance.md). Neither record
certifies every bug, item, spell or Disc 2 mission.

The patcher's existing **Bug fixes** option now composes these original-content
corrections on both USA retail discs:

- Mahanon's first Deus fight: mark the HP-halving move to skip the problematic
  camera sequence. Damage, enemy statistics, rewards and ordinary camera
  commands retain their behavior. The patch uses one declared transient byte
  in existing battle-overlay alignment padding; it is consumed/reset and never saved.
- Hob-Meat and Hob-Steak: menu and shop descriptions now say **100 HP** and
  **150 HP**, matching their actual non-battle recovery.
- Bulimy Seed/Fruit: gain items cannot lower already-above-cap body weight or
  overflow it. All four menu copies are corrected. Existing below-cap amounts,
  weight-loss items and save format are retained.
- Existing Def Up, Charger multiplier and Gear-shop Ether-amplifier corrections
  remain installed and pass native CPU regression checks.
- Billy's ordinary Ether shots refresh their active element after ammunition
  changes. Both-disc native CPU cases reproduce the stale retail element.
- Names ending in lowercase `s` retain their final letters. A one-byte naming
  delimiter correction passes1,768 native instruction cases across both discs;
  [naming-screen and save acceptance](naming-verification.md) remain pending.
- Four ring descriptions and Ether Veiler's conditional description match
  inspected native behavior; their effects and statistics are unchanged.
- Physimentsol cures both native PHY and MNT groups while retaining its
  battle-only restriction. Goddess Robe/Mermaid Ring tooltips identify Ether
  Defense, and Life Stone specifies battle HP recovery. These source changes
  postdate r6; [native CPU checks](consumable-verification.md) pass. Exact r8
  verifies normal purchase, targeting and consumption; no active ailment was
  present for the Physimentsol use.
- Igissol/Aegissol now select their native protection branches, and Aegissol
  writes the mental-immunity word. The two tables, complete battle consumer,
  status rejection gates and working Play Dead controls pass bounded CPU
  regressions. Exact r8 verifies both immunity grants in an ordinary on-foot
  battle. Live enemy status rejection remains a separate check.

The historical September candidate used yellow speaker names. Current campaign
speaker labels use green; optional gameplay selections remain independent.

## Evidence and limits

Source/CPU checks reproduce the original defects and exercise the corrections.
The Deus tests cover marked-command suppression, normal camera dispatch and
state, flag consumption/reset, and R3000 load-use spacing. Camera callees are
stubbed in the dispatch comparison; this does not render the attack or emulate
the whole PlayStation. The three older fixes pass 512 built-disc native block
cases across the pair, with corresponding retail defects reproduced.

The item audit inventories 1,180 item/equipment rows, 176 character ability
slots and 779 Gear action rows per disc, including duplicates and empty slots.
It executes 36 recovery and 150 battle-availability cases per disc. Only the
documented description corrections are semantically certified by those cases.

Weight checks cover consumables, display conversion, save-buffer copies,
Gear accessory-load penalties and the battle agility/ATB consumers. The
separately selected [body-weight design](body-weight-design.md) is an authored
gameplay feature, not a recovered developer formula. A legitimate meal, Status
display, native Save/cold Continue and a post-meal battle have passed; native
use of the four weight items and controlled damage/ATB comparisons remain open.

**Not a whole-game bug certification.** Fresh Sony New Game/Continue, sampled
green field/battle speaker labels, ordinary menus and combat, genuine card
Save/cold Continue, the tested Mass Driver and Soylent routes, and bounded
first-Deus HP-halving playback/victory now have exact-image native evidence.
Historical r5 evidence does not validate pending r6 visual/arrival changes.
Controlled native Billy ammo transitions, the Charger/Def Up/Gear-shop matrix,
broader status/item/spell semantics, disc change and a whole-game playthrough
remain separate work. See [current acceptance limits](../campaign-native-acceptance.md).

Detailed evidence: [Deus](deus-fix-verification.md), [Billy](billy-ammo-verification.md),
[items/spells](item-spell-verification.md), [weight](weight-verification.md),
[remaining known bugs](remaining-bug-verification.md).

## Historical September artifact

`deus-restoration-v2` was the September verification artifact. Its old receipt
contains paths from the previous PC and must not be treated as proof of a usable
or active local build. Run `python project.py status definitive --verify` to
inspect its present state. No activation or publication is asserted here.

The following are retained historical observations, not newly rerun checks:

- Full profile suite: **287 tests run, one skipped; passed**.
- Both discs: all 3,710 ordinary resources plus native directory/FAT/boot tables
  verified. Original raw sectors of all 17 Disc 1 and 12 Disc 2 movies match.
- Independent regeneration confirms all eight restoration resources per disc
  match the installed media exactly, including the Deus overlay and script flag.
- Actual-disc CPU checks pass for the older fixes, corrected food descriptions
  and native weight paths. The gain-cap regression is explicitly absent, and
  all four menu copies agree.
- The then-current status and paired-disc launch identity checks passed.

The CPU audits name `deus-restoration-v1`. The historical `deus-restoration-v2` changed only an optional
audit-test dependency guard; both complete BIN hashes matched the audited v1
images. The [verification record](restoration-verification.json) asserts those
identities and links the exact reports. No CPU result is relabeled as a gameplay pass.

| Historical media | SHA-256 |
| --- | --- |
| Disc 1 | `f0276e623432d2eaf71123754fe5c58ea70ab568f20dbc2091de83be1bce963c` |
| Disc 2 | `cb01f4d5cf72681ae1f7f9c2898ce03122b90eff13102aef060f53f1345f6a9d` |

Historical records: [build receipt](../../builds/definitive/deus-restoration-v2/project-build.json),
[installed-byte audit](../../output/definitive/verification/deus-restoration-v2-installed.json),
[test log](../../output/definitive/verification/deus-restoration-v2-tests.log).

