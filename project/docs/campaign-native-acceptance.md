# Campaign native acceptance — October 24, 2026

These are finite checks of named campaign images, using Sony firmware and
ordinary game inputs. They do not establish a complete Disc 1/Disc 2 playthrough,
an entirely restored Disc 2, or that every item and status is correct. No new
activation or public release is established by this record.

R17's paired build, isolated DuckStation boot and saved full regression result
pass:1,375 tests, two skips,991.370seconds. All46 reviewed source hashes match.
Independent checks verify both final images and the exact new120/121 resources
and original617/618 hooks. The original test terminal's exit code is unavailable;
the preserved complete unittest `OK` summary is the pass basis. Historical
120 and partial121 native observations are recorded below. See the
[freeze completion](../work/campaign-20261023/campaign-r17-freeze-completion.json).

R18's paired build, complete resource/raw-XA/native-boot comparison and isolated
configured boot pass. Its full suite passes1,406 tests with two skips in973.129
seconds; terminal and saved exit codes are zero, and all55 source hashes match.
The [completion receipt](../work/campaign-20261023/campaign-r18-freeze-completion.json)
retains the two known story blockers instead of marking gameplay complete.

The repaired Frame HP30 field menu passes62 native assertions across two fresh
Sony boots: ordinary held-part equip,1180fuel display/deduction, capped healing
13221 to17700, cancellation and genuine Save/card-only Continue. All11 character
records,20 Gears, inventory and chapter words match exactly across Save/cold.
The [native receipt](../work/campaign-20261023/native-r18-framehp-live/framehp-r18-native-save-cold-verification.json)
distinguishes the capped heal from an unclipped amount and other tiers' CPU-only
coverage. No transient Finished-popup capture is claimed.

Historical R16 also passes both normal first-Anima bosses and original618/2
handoff. Its later119 resident B walk stalls for1100 observed frames before
unlock, so the evacuation is unaccepted. The reviewed correction removes that
second leg for both residents. R18's separate saved618/13 aftermath bypasses
122 through0E7F; the reviewed supplement redirects it to the existing0B82
wrapper after the complete original child and its own cleanup. The119
correction still needs new-media acceptance. R19 earned cold13 now passes the
refuge route; the separate first-story0B82 course remains pending on the latest
candidate. The original private CPU cleanup fixture used homogeneous low11
frame bits07FF/locks0; the actual native full frame word is F7FF, retaining
upper F000. That fixture did not qualify arbitrary masks. Strong canonical
tests independently qualify the actual character-bit consumers.

Historical R17 completes normal Deus40000 to0 with all three party Gears
alive, the scripted Grahf loss, pendant sequence and complete617 farewell.
New120 then passes automatic arrival, walking, ordinary menus with Save off,
repeated Not yet and Yes into unchanged657/619 rescue/capture. A genuine619
Save and fresh Sony619/6 Continue preserve all11 character records,20 Gears,
300 inventory bytes and32 chapter words exactly. The
[47-check,30-capture receipt](../work/campaign-20261023/native-r17-golgoda-course-progress.json)
binds this result to R17, not the latest composition.

The same R17 receipt observes121 automatic arrival, walking, File Save off,
Sigurd-first report, first Not yet and Yes through original Elements to108.
All27 compared scenes preserve the complete records. The attempted second
Not yet selected Yes; operator-first, repeated Not yet and physical-door
acceptance remain pending. Sigurd's requested portrait fails in the captured
report/choices: native FC15 overwrites NPC12's portrait. Its correction remains
under review; this is not final121 presentation acceptance. A separate reverse-
order follow-up is still pending and contributes no further result here.

Exact R19 earned618/13 Continue completes original49..80, council and movie6,
then its own original cleanup at0E7F before the new122 Citan-only refuge.
Automatic camera4, ordinary walking, all six NPC conversation orders, menu
views with Save off, three Not yet choices and Yes to unchanged698/0 pass.
All11 character records,20 Gears, inventory and32 chapter words remain byte
exact across49 snapshots; the private input card is unchanged. The
[350-check,48-capture receipt](../work/campaign-20261023/native-r19-refuge-live/earned-cold13-refuge-native-verification.json)
was independently rerun. One choice capture lacks its panel despite active
choice logic; later immediate and post-walk openings render, and all three
Not yet choices return control. No persistent display defect or first-story
0B82 acceptance is inferred. That separate genuine preboss course remains
pending on the latest candidate.

Evidence remains bound to its exact media hashes. R5 through r8 are historical
relative to the working sources. Nisan's corrected first-arrival and cold-load
camera passes on r7. Native r7 Merkava testing exposed an entrance save-return
error; the corrected entrance menu disables saving and retains the real Cube.
R8 verifies the repaired immunity-item grants and the original Taura hub.
The r9 configured Merkava course, both normal bosses, original aftermath and
native saves/cold Continues pass. R13 separately verifies the optional repair,
eastern gallery, reentry and repeat service within its documented scope.
R10's Nortune route reaches the original battle and Soylent, but its city
overview obscures the on-foot cast. That failed presentation check blocks
chapter acceptance until corrected on new media.
R11 makes the cast visible but exposes miniature city proportions; its rescue
scene also repeatedly locks movement after the opening. Both failures are
preserved and require fixes and new-media acceptance.

## Completed observations

| Coverage | Candidate and native result | Evidence |
| --- | --- | --- |
| Green speaker names | Fresh r3 Disc 1 New Game: both opening battle labels and later field labels are green; ordinary body text remains white. Menus and page advances work. This is presentation sampling, not native execution of every stored line. | [Green ledger](../work/campaign-20261023/native-r3-disc1/green-native-verification.json) |
| Body weight | Fresh r3 Disc 1: legitimate food changes Fei's mutable weight byte 50→60; native Save and cold Sony Continue retain the change. A post-meal field battle and a second native Save pass. | [Food/weight ledger](../work/campaign-20261023/native-r3-disc1/body-food-native-verification.json) |
| Mass Driver story route | R2/r3: original story entry, live Elly/Emeralda, ordinary encounters, normal 36,000 HP Guardian victory, launch film, Gear recovery and original 617→618 continuation. | [Route ledger](../work/campaign-20261023/native-mass-driver-acceptance.json) |
| Mass Driver saving | Genuine Cube 725 Save on r2, then fresh Sony card-only Continue on r3, preserves all 11 character records, inventory and chapter banks. | [Save/Continue ledger](../work/campaign-20261023/native-mass-driver-save-continue.json) |
| Soylent complete route | Exact r3: original 673 scene→623, clinic/security, credentials, Quarantine, both service annexes, real tone input, Sorting/Core/Meld, normal Sufal victory and full original mercy/Sophia/618 aftermath. Both natural two- and four-Cube patrol formations are defeated. | [Route ledger](../work/campaign-20261023/native-r3-soylent/soylent-native-entry-clinic-ledger.json) |
| Soylent saving | Exact r3: genuine Ward 590 Save, wholly fresh Sony boot and native Continue restore the party and separate mission banks. Original cards remain unchanged. | Same Soylent ledger; [readable result](../work/campaign-20261023/native-r3-soylent/soylent-native-route-result.md) |
| Mass Driver optional media | Exact historical r5: all seven relocated stills and 18 caption pages play; both arcade textures render. NUKE and Missile Command respond to their controls and return to the normal room camera, walking and menu. | [Media ledger](../work/campaign-20261023/native-r5-md-terminals/native-optional-media-ledger.json) |
| First Deus camera guard and Mahanon continuation | Historical r5: native HP-halving playback repeats 40,000→20,000→10,000→5,000 without hanging, then normal combat wins. Protected aftermath reaches original 618/4, GP127 through Golgoda, scripted Grahf defeat and Gazel scenes. Systematic camera-angle regression remains separate. | [Mahanon ledger](../work/campaign-20261023/native-r5-mahanon-live/mahanon-native-verification.json) |
| Nisan care and departure | Historical r5: cold Continue from a genuine r4 Cube Save preserves all 11 characters, 20 Gears, inventory and chapter words. Patient-first care, gallery, all three cloister lines, portrait, Cube Save and No/Yes departure work; original Cain/Gazel scenes and Anima introduction lead to Gear field 628. | [Nisan ledger](../work/campaign-20261023/native-nisan-acceptance.json) |
| Mahanon arrival framing | Exact r6: two fresh Sony boots display all three actual wreck arrivals, including the original story entrance, native member-change reload and cold Continue. The lead and followers remain visible and controllable. | [Framing ledger](../work/campaign-20261023/native-r6-mahanon-live/mahanon-framing-native-verification.json) |
| Nisan post-care Continue | Historical r6: fresh Sony Continue preserves records and completed care, but the roof hides the care area. This failed visual check is retained; r7 verifies its correction. | [R6 failure ledger](../work/campaign-20261023/native-r6-nisan-postcare-acceptance.json) |
| Nisan camera, alternate care order and saving | Exact r7: genuine original No07→normal Sufal victory→original mercy/Sophia→618/1→95/0. The first-arrival camera is clear. Worker-first care, native Cube Save with Finished, fresh Sony Continue and the completed patient branch pass. All 11 characters, 20 Gears, inventory and 24 chapter words survive saving/loading exactly. An older genuine r5 post-care save also cold-loads correctly. | [R7 Nisan ledger](../work/campaign-20261023/native-r7-nisan-acceptance.json) |
| Disc change and end-disc saving | Historical r6: genuine No03→Grahf/Executioner victory→native Shot Down! Save→INSERT DISC2. Native tray open/index1/close loads the original Disc 2 opening. A separate fresh Sony boot from that saved card repeats the handoff. All 4,147 live FAT records, including allocated 2553–2561, match Disc 2; all character, Gear, inventory and campaign records match between the two continuations. | [Disc-change ledger](../work/campaign-20261023/native-r6-disc-swap/disc-swap-native-verification.json) |
| Original Taura recovery, saving and mission split | Exact r8, two completed fresh Sony runs: original dreams, waking control, care, forest return, real Cube Save3 and card-only Continue pass. All 11 characters, 20 Gears, inventory and 24 chapter words match after loading. The original briefing, emissary, upgrade, Elly/Citan/Emeralda farewell and private scenes reach273/8. | [R8 Taura ledger](../work/campaign-20261023/native-r8-taura-acceptance.json) |
| Repaired status-item acquisition and use | Exact r8: buy Physimentsol, Igissol and Aegissol from native shop36; ordinary on-foot targeting and consumption work. Igissol grants PHY immunity3F7C; Aegissol grants MNT immunityFFFE without erasing PHY protection. A normal escape commits quantity1 each. No active ailment was present for the Physimentsol use. | [R8 item ledger](../work/campaign-20261023/native-r8-consumables-live/consumable-native-verification.json) |
| Nortune route and failed city framing | Exact r10: genuine Save11 Continue, ordinary movement, boarding/operation cancellation, native Save-disabled menus, bridge return/reboarding and original198/8 handoff work. Normal15,000HP battle victory reaches GP0102, native final BartGear12 cleanup, private673/1 and Soylent623 control. All character/Gear/inventory records remain exact before the native event. City114's whole-city camera obscures Fei and NPCs; chapter acceptance fails. | [R10 boundary and failure ledger](../work/campaign-20261023/native-r10-nortune-boundary-verification.json) |
| First Merkava course and both Cube saves | Exact r9: genuine No13→original Wiseman/Elements→entrance108, normal member change, Gear encounters and native healing, laser descent, both configured bridges/lifts and western gallery reach original709. Fresh Sony card-only Continues at108/2 and709/2 preserve all character/Gear/inventory records and24chapter words. Original final-mazeE6/E8 stay zero. Original bosses/private aftermath and optional repair remain separate. | [R9 course ledger](../work/campaign-20261023/native-r9-merkava-live/merkava-r9-native-course-verification.json) |
| Nortune proportions and first-response control failure | Exact r11: fresh Sony Continue from genuine post-Mass-Driver Save11, approach/bridge, original transformation, normal15,000HP victory and complete mutation cleanup reach116/0 atGP0102. The approach uses miniature city scenery at human scale, and rescue director slot1 repeatedly locks walking/menu after its opening. Neither chapter is accepted. | [R11 failure ledger](../work/campaign-20261023/native-r11-response-failure-verification.json) |
| Merkava core bosses, aftermath and saving | Exact r9: normal30,000HP Amphysvena and25,000HP Opiomorph defeated with held equipment and native tactics. Original revelation/aftermath reaches618/5 GP0136; native Save Finished and fresh Sony Continue618/13 pass. Character/inventory/chapter records are exact; two trailing Gear bytes change0→2, with each Gear's first0xA0 bytes exact. First tactical loss retained. | [R9 boss/aftermath ledger](../work/campaign-20261023/native-r9-merkava-live/merkava-r9-native-boss-aftermath-verification.json) |
| Merkava optional gallery and repair | Exact r13 historical candidate: native108/2 Cube Save and fresh Sony Continue, normal encounters, eastern112 gallery, native lifts, repair94, reentry and repeat service pass. All20 Gears reach native maximum HP/fuel; only12 HP/fuel bytes change on first repair, zero on repeat. Gold, all character/weight records, inventory and protected chapter state stay exact across service. A prior tactical loss and aborted host attempt are retained separately. | [R13 optional-route ledger](../work/campaign-20261023/native-r13-merkava-optional/native-optional-merkava-acceptance.json) |
| First-response original-save compatibility | Exact r12: original No06, normal battle/cleanup, all help/departure choices, premature-door reminders, patient/attendant dialogue, transport/backtracking, original273/9 and673/1 reach Soylent623. All character/Gear/inventory records remain exact. Inn's automatic camera4 fails; four native rotation matrices qualify6. | [R12 original-save ledger](../work/campaign-20261023/native-r12-mutation-compat/mutation-native-verification.json) |
| Post-Mass-Driver Nortune and first response | Exact r12: genuine post-MD Save11, both Nortune choices, escort fade, bridge return, normal15,000HP victory, full mutation cleanup, patient help/handoff, Stay/reentry and original private scenes reach Soylent623 with walking/menu. Completed MD state and all response-route character/Gear/inventory records remain exact. Automatic street1/inn4 cameras fail; manually selected native4/6 are clear. | [R12 post-MD ledger](../work/campaign-20261023/native-r12-post-md-response-verification.json) |
| Mass Driver first-story Nortune entry | Exact r12: one uninterrupted Sony boot from genuine Cube725 save, normal36,000HP Guardian victory with both Gears surviving, protected728 memory, full launch film and native recovery617 reach618/0 then114 control. Native call return0736 distinguishes first hook0740 from coldSave11 return0DBA/hook0DC4. Automatic street1 framing remains failed. | [R12 first-story ledger](../work/campaign-20261023/native-r12-md-first-story/native-first-story-acceptance.json) |
| Automatic Nortune arrival and return views | Exact r13: genuine post-MD Save11 Continue, ordinary escort/boarding,115 bridge arrival and physical return114/1 pass. Both automatic camera4 views clearly frame Fei and the street; walking and menu open/close work. No camera-button input, state import or RAM edits; all character/Gear/inventory records and earlier chapter banks remain exact. | [R13 street ledger](../work/campaign-20261023/native-r13-street-verification.json) |
| Automatic inn view and original-save compatibility | Exact r13: original No06 through normal battle/full native cleanup, patient help, first117 entry, patient dialogue, normal menu, attendant handoff, Stay116/6, reentry117 and Yes273/9 pass. First/reentry camera6 is automatic, with no L1/R1 input. Full response-route records and old chapter banks remain exact. | [R13 response ledger](../work/campaign-20261023/native-r13-mutation-compat/mutation-native-verification.json) |

The Soylent ledger SHA256 is
`45c00a1a19f74b98e41161ba6a3f317f9287b6f3cd14c9759e28dfdf1ce72f66`.
The Mass Driver optional-media ledger SHA256 is
`651f999635cf0884c3493aeadf1de2bf0c734cb4884c43d283971d17a2d2596a`.
Their reports retain individual media, source-card, input, frame and checkpoint
identities. Private emulator checkpoints are never transferred between images.

## Mechanics limits

Native CPU cases reproduce and repair the isolated Billy ammunition, Charger,
Def Up, Gear-shop Ether-amplifier, Deus camera and Bulimy cap defects. Tooltip
corrections follow audited native effects. Ordinary campaign battles exercise
the composed overlay, but do not replace controlled runtime cases for every
repair, ammunition change, accessory, status, immunity or item.

Physimentsol and three accessory-description repairs first enter r7. Igissol
and Aegissol protection repairs postdate r7. Their [native CPU and composition
checks](definitive/consumable-verification.md) pass. The exact r8 item run above
adds actual acquisition, targeting, consumption and immunity grants. A live
combined-ailment cure and enemy status-rejection case remain separate; neither
was observed in that run. These items retain native battle-only availability.

The requested body-weight curve is an authored optional design, separate from
retail repairs. Its per-character formula, Gear/enemy bypasses and composition
have native instruction coverage. The food route proves real acquisition,
weight display, card persistence and post-meal battle operation. Its damage and
ATB observations do not form a controlled before/after comparison. The four
weight items were not acquired in that route; their effects retain CPU evidence.

## Current work

Historical r13's native naming test now passes: genuine snowfield card,
ordinary Yggdrasil travel, native Gear15/name26 `Boss` input and commit,
reopened rendering, bridge Cube Save, fresh Sony Continue and Gear-status
rendering. The two clean runs total47,545 frames. All11 character records,
20 Gear records, inventory and28 chapter words match across the load;
all31 name strings agree. Nontext name-record tails are retained as raw
deltas rather than claimed equal. See the
[acceptance receipt](../work/campaign-20261023/native-naming-save-cold-acceptance.json).

Historical r14's original second-Anima course also passes within its stated
compatibility scope: all original stone, pit, ceiling and water puzzles,
genuine642/650 Cube saves, absent-Rico alignment, normal Hammer escape,
original515/273/617 aftermath and genuine303 Save/cold Continue. Its
[383-check receipt](../work/campaign-20261023/native-r14-anima2-reboot-live/anima2-r14-native-course-verification.json)
binds58 captures and46 original route pins. Two normal tactical losses are
preserved. This does not exercise the new second archive or establish the
rare-item Hammer kill.

Exact r16 builds both discs, passes1,343 tests(two skips), canonical fresh
bindings, isolated configured DuckStation boot and actual completed-media
comparison. All38 frozen reviewed sources remain exact at suite completion.
Its new Elly evacuation remains native pending; original first-Anima puzzles,
numeric cross, real Save/cold Continue and absent-Billy alignment pass while
normal boss retries continue. The
[freeze completion](../work/campaign-20261023/campaign-r16-freeze-completion.json)
separates those results from whole-game acceptance. R17 adds reviewed Golgoda
departure and final-search-report scenes. Their subsequent bounded native
observations and the remaining121 portrait/choice limits are recorded above.

Nisan and Mahanon have bounded historical r5 routes, followed by the r6/r7
checks above. First Merkava's r7 story entry and record preservation pass, but
its entrance Save0 experiment incorrectly resumes at Cube2. [That failure and
its boundaries](../work/campaign-20261023/native-r7-merkava-live/merkava-r7-boundary-verification.json)
remain recorded. The corrected source disables entrance saving, preserves the
visible Cube and member reload. Exact r9 now passes the full configured course,
both lifts and both Cube Save/cold Continues. The subsequent boss/aftermath
verifier passes55 assertions with31 hashed captures, including both normal
victories and the original aftermath Save/cold Continue. Optional repair94 and
eastern gallery112 remain pending; full-movie visual inspection is not claimed.
Arcade victories and high-score persistence were not part of the relocated-image
check.

The r9 two-disc build, exact media preflight and isolated real DuckStation boot
pass. Its complete regression suite passes 1,279 tests with two skips
(871.459 seconds); this does not certify its full native course. An earlier
overnight test run and Taura cold session were interrupted and are excluded
from the completed results.

The r10 two-disc build, exact preflight and isolated real DuckStation boot
also pass. Its complete suite passes1,291 tests with two skips in843.690 seconds.
The separate native run contains57,270 frames from one fresh Sony boot and
no CPU-state import or game-RAM changes. Its city-framing failure remains
recorded despite the automated checks passing.

R11 also passes its paired-disc build, exact preflight, isolated real
DuckStation boot and complete suite:1,304 tests with two skips in952.517seconds.
All23 reviewed source hashes match after the suite. Its independent native
run contains38,420 frames,23.375CPU seconds, one fresh Sony boot, no state
import and no game-RAM edits. It confirms both failures above. The movement
bug was also independently reproduced from an original retail Save11 card
without prior Mass Driver state.

The next source revision replaces the miniature approach with a checked
Disc1 Nortune street and gives both rescue directors a persistent unlocked
idle loop. It also adds the [one-byte naming correction](definitive/naming-verification.md).
R12 verifies the movement fix through the complete episode on both original
No06 and the genuine post-MD Save11. Its automatic street1 and inn4 views
remain failed presentation checks. Native eight-angle comparisons qualify
street4 and inn6 across the required approaches. Source corrections change
only two street-entry camera bytes and one inn-entry byte. The separate r13
runs above now verify automatic114/0,114/1 and117 first/reentry views. An
independent comparison of265 prepared resources confirms only0834/0840 change;
full composed1842 and every other resource remain exact to r12.

R12's paired-disc build, exact preflight, isolated real DuckStation boot and
complete suite pass:1,311 tests, two skips,1,177.926seconds. All30 frozen
source hashes match after the suite. Its two completed rescue runs contain
86,670 and93,220 frames from fresh Sony boots with no RAM edits/state imports.
Both preserve their input/export cards. Naming-screen UI/save acceptance
remains pending despite the installed one-byte correction on both discs.

R13 passes its paired-disc build, exact preflight, isolated real DuckStation
boot and complete suite:1,312 tests, two skips,1,001.723seconds. All30 frozen
source hashes match at suite completion. Its bounded street and response runs
contain12,880 and51,320 native frames, with fresh Sony boots and unchanged
input/export cards. The [freeze completion receipt](../work/campaign-20261023/campaign-r13-freeze-completion.json)
retains exact source/media/report identities before further implementation.
The native naming-screen/save check is still in progress. These observations
do not promote the project receipt's gameplay status or activate the build.

R14 adds the two Anima historian visits. Its paired-disc build, exact
preflight, isolated configured DuckStation boot and complete suite pass:
1,323 tests, two skips,1,013.997seconds. All34 frozen source hashes match
at suite completion; the [suite receipt](../work/campaign-20261023/campaign-r14-suite-freeze-completion.json)
keeps this separate from native gameplay acceptance. Native first-arrival
testing exposes an obscured player, partly clipped scholar and mismatched
choice labels in the archive. Its [native ledger](../work/campaign-20261023/native-r14-anima1-live/archive-native-verification.json)
retains49 checked captures across three clean Sony boots: both reading orders,
menus/member reload, original628 handoff, services and genuine Cube Save/cold
Continue pass within their documented bounds. Two Gear-menu deltas revert
on cold Continue and remain unclassified. All eight native camera angles
qualify view2 and its approaches. The next source revision changes only the
two supported entry-camera bytes, four choice-range bytes and one leading
blank dialogue row. Corrected automatic-camera/choice acceptance and both
complete original Anima dungeon routes remain pending on that historical image.

R15 passes its paired-disc build, exact preflight, isolated configured
DuckStation boot and complete suite:1,325 tests, two skips,1,105.197seconds.
All34 reviewed source hashes match at suite completion. Its independent
built-asset comparison checks423 Disc1 and267 Disc2 staged files: only0842
changes, with the exact six script bytes and one blank choice row. The
[first-archive ledger](../work/campaign-20261023/native-r15-anima1-live/first-archive-progress.json)
verifies automatic entry/member-reload camera2, all three visible choice
outcomes, records/repeats, ordinary menus, Save-disabled File UI and the
original628 handoff. Genuine Cube Save and fresh Sony Continue preserve
all11 character records,20 Gears, inventory and28 chapter words. The two
clean boots contain47,560 frames and33 checked captures without camera
rotation, RAM edits or CPU-state import. The
[freeze completion](../work/campaign-20261023/campaign-r15-freeze-completion.json)
keeps these bounded results separate from both full original dungeon routes,
second archive and whole-game acceptance.

The [24-segment restoration plan](../modules/definitive/content/disc2_restoration_plan.json)
continues to record substantial unfinished Disc 2 work. Final-candidate disc
change regression, every later story path and a complete New Game-to-ending
campaign still require separate acceptance. Receipt runtime statuses are not
rewritten by these notes.

The next source revision adds authored rocket recovery before the original
coalition briefing. Its independent review fixes incoming294/618 continuation
guards and retains the exact five frozen gameplay assets. Canonical source
checks preserve the original scene and previously composed chapters. No new
media build or native acceptance follows from integration alone. Authentic669
entry, camera/prop/collider inspection, normal encounters/escape, menu return,
unchanged294/618 continuation and genuine surrounding Save/cold Continue remain
pending. See [the adapter's acceptance scope](../modules/definitive/docs/assault-preparation.md).

The separate historical R17 reverse-order course now completes operator-first
report, normal Status/Items/Gear views, three Not yet choices with walking,
physical-door Yes and the original Elements-to108 continuation. Its
41-check/26-capture receipt preserves all compared records and the earned
619 card exactly: work/campaign-20261023/native-r17-search-reverse-course.json.
It reproduces the missing Sigurd portrait after postponement. The reviewed
correction now restores his portrait before speaking and after Not yet;
48 native CPU courses and exact byte-preservation checks pass. Rendering
on the next immutable build remains pending; historical failures are retained.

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
