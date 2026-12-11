# Original-campaign restoration

The `campaign` profile builds the original USA Disc 1 and Disc 2 together. It
combines selected retail repairs, green speaker names, body-weight combat and
in-story Mass Driver, Nortune, first response, Soylent, Nisan, Anima record visits,
Mahanon, Golgoda departure, Merkava search and first-Merkava chapters. It
starts with the original New Game and follows the original story. This is a
development branch; substantial Disc 2 restoration remains.

```powershell
.\.venv\Scripts\python.exe project.py test campaign
.\.venv\Scripts\python.exe project.py build campaign --release campaign-review-001
.\.venv\Scripts\python.exe project.py play campaign --release campaign-review-001 --check-only
```

Once activated, `PLAY_XENOGEARS_CAMPAIGN.cmd` uses a dedicated portable player
and separate memory-card folders. Existing chapter players, media and saves are
preserved. Receipts bind both retail discs, the pinned chapter donor and every
extracted input actually consumed. Original images remain read-only.

## Implementation

- Repairs for Def Up, Charger, Gear-shop Ether amplifier preservation, Billy's
  elemental-ammunition refresh, the Mahanon Deus camera freeze and Bulimy weight
  gain. Physimentsol's two copies cure both ailment groups while retaining
  battle-only use. Igissol and Aegissol grant their physical and mental status
  protection. Targeted descriptions match independently audited native behavior.
  Exact r8 verifies normal purchase, targeting and consumption for all three
  status items, plus both immunity grants. Physimentsol had no active ailment
  in that battle; its combined cure retains separate native CPU evidence.
  The naming screen's trailing lowercase `s` truncation also has a one-byte
  [correction](definitive/naming-verification.md). Historical r13 passes real
  naming input, `Boss` commit/reopen, bridge Save and fresh Sony Continue,
  with the saved name rendered in Gear status.
- Existing speaker labels turn green on both discs, including named continuation
  pages. Body prose stays ordinary after page advances and scrolling. The retail
  scan identifies 9,893 named blocks on Disc 1 and 2,925 on Disc 2. Unlabelled
  dialogue receives no invented speaker attribution.
- Existing speaker labels in the native battle-event archive use the same green
  renderer. The archive pass covers 318 named blocks and 320 named pages;
  all 48 event scripts and seven empty dialogue placeholders remain exact.
- Mass Driver enters at the original field-617 mission handoff. Emeralda joins
  Elly; the original postlaunch scene resumes after Gear recovery. Live character
  records, equipment, learned abilities and inventory are preserved.
- Reserved mission state replaces writes to original Ethos, Zeboim and Lighthouse
  variables. Initialization runs once; native saves retain progress. Completed
  state prevents a second launch.
- Thirty-three rooms and the Guardian are composed individually. Nine optional
  TIM images use checked empty slots 2553–2561, preserving retail images 2468–2476.
  Both native FAT copies, boot links, every unselected file and complete raw XA
  movies are independently verified after rebuilding.
- Nortune gains an administrative approach and explicit Yggdrasil boarding
  before the original transformation and mobile-weapon battle. Both normal
  entry and genuine Save11 continuation use the new route. Fei's live roster
  is preserved; original198 still owns Bart's setup, Gear and ability grants,
  battle and aftermath. The two preparation maps add no encounters or Cube;
  the native preceding save remains the checkpoint. R10 verifies the genuine
  Save11 route, choices, bridge return and normal original battle/aftermath into
  Soylent. R10 obscures the cast; r11 exposes miniature scenery at human scale.
  R12's original Nortune street passes walking/choices/travel at manually
  selected camera4; automatic1 hides Fei. R13 verifies both automatic entry4
  views, ordinary boarding/bridge return, movement and menus without camera
  input; all live records and previous chapter state remain exact.
- The first-mutation response adds one patient assistance and temporary-shelter
  handoff, using checked native Nisan streets and inn assets. It follows the
  complete original presentation and cleanup, then returns to the original
  private scenes and Soylent lead-in. No cure, reward, battle, party import or
  earlier private knowledge is added. R11 revealed a repeating director that
  locks movement. Both directors now idle after unlocking. R12 completes the
  full response/private/Soylent route from both original No06 and genuine
  post-MD Save11, preserving live records and earlier chapter state. Its
  automatic inn camera4 fails; native rotation matrices qualify6. The single
  entry byte is corrected. R13 verifies automatic6 on first entry and reentry,
  patient/attendant/menu/Stay/Yes departure through original273/9, with exact
  live records and no camera input.
- Soylent enters at the original field-673 facility transition with live Fei,
  Elly and Sword Citan. Its private state is disjoint from Mass Driver and the
  original story flags. The normal clinic battles retain retail resources.
  Three interactive records reveal the original facility facts at earned
  terminals. The original mercy scene and field-618 treatment/Sophia aftermath
  resume with native party cleanup and healing. The full episode, both natural
  patrol formations and native Ward Save/cold Continue passed on exact r3.
- Nisan's treatment recap becomes a five-map cathedral visit with a care scene,
  optional library and portrait, native stairs and a Cube. Original healing,
  party cleanup and the later private Gazel scene remain in order. No early
  Anima knowledge or new Sophia revelation is added. The r5 full room route
  passes. R7 verifies clear first-arrival/cold-load cameras, worker-first care,
  native Cube Save and exact card-only Continue.
- Two narrated Anima clue searches become short Shevat historian visits. The
  player reads the old account and corresponding site record, then uses the
  original native preparation handoff. Either reading order, repeat visits,
  party changes and declined departure retain separate progress. Original
  dungeons, services, Cubes, puzzles, normal battles and Billy/Rico alignment
  events remain native. R14's failed camera/choice labels remain recorded.
  R15 verifies the corrected automatic first camera, all three choices,
  member reload, records/menus, original handoff and Cube Save/cold Continue.
  R16's first-dungeon puzzles, code, real Save/cold Continue, absent-Billy
  alignment and both normal boss victories pass. Its later evacuation walk
  failure remains recorded; corrected assistance and second archive are pending.
  Historical r14
  completes the second-dungeon puzzles, absent-Rico alignment, normal Hammer
  escape and Mahanon-preparation Save/cold Continue. Its rare-item kill and
  the new second archive remain unverified.
- Elly's later Nisan evacuation adds one short street
  episode between the Anima expeditions. She directs two civilians along the
  existing cathedral road before the untouched Ramsus confrontation. The
  original opening heal remains; active reentry skips a duplicate heal.
  R16 verifies automatic arrival, ordinary control/menus and preserved records,
  but a resident stalls on its second blocking walk and leaves controls locked.
  The reviewed correction removes both second legs and uses the same single
  endpoints on reconstruction. Both revised orders and the original story
  continuation require fresh native acceptance.
- Mahanon's native wreck and Razael rooms become navigable investigations.
  The descent retains original preparation and member selection; Citan's
  computer records are requested by the player before the native interruption.
  Original Deus, Grahf, capture and private scenes remain in place. No extra
  battle floor or new encounter table is added. The r5 route and r6 arrival
  framing pass within their documented bounds.
- Elly's complete native farewell leads to a playable Shevat dock departure,
  then the untouched Golgoda flyover, rescue battle and capture. No new party,
  Gear, reward or saved chapter word is introduced. Historical R17 passes
  automatic arrival, walking, menus/Save off, repeated Not yet and Yes through
  original657/619 rescue/capture. Genuine619 Save and fresh Sony619/6 Continue
  preserve all11 characters,20 Gears, inventory and32 chapter words exactly.
  Latest-composition regression remains separate.
- After the complete original devastation account and council, Citan can check
  on the sister and children in a native refuge room. Fei has already been
  recovered and placed into carbonite. Optional conversations and departure
  return to the original Dan/Midori scene; the retrieval remains narrated.
  No awake Fei, cure, reward, healing or new saved word is added. Source/control
  qualification passes. Initial story entry and the genuine saved aftermath
  have separate original cleanup exits; both now share the same new handoff.
  R19 earned cold13 passes complete49..80/council/movie, its own cleanup,
  automatic camera, all six NPC orders, walking, menu views/Save off, three
  Not yet choices and Yes to original698. All records remain exact across49
  snapshots. One choice-panel capture discrepancy is retained in the receipt.
  The independent first-story0B82 course remains pending on the latest build.
- Complete Wiseman and the retrospective two-week account lead to a final
  search report and departure aboard Yggdrasil. Source/control tests cover
  both report orders, repeats and doorway departure. Historical R17 observes
  automatic121 arrival, walking, Save-disabled File, Sigurd-first report,
  first Not yet and Yes through original Elements to108;27 compared scenes
  preserve records. Its Sigurd portrait fails in report/choice rendering and
  is under review. Operator-first, repeated Not yet and physical-door native
  acceptance remain pending. This covers a final day, not two weeks of travel.
- First Merkava gains six isolated retail-map clones with native lifts, laser
  hazards, normal Gear encounters and the original repair device. Original
  Wiseman/Elements scenes precede the course; original core, Ramsus/Miang and
  revelation scenes follow it. The final dungeon and its unique rewards remain
  separate. R7's entrance-save experiment failed its return-location check;
  the corrected source enables saving only at the visible native Cube.
  The first visit deploys three original bridge groups in its private state,
  creating a two-lift route through the western gallery. Native model and
  controller checks pass. Exact r9 traverses the configured course with native
  combat and both lifts, then saves/loads at the entrance and original core.
  R9 also defeats both normal bosses and completes original aftermath Save/cold
  Continue, preserving all character/inventory/chapter records and each Gear's
  first0xA0 bytes; two trailing Gear bytes change0→2. Optional repair service
  and eastern gallery remain separate checks.

The original title, initial GameState and worldmap remain. Whole standalone
field/battle overlays are not imported. Normal encounters, rewards and character
progression are selected; double XP, one-hit mode and encounter suppression are
off. Implementation and native instruction tests do not establish an
uninterrupted campaign playthrough. Build/emulator evidence is recorded under
`work/campaign-20261023/`.

## Remaining Disc 2 work

The original Taura recovery already connects controllable laboratory, forest,
living-room and Cube areas with its care, briefing and mission-split scenes.
Checked retail scripts support preserving that hub. Exact r8 native testing
passes waking control, care, forest return, native Cube Save3, fresh Sony
Continue, briefing and the original mission split. The original Mahanon
preparation area also already has control and a Cube. No mandatory replacement
hub or extra supply grant is planned.

The [restoration plan](../modules/definitive/content/disc2_restoration_plan.json)
records 24 major segments, original field/block locators, source hashes,
knowledge constraints and unfinished work. Its native scan covered all 768 field
slots and 6,154 stored blocks without parse errors. Stored text alone does not
establish reachability.

Existing Anima dungeons, Snowfield, Lighthouse, optional areas and the final
Deus dungeon must retain their original outcomes. Major new playable work remains
in later relief/travel, expedition approaches and final-assault operations.
The original Fei retrieval remains narrated; new refuge first-story and final-
candidate regression remain pending. The first Merkava course has bounded native
acceptance; final-candidate campaign regression remains pending.
The first-mutation incident has complete bounded r12 behavior/compatibility
checks and passing r13 automatic-camera checks. Its brief assistance
and shelter handoff preserve the native private-scene chain and later
Soylent/treatment discoveries. The historical r9 Merkava course, both normal
bosses, aftermath and native saving/cold Continue also pass. Exact historical
r13 separately passes the eastern gallery, native lifts, free repair, reentry
and repeat service after a genuine Cube Save and cold Continue.
The new Nisan visit uses checked Disc 1 assets in ten verified Disc 2 placeholder
resources. The bounded Mahanon adapter changes two native rooms; it does not
establish a complete campaign playthrough or restore unseen developer content.

Keep this reveal order: successful Mass Driver delivery, first mutations,
Soylent/Nisan, Anima, Cain/Gaetia/Mahanon, Golgoda, Merkava, Fei's identity and the
final coalition. Private antagonist scenes and historical memories retain their
original place. Mass Driver rockets remain recoverable for the later assault.
Soylent's original-story entry, saving and completion passed on exact r3;
later candidate changes require their own acceptance.
Connective scenes are reconstruction choices; no surviving complete developer
specification has been established.

## Weight

Gear weight already affects native agility/ATB. The selected body-weight rule
uses each character's retail starting weight as the neutral point. Gaining
weight increases physical Attack and slows readiness; losing weight does the
reverse. Native weight items, meals and saved weight feed the rule. Every
character's original starting Attack and speed remain neutral.

The change is capped at 20% physical Attack and ten readiness ticks in either
direction. A native 4.4 lb change gives 2% Attack and one tick; integer damage
rounding still applies. The readiness floor keeps the native random adjustment
from producing a zero countdown. Gear and enemy paths retain their native
rules. The Bulimy gain-cap correction also applies when selecting body-weight
combat independently of other bug fixes.

This is the user's requested new design. An original developer body-weight
combat formula has not been established. A fresh native Disc1 run has now
obtained the Bird Egg, given it to Yui, completed the original dinner and
saved normally. A cold Sony-BIOS Continue preserves Fei's change from
26/50/0 to 26/60/0, with every other character's weight unchanged. An ordinary
post-meal battle, a visible physical hit and a second native Save also passed.
This proves the live path operates; it is not a controlled damage/ATB comparison.
The four weight items were not acquired in that route and retain CPU coverage.

## Acceptance

Native CPU cases reproduce specific retail defects and execute their repairs.
Color tests model R3000 load/branch delays. Allocation tests verify payloads,
sector parity and preservation. Campaign state tests exercise handoffs,
previous-field selection and live state preservation. Emulator acceptance must
also cover New Game, ordinary Continue, mission entry/completion, native saving,
disc change and later story progression. This document does not claim a
complete restored Disc 2 or whole-game playthrough.

Finite r2/r3 checks cover original New Game and green field/battle labels,
ordinary story entry into both missions, normal Mass Driver encounters and its
36,000 HP Guardian, launch film, Gear recovery and original 617→618 return. A
native Cube Save cold-loads on the next candidate with all 11 character records,
inventory and both mission banks identical. Exact r3 Soylent passes its full
route, normal clinic/Sufal fights, both two-/four-Cube patrol victories, genuine Ward
Save/cold Continue and full original mercy/Sophia/618 aftermath. Its mandatory
clinic call displays in an uninterrupted 75,740-frame Sony run; repeated PCSX
checkpoint restores produced an isolated visual artifact, not a proven source
defect.

Historical r5 checks also display all nine relocated Mass Driver TIMs, all seven video
clips with 18 caption pages, both arcade renderers and normal return controls.
Native first-Deus HP-halving playback and victory now continue through original
Mahanon/Golgoda/Gazel aftermath to 618/4, GP127 on r5. Nisan's r5 care, gallery,
cloister, portrait, Save and ordinary departure lead through Cain/Gazel to the
original Anima introduction and Gear field 628. R6 passes all three Mahanon
arrivals. R7 verifies Nisan's camera correction, normal Sufal aftermath entry,
worker-first care, native Save/Finished and fresh card-only Continue. The r7
Merkava save-return failure remains documented; r9 passes the corrected course,
both Cube saves/cold Continues, both normal bosses and original aftermath save.
R13 passes automatic Nortune/inn camera regressions after r12's functional full
routes and retained visual failures. R5 through r12 remain bound to their own
media identities.
Historical r6 also passes the actual disc prompt, native tray swap, complete
Disc 2 allocation-table reload and cold Continue from the genuine end-disc
Save. A complete Disc 2 or whole-game pass remains pending. No activation or
new publication is claimed. The
[acceptance record](campaign-native-acceptance.md) links exact evidence and
remaining limits; receipts retain their original runtime status.

## Late rocket recovery

The campaign now composes an authored two-room Mass Driver salvage before the
original coalition briefing. Bart and Citan prepare a loading passage, inspect
reserve stock and dispatch the solid rockets. The hall has normal on-foot
encounters; the original briefing, precise assault timings, movies and Gear
upgrades remain native. The earlier33-room mission and protected memory scene
are unchanged. [Implementation and limits](../modules/definitive/docs/assault-preparation.md)
separate source qualification from pending native traversal, combat and Save
acceptance. This episode covers rocket recovery; the narrated angel screening
and assault remain separate restoration work.

The separate historical R17 reverse-order course now completes operator-first
report, normal Status/Items/Gear views, three Not yet choices with walking,
physical-door Yes and the original Elements-to108 continuation. Its
41-check/26-capture receipt preserves all compared records and the earned
619 card exactly: work/campaign-20261023/native-r17-search-reverse-course.json.
It reproduces the missing Sigurd portrait after postponement. The reviewed
correction now restores his portrait before speaking and after Not yet;
48 native CPU courses and exact byte-preservation checks pass. Rendering
on the next immutable build remains pending; historical failures are retained.

Latest QA, 2026-10-24: R22 passes both evacuation orders, normal Elements/GElements, the corrected late Mass Driver encounter, automatic magazine framing, original failed-assault continuation, and genuine641/687 Save with fresh Sony Continue. The late loading console remains visually defective; its reviewed local mesh repair still needs new-media testing. A separately gated, source-reviewed assault interception is being integrated before the existing movies.

The original final dungeon now has a genuine709 Save and fresh Continue with all character and Gear records exact. The normal support-boss, Deus and ending course remains in progress. Whole-game and full Disc2 completion remain unclaimed.

R20 closes its paired build, actual423/279-resource/raw-XA/boot comparison and
configured DuckStation boot with1,435 tests/two skips passing in1106.550s.
The corrected search121 passes301 real-emulator assertions,39 bound captures
and31 full record comparisons across both fresh report orders, repeated
Not yet, menus, portraits and physical departure to original Elements/108.
See work/campaign-20261023/native-r20-search-live/search-r20-native-verification.json.
R19 normal first-Anima wins, B-first assistance, full original confrontation,
second archive and genuine641 Save/cold pass with exact saved records; the
guide's unnamed line inherited Elly's portrait. R19/R20 refuge repeats similarly
inherited Citan's portrait. Four reviewed FE0DFC80 clears now correct only
those unnamed lines.35 canonical regressions and54 native-consumer cases
pass; independent proof preserves every other emitted byte except required
relocations. Actual corrected119/122 rendering remains pending on R21.
The late Mass Driver123/124 traversal and original final-Deus/ending native
courses remain in progress; no complete-game or final-release claim is made.

R21 closes its paired build, actual media comparison and configured boot with
1,437 tests/two skips passing. The corrected refuge122 passes309 native
assertions,56 captures and37 full record comparisons: all six resident
orders, unnamed portraits, Citan replies, menus, postponement and original
698 continuation. Its genuine cold card retains two documented Gear tail
differences; full20Gear Save/cold byte equality is not claimed.
R20 recovery123/124 passes202 bounded native assertions,38 captures and25
record comparisons from a genuine Wave card, normal Grahf win, original
669 revelation, both rooms and choices, original294/6187, native687 Save
and fresh R21 Continue with completion15 retained. Only private card block1
changes; all original directories/source cards remain intact. Two native
Gear12/13 tail bytes reset2to0 on cold load; other saved records match.
That authored encounter has a confirmed formation failure: its third
enemy occupies arena17 position2, unavailable to the two foot attackers.
Two enemies were defeated and normal Escape succeeded; no victory claim.
The reviewed repair moves only that enemy to position0 with a distinct
native ordinal, preserving all three enemies, stats, AI and rewards.
The console moves to0,-900/yaw-1024 and magazine entry camera changes0to4.
Private and independent21-test runs, actual native target/matrix/placement
fixtures and inverse whole-binary proofs pass;21 promoted canonical tests
pass in60.789s. Corrected normal victory, rendering, console access and
automatic magazine camera require a fresh R22 gameplay course.
See work/campaign-20261023/native-r20-assault-live/
genuine-course-save-cold-verification.json and assault-console-independent-review/.
The first-story refuge route is functional on R20, with its missed exact
B82 snapshot retained. Corrected119 A-first assistance is still running.
The original final dungeon has genuine703 Save/cold acceptance; its
remaining puzzles, final bosses and ending remain in progress. Remaining
assault narration and optional areas remain separate restoration/audit
gaps. No whole-game, final-release, activation or publication claim.
