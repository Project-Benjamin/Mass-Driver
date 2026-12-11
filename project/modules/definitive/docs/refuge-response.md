# Post-council refuge response

The campaign's `refuge` option adds a quiet Citan interlude after the original
post-Merkava council. It defaults off and is enabled by the campaign profile.
This is authored connective play, not recovered developer work. Native room,
loading, movement and original-scene continuation acceptance remain pending.
Fei's retrieval remains narrated; this scene does not recreate it.

## Original chronology

Original618/5 actor29/script13 runs1EE1–21EE. It contains the whole account49–80,
including devastation, Fei's recovery and carbonite decision, Zephyr's history
of Sophia/Krelian/Lacan/Zohar and the original movie. Its caller0B64 returns to
0B67 only after the original terminal STOP. All those bytes and dialogue remain
exact. No new speech gives the refuge civilians private council knowledge.

First-story618/5 uses call0B64, return0B67 and exit0B82. The original earned
aftermath Save resumes618/13 through a separate call0E61, return0E64 and exit
0E7F. It runs the same whole actor29/script13 child and its own native cleanup;
it does not reach the first-story exit. Both35-byte call/cleanup/exit sequences
are identical in the original. Both original five-byte→698/0 transitions now
jump to one shared appended wrapper, which temporarily selects Citan9 through
native FE19/FE18/FE1A and enters122/0.

Both original fades, waits, roster resets, availability/Gear setup and Fei-alone
loading remain intact and run once before the handoff. No blocked caller or
original child is moved between fields. Original entries/pointers, debug path
and original healing remain exact. There is no additional618 load or new heal.
No second wrapper or persistent seen bit is added. The room has no return to
618; declining departure cannot replay the original council.

Sixty-four exact prior1842 bundles are accepted: the32 canonical pre-search
compositions, plus their32 canonical Merkava-search variants. They derive
through the owning helpers and are checked in full. Unknown earlier changes
fail closed. Existing Golgoda120 and search121 resources pass through intact.

## Civilian room

Native Disc2 field686/resources1978–1979 supplies the refuge. Its original
dialogue4/5/7 establishes a sister, children and the warmest room, contrasted
with a cold hallway. Bank11 is the original sister in a blue habit; banks5/3
are ordinary children. Their original initializers, positions and poses are
retained. No injury, mutation, cure, new victim or new geographic discovery is
invented. No awake Fei or substitute body is drawn.

Citan may speak to the sister and children in any order, then return through
the doorway. Conversations are optional and repeatable. The sister reports
that the children with her are all here. Citan asks her to keep them there;
he tells a child to stay with the sister. There is no required errand,
deadline, progress word, item, reward, fight or guarantee that danger has ended.

The doorway offers `Return to the others?` with `Yes` / `Not yet`. Not yet keeps
Citan in the room. Yes fades out, restores original Fei0 alone through native
loading and returns directly to untouched698/0. Its Dan/Midori/carbonite/Id
sequence remains owned by the original game. Resources2002–2003 are explicitly
protected against overlapping changes.

Original components0,1,2,3,4,6,8 and graphics1979 remain exact. Only script5 and
dialogue7 change; all old stored dialogue remains exact, with five short
blocks appended. Original Citan9 actor10 init0083 `160980FE0D098000` and ordinary
A7/STOP update008B supply the controlled character. Original NPCs24–26 and
door38 retain their physical initializers. Director34 retains native BC/2A/STOP
initialization, releases controls and stays in WAIT/JUMP, avoiding a STOP
restart that relocks input. All unrelated plot and exit roots are retired.

Arrival is(−460,0), layer0. Sister approach(−70,−330), child approach(325,−51)
and door approach(−486,−20) share one180-triangle ordinary component. This proves
static floor connectivity, not body clearance or interaction distance. The
door approach is about78.6 units from its native center; activation and its
nonordinary threshold require actual play. Explicit camera4 is an authored
candidate. The native686 screen/tint prefix is retained; original618/5 music39
at014E carries across the room. Native menus are available with FE9901 Save
disabled; no0054 write, Cube or member selector is added. F7(0,0) prevents
preparation-room encounters.

## Party bookkeeping and evidence limits

Original618/5 loads Citan9 at0B07/0B0A before Save13. A genuine earned cold
Continue starts Citan-only; the staged council later selects Citan2 and Fei0.
That initial saved roster is not assumed to be the handoff roster. Each path
then independently runs original30/4 at2216 and30/6 at22F2, followed by native
Fei0 loading at0B7C/0B7F or0E79/0E7C. Both therefore reach their exit Fei-alone.

Original30/4 owns roster removal and native frame/lock bookkeeping. Original
30/6 owns availability and Gear assignments, including Citan's native Gear16
assignment here. Its BA09 sets member bit9; Fei loading sets bit0. Native FE1A's
callback8008B978 ORs the loaded-character bit into kernel1D30, so the temporary
swaps add no new bit on either path. No authored membership-mask restore, Gear
assignment, stat/equipment/ability/inventory import or heal is used.

The refuge has only a Citan9 PC root. On departure, native FE1A's actual
initializer scan finds no16/00 Fei root, so it cannot initialize an awake Fei
actor in this room before the cut. The original698 owns his staging. Temporary
Citan control uses his real record and ordinary loading; it does not disguise
Fei's statistics behind a different sprite.

The independently reviewed private package passed15 source/control tests and
110 bounded actual-native CPU fixtures:96 roster/full9048-byte-kernel and
2048-byte-VM roundtrips,2 separate Citan16 selectors,2 original Citan callback
boundaries and10 original09/STOP cases. It preserves deliberately nonfull HP,
MP, all20 Gears' HP/fuel and all remaining record bytes. The full emitted-root
Fei callback scan completes without a matching constructor. Canonical tests
also exercise native bookkeeping and that complete no-match callback against
the emitted script, separately from modeled dialogue/choice tests.

The earned-Continue supplement additionally passed256 bounded actual-native
party/record cases and20 separate09/STOP cases across both retail overlays.
It executes the original30/4 FE19/FE3A/FE9F and30/6 BA/BB/FEA1 saved-data consumers
for each path before Fei loading and the Citan/Fei roundtrip. Initial masks
deliberately omit bits0/9, on-Gear flags vary and HP/MP/Gear HP/fuel start nonfull.
Canonical self-contained tests cover16 such cleanup/roundtrip cases and both
callers'10 blocking/STOP boundaries without importing private work files. They
also vary frame/lock masks and execute native8008CF3C, which resolves literal
character identifiers unchanged: FE3A/FE9F mask character bits, independently
of assigned Gear IDs. The earlier real-save supplement inherited frame07FF
and locks0, which did not distinguish those two interpretations.

These CPU fixtures begin FE19 after DrawSync and stop FE18 before asynchronous
CD loading. The implicit-member-bit callback branch is isolated; it does not
pretend the CD operation occurred. Bookkeeping fixtures have no constructed-PC
mapping. Rendered-PC removal, CD/decompression and actual actor construction
are not emulated or stubbed. Partial16 fixtures are separate and never resumed
into cleanup of an unconstructed sprite. Original Citan callback execution
stops before native80080A74. These limits require emulator acceptance.

Disc2 slots122/resources850–851 use qualified unique24-byte dummy resources;
the original Disc1 map stays untouched. Both-disc768-slot/worldmap scans,
actual r16 data and current120/121 plus64 composed618 variants show no ordinary
D2 incoming122. Native debug selection is not an ordinary route. Card-game
returns use the previous-field variable; new122 has no card-game entry.
No persistent word, odd alias or packed-bit allocation is introduced.

Before release, separately follow the genuine first-story course and an earned
Save13 cold Continue through all49–80 and their own original cleanup. The latter
must be bound to a real post-boss Save, rather than an original debug fixture.
Neither route's new room has native acceptance yet. Verify readable Citan-only
arrival, resident poses, ordinary walking, all optional conversations and
cancellations, menus with Save disabled, physical door activation and complete
native loading/removal. Compare all11 character records,20 Gear records,
inventory and old chapter banks across the temporary viewpoint. Then verify
the untouched698/0 continuation. The new room remains unaccepted until those
checks pass on its actual candidate media.

The unnamed NPC line explicitly clears its current portrait before the existing
FC window. Native FC otherwise retains the previous party speaker on repeats.
Only presentation instructions and required script relocations change; the
next immutable build still requires real portrait regression checks.
