# Mass Driver finishing status

## V181 three-destination title — December 8, 2026

The user asked for the title they played on V169–V173: **Mass-Driver / Surface Soylent System / Mahanon**, with the Perfect Works name removed and no Continue, while content is still being tested and before it is merged into the main game. **V181 (`mass-driver-v181-destination-title-20261208`)** is V180 with that title. Mass-Driver starts the game; the other two rows are shown in the disabled palette and can't be selected. Saves can't be loaded from this title.

V174 had switched the standalone title to New Game / Continue / Sound because the destination title has no Continue. That native mode is kept in the code: `STANDALONE_NATIVE_TITLE = True` restores it, and the campaign and Soylent builds still use it. Title resources 2593 and 2599 are byte-identical to V173's; the title picture (1587) and title room (1586) never changed. A new test pins the standalone choice. All **474 profile tests pass** (one existing skip); the three prepared-content pins were updated for the 36-byte smaller title data.

The user also asked for a fourth row for Rico's story. Not done yet: the title code draws its rows from a three-entry table at `0x801EA1D4` with the count 3 in two places (`0x801C58F8` area and `0x801C5A80`), another menu's table follows it directly, the label strip (256 pixels) is full, and a fourth label needs a new font record. It needs on-screen checking, so it is deferred.

## V180 Guardian mechanics — December 7, 2026

The user asked for a boss fight the player has to work at, and chose two mechanics: self-repair and a rail countdown. Random encounters stay as they are. **V180 (`mass-driver-v180-guardian-mechanics-20261207`)** gives the Guardian a new battle script in its isolated enemy set 0x10. The format is documented in [the enemy AI notes](../../../docs/research/xenogears-enemy-ai-format.md); the script is `guardian_turn_script()` in `tools/xgguardian.py`.

- **Self-repair.** At the start of each Guardian turn, if the party dealt 4,000 damage or less since its previous turn, it restores 3,200 Gear HP, capped at 36,000. It has four repairs, so a party that can't keep up is slowed down, never locked out.
- **Rail countdown.** Every fifth Guardian turn it fires four attacks, re-picking a Gear target for each. On the fourth turn it does nothing, as a warning. The count repeats.
- Every other turn is the retail Pedestal: a coin flip between attack 0x35 and two 0x33 attacks, with the retail on-foot fallback.
- **Hint lines** before the fight (field 260 block 3): the control readout adds "Self-repair: online. / Rail capacitors: charging." Elly: "It can repair itself. We have to hit hard and not let up." Emeralda: "Emeralda hears it charging. When it goes quiet, big hit comes!"

The script fills the space of the seven unused Pedestal-set AI blocks, and all eight AI offsets point at it. The file size and the name table do not move. The definitive campaign builds the same Guardian and dialogue from this module.

Evidence: the game's own AI interpreter ran the new script turn by turn under Unicorn, on main RAM from the V88 Guardian battle capture (`work/enemy-ai-20261207/run_turns.py`). It repaired at 4,000 damage and not at 4,001, capped at maximum HP, stopped after four repairs, queued only the idle command on turn 4, queued four attacks and reset on turn 5, and used the on-foot fallback when no Gear could be targeted. The same harness reproduces retail Pedestal behaviour on the old file. This work also found that opcode 2F writes **maximum** Gear HP when b = 0; the decoder and notes were corrected. All **473 profile tests pass** (one existing skip). Three prepared-content pins were updated for the 200 bytes of new dialogue.

Pending, in-game on V180:

- the barrage plays all four attacks (retail Pedestal never queues more than two in a turn), and the idle turn reads as a warning;
- the repairs work in a real fight. Enemy HP isn't shown; DuckStation's memory viewer shows the Guardian's current Gear HP as a u32 at `0x800CD23C` (slot 3, record +0x104);
- whether 4,000 damage per round is the right bar for Elly (52) and Emeralda (49) in Vierge and Crescens;
- pagination of the new pre-fight pages.

## V178 lore pass — December 7, 2026

The user approved six suggestions to make the dungeon a more lore-accurate stand-in for the segment the original game only narrated. **V178 (`mass-driver-v178-lore-pass-20261207`)** builds on V177. Script text: [the December 7 redraft](../../../docs/research/mass-driver-dialogue-redraft-2026-12-07.md).

1. **Emeralda's birthday memory** (train computer, field 397 block 0). A crew message about a fiftieth-birthday cake and candles. Emeralda recalls Kim putting many candles on a cake for her without her knowing why, from her Disc 2 dream monologue. The last service bulletin follows it.
2. **Rockets foreshadowing** (reserve magazine 5). Elly: "Still... those rockets could fly again someday. For something better." The final assault uses the Mass Driver's rockets, and the magazines already leave them intact and recoverable.
3. **Initials M.H.** (Miang Hawwa) on the Adviser's Office transfer order (Materials Control, 374 block 8) and the Directive 0320 revision (Defense Archive, 394 block 20). No record names her. "Adviser's signature on release: none." is unchanged. Central Control's "The archives name Miang" is in dormant block 33, so nothing on screen contradicts the initials.
4. **Elly's narration as bookends**, written as her name tag without quotation marks, in the style of the original Disc 2 narration from The Chair. Opening (361 block 0): "Beneath the ruins of Zeboim lay the Mass Driver." followed by the original line "a graveyard for a race of people who destroyed each other over pride and arrogance." Closing (end of Central Control block 35): the capsule climbs out of sight, the Limiter would fall away, "That was all we wanted." Block 35 is the last dialogue before the field exits, and Central Control's script is pinned with the protected scene, so the closing narration is part of that block rather than a new scene.
5. **Stairwell contamination scan reconnected** on the upper door of both source-375 stair connectors (fields 375 and 723). The retail stairwell from Deep Sea Girl (1356) asked for a local safety scan, then a reset at another terminal. V173–V177 bypassed it with a pointer edit to the door-open code. V178 restores the retail X entry and applies three size-preserving byte patches (`STAIRWELL_SAFETY_SCAN_EDITS`). The door now shows a containment alert and the retail Begin scan / Cancel choice. A completed scan reports no contamination, returns control and runs the same hardened door-open branch as V177. Cancel shows "SAFETY CLEARANCE NEEDED" and returns control. The retail write to story word 0x014E, the game-progress test and the terminal lock (dialogue 0, now unreachable) are bypassed. No persistent bit is free in Mass Driver's state words (see `shared/resources.json`), so the scan is stateless and repeats on each upward passage; the text is cut to three windows.
6. **Krelian's virus, hinted only.** Citan's adjustment shows "CAPSULE PROGRAM CHECK / Routines on manifest: 212 / Routines loaded: 213". Citan pauses ("...Hm."), Elly asks, and he says it is nothing. Nobody names the extra routine. Krelian's disclosure stays after the delivery, as in the original chapter 57.

Central Control's whole-file and bundle pins were re-pinned again for block 35. Protected blocks 21–34 and 36, the Central Control script and the protected-scene hash test are unchanged. All **456 profile tests pass** (one existing skip). The stairwell tests now assert the scan bytes, and that the retail state write is absent.

Pending: in-game acceptance on V178, especially the stairwell scan's choice handling (Begin scan, Cancel, and backing out of the choice) on both stair connectors, plus pagination of the new pages.

## V177 dialogue and terminal redraft — December 7, 2026

The user rejected V172's Elly/Emeralda dialogue and terminal flavor text and approved a redraft: shorter, more human, in the game's own voices, and tied to the story. **V177 (`mass-driver-v177-dialogue-20261207`)** is built and active. (An earlier build, `mass-driver-v177-dialogue-redraft-20261207`, has identical game data and was superseded only because this status note changed afterwards.) The approved script with exact installed text is [the December 7 redraft](../../../docs/research/mass-driver-dialogue-redraft-2026-12-07.md).

- **Lore arc, explicit by user request:** Zeboim built the Mass Driver to launch satellites, converted it to launch nuclear weapons, and now it launches the Limiter release. Records say "satellite" and "nuclear" outright.
- **Emeralda** knows nothing about the Mass Driver, but Zeboim technology feels familiar (the hum, a maintenance robot, the nanomachine capsule). Her voice follows the English release ("Emeralda go first! You just watch."). The user rejected a line tying the facility to the lab where she was found; do not reintroduce it.
- **Records** follow one family: Aron (systems), Lena (guidance), their daughter Mira, and Mara (payload safety). Orders arrive through "the Adviser's Office" with no signature, setting up the Miang memory without naming her.
- Station headings, "ARCHIVED … / year" labels, the train's saved shift timetable, clue values and their placement, and every menu are kept.

Scope: 51 live blocks in 24 authored files; their pages drop from 231 to 156. Dormant blocks, signs, menus, item messages, the news broadcast and the protected Miang memory (Central Control 21–34 and 36) are unchanged; its dedicated hash test passes. Pre-change sources are backed up in `work/mass-driver-dialogue-20261207/install-baseline/`.

Evidence: preparing every field with the old and new text changes only the dialogue component of the 24 redrafted fields (`component-audit.json`), and V177's stage differs from V176's in exactly those 24 dialogue components. All 51 blocks decode from the built stage exactly as approved. All **456 profile tests pass** (one existing skip). Central Control's whole-file and bundle identity pins in `build.py` were re-pinned for its live blocks 12 and 35. Tests that pinned retired V173 prose or compiled hashes were updated; the two frozen V173/V175 Defense Archive diffs now check dialogue against the current source and keep every other component frozen.

Pending: in-game acceptance of the new writing, pagination and pacing on V177. `reconstruction_metadata.json` still names V173 as its development candidate, so no V177 transcript was exported; record V177 there before the next build if a generated transcript is wanted.

## V176 Missile Command controls repair — October 19, 2026

Native testing found that Missile Command's actions labeled Triangle were bound to physical Square. The field opcode reads the configured game input word: physical Triangle produces `0x80`, while Square produces `0x10`. Cross and Circle already match the displayed instructions. V176 corrects the four affected mask operands: title release, title exit, active-game pause and pause release. Cross resumes and Circle exits the paused game.

The prepared-resource comparison against V175 proves that only these four script bytes in field 376 change. All other 165 replacements, all 33 room headers and dialogue components, the other 296 room components, and every protected Central Control byte remain identical. No score, enemy, timing, reward, scene, or persistence logic changes. All **426 profile tests pass**, with two existing skips. Five new regressions execute the emitted branches with the independently observed physical input words and reproduce the old mapping's failure. Fresh-disc native title-exit and pause/resume/exit acceptance must be recorded against the built V176 image before release; earlier V175 checkpoints inside field 376 retain the old script and cannot establish the fix.

## V175 save-resume repair — October 19, 2026

Cold Continue testing found a second, route-dependent save defect in V174. The memory-cube room had remapped the native save-resume variable's initializer to an unused local variable. Entering from the vertical connector could therefore save entry index 3, which points outside the room's three-entry table. Entering from the opposite side happened to leave a valid door-entry index and concealed the defect.

V175 restores the donor's native `0x54 = 2` initialization in field 725. Only its two-byte variable operand changes; the dedicated save entry, memory-cube action, puzzle state, dialogue, other room components and protected Central Control scene remain unchanged. Existing cards are preserved. A newly written save after entering the corrected room must cold-load at its native save entry `(41, 50, walkmesh 0)` from either arrival route; old malformed saves are not automatically rewritten.

All **421 profile tests pass**, with two existing skips. Four new regressions reproduce the failed and accidentally valid V174 contexts, execute the corrected initialization, and pin the exact two-byte change. The prepared-resource audit checks all 166 replacements and all 297 decompressed room components: only field 725's script changes; the other 165 replacements and all dialogue are identical to V174. Native saving from both approaches, cold Continue, a second save/reload, completed revisits and the full chapter still require acceptance on the built V175 candidate. A successful build or automated check is not that acceptance.

## V174 title repair — October 19, 2026

Fresh V173 testing reached the shop, random battle victory and escape, and a completed native save at the memory cube. Cold-start testing then exposed a release blocker: the earlier demonstration title deliberately disables Continue. V174 restores the native New Game/Continue/Sound title for the standalone Mass Driver profile, while keeping its Disc 2 New Game entry and preserving other profiles' legacy selector behavior. The repaired candidate must pass cold Continue, native saving, and a second cold reload before release. Existing V173 saves and artifacts are preserved; the private V173 installer is historical and is not a final release.

The straight approach to the authorized north lift could also stop just outside its activation range. V174 lowers that entry threshold slightly and widens the native proximity fallback, preserving the existing horizontal aperture and keeping the return spawn outside the trigger. Native approach/revisit checks must confirm the repair. No story, battle, or protected Central Control scene change is part of these repairs.

The all-in-one private installer includes the game, supplied BIOS, runtime, and required app-local Microsoft runtime files. Its packaging and startup checks passed for V173; those checks must be repeated against V174. Public redistribution has not been cleared. See [private installation notes](../../../docs/mass-driver-private-installer.md).

## Release candidate work — October 19, 2026

The user authorized the full final-release pass and explicitly requires random battles. **V173 (`mass-driver-v173-release-candidate-20261019`)** replaces the earlier exploration-only encounter intent with curated native Zeboim formations in six passages. Other random weights are zero; the single fixed Guardian remains. Elly returns to her captured level 52 state with existing stats, experience, money, equipment and supplies; Emeralda remains 49. The two narrow Emeralda voice refinements are installed. The Miang memory, its protected boundaries and all scene staging remain unchanged.

The release must be tested as a complete experience with these encounters: direct route, full exploration, defeat/retry, ordinary save/Continue and completed revisits. The modern portable patch package must reproduce the accepted candidate from the verified clean USA Disc 2. The historical V161 installer remains a historical artifact. No earlier test or build receipt establishes these new runtime results. Current evidence is under `work/mass-driver-release-20261019/`; see [V173 release notes](../../../docs/mass-driver-v173.md).

## Earlier writing polish — September 30, 2026

The user approved implementation of the [script-fit review](../../../docs/research/mass-driver-dialogue-fit-review-2026-09-30.md). **V172 (`mass-driver-v172-dialogue-polish`)** refines V171's live writing: missing-code prompts describe facility requirements, overlapping defense and recall records are shorter, Emeralda takes the opening initiative, optional records use fewer unnecessary pages, and the Bank Four/capsule wording is corrected. The existing terminal roles, clue values and menus, dates, Guardian exchange, Mira's uncertain fate, Gear delivery/recovery premise, and hopeful launch remain intact.

The installation changes **13 dialogue blocks across eight authored files**, removing **16 page advances** from the complete stored transcript. That inventory includes optional and dormant text; it is not the mandatory route's reading load. Only approved live dialogue is changed. Protected Central Control blocks **21–34 and 36**, including dormant **33–34**, remain unchanged. Scripts, actors, cameras, timing, sound, geometry, encounters, rewards, and persistent state are unchanged. V171 and its evidence remain historical references. Installation and audit evidence is under `work/mass-driver-dialogue-polish-20260930/`; release evidence belongs in [V172 notes](../../../docs/mass-driver-v172.md), and exact installed pages in [the V172 transcript](../../../docs/mass-driver-dialogue-v172.md).

Fresh in-game acceptance of V172's writing, pagination, and complete route remains pending. A source/disc audit and successful build establish the installed bytes and preservation contract, not an emulator playthrough.

## Earlier writing revision — September 29, 2026

The user approved implementation of the dialogue rewrite and terminal overhaul for **V171 (`mass-driver-v171-dialogue`)**. This revision replaces 73 dialogue blocks in 23 source files, with native window wrapping and preserved menu dispatch. The earlier favorable editorial audits are not acceptance of the rejected writing. Working proposals, the pre-installation snapshot, and installation evidence are under `work/mass-driver-dialogue-20260929/`. See [the reading draft](../../../docs/research/mass-driver-dialogue-redraft-2026-09-28.md) for the reviewed prose and [V171 candidate notes](../../../docs/mass-driver-v171.md) for build and validation results.

Terminal text fits the station's physical purpose. In particular, the computer inside the stationary train now has a saved shift timetable and cancelled-service notice. All 36 live console/shop stations have a role review. The installed revision replaces repeated correspondence with local engineering, stock, access, duty, and dispatch records; removes the off-site Kim dossier; and moves the short civilian-probe/Mira introduction to Civil Payload Stores. Historical records are labeled, required clues remain at the beginning of the summaries, and menu choices keep their existing dispatch order.

The Miang memory, its entry and return, and all scene staging remain protected. The accepted Gear-delivery premise is direct exterior access to the hangar, with Citan delivering the Gears off screen before joining the pair at Central Control. The opening establishes the arrangement and the hangar encounter acknowledges its completion. This text installation adds no exterior map route or arrival animation. The sealed north door reports unavailable local controls; it is not presented as the delivery route. Neither "Taura's crew" nor transport through the dungeon's personnel lift/corridors is part of the installed explanation.

V171 needs fresh in-game acceptance of its writing, pagination, and pacing before content lock. Automated checks and a successful build do not establish that the writing works in play. The V170 implementation history below is retained as historical evidence; its superseded dialogue is not the current writing standard.

## Earlier V170 candidate

The final review's finishing batch is implemented in the **V170 candidate**, following V169's research-backed improvements. Current build and validation evidence belongs in [V170 candidate notes](../../../docs/mass-driver-v170.md). The user reports positive prior playtesting; the V170 changes still need in-game acceptance.

## Earlier V170 implementation history (writing superseded)

- Completed-mission surface entries suppress the obsolete mission briefing; Central Control's arrival text works before and after launch without altering its script.
- The west-bulkhead console offers explicit operation, optional archived reading, and Leave. Its report no longer blocks door operation or repeats automatically on an open door.
- Authorization success warns that the defense system is active and gives the player a chance to prepare before descending to Guardian.
- The research archive describes the floor controls accurately whether auxiliary power is off or already restored.
- Opening and Gear dialogue consistently credit Taura's crew with delivery and establish Citan's guidance work.
- Guardian dialogue has consistent speaker controls, clearer observations, and a useful post-victory destination.
- Both main clue archives show their code and destination first. Close archive is the default; Read full record opens the unchanged correspondence. Repeat visits show the concise overview again.
- Citan's present-day launch dialogue is shorter and connected to his established role.
- The news archive explicitly separates the 6081 report from the 6083 emergency recording, with less repeated commentary.
- Mira's recalled probe conversation agrees with the earlier record. Emeralda chooses to leave the Kim archive; staff correspondence uses more concrete personal requests.
- The targeting record explicitly distinguishes restoring power from reconnecting the missiles' target link.
- Central Control avoids repeating the full mission explanation. Guardian recognition precedes boarding, and the post-launch return resolves recovering Vierge and Crescens.
- The intended interior structure is exploration-led with one fixed Guardian. Donor interior random encounters are excluded deliberately; the existing exterior encounters and optional activities remain.

The protected Miang memory is Central Control blocks **22 through 31 and 36**. Entry **21**, return **32**, and dormant **33 and 34** also remain unchanged. The scene's scripts, actors, cameras, timing, sound, and transitions are outside this dialogue pass.

The [V168 release notes](../../../docs/mass-driver-dungeon-3.24.md) record structural tests, compiled dialogue checks, final-disc extraction, sector validation, and an independent rebuild. Fresh start-to-finish in-game acceptance is still pending.

## Remaining work, in order

1. **Accept V173's encounters and text in-game.** Check the opening, train timetable and shop, both code-first archives, missing-code prompts, optional records, Guardian dialogue, Citan's launch exchange, and post-launch Gear recovery. Check pagination and pacing, including held input and all menu choices. Confirm the uninterrupted protected finale. Record actual observations separately from structural checks.
2. **Accept the complete chapter in order.** The [final editorial review](../../../docs/research/mass-driver-final-review-2026-09-24.md) is complete. Check its pacing and presentation criteria with and without optional archives; the [console audit](../../../docs/research/mass-driver-console-audit-2026-09-25.md) records relevance and static interaction coverage.
3. **Address measured gameplay and presentation issues.** Assess navigation, the existing shop/save route, Guardian difficulty and recovery, optional-content exits, and ending clarity. Make changes in response to playtest evidence rather than arbitrary stat changes.
4. **Prove the full chapter on one candidate.** Run the direct route, full exploration, and save/reload/revisit routes. Verify persistent victory and completion, no repeated boss or launch, and correct return to player control.
5. **Package the accepted build.** Align its launcher, transcript, release manifest, patch/installer, and player instructions. Preserve prior candidates and their evidence.

The [complete original finishing plan](mass-driver-completion-plan.md) retains the scene inventory, writing direction, proposed examples, protected-scene contract, and full acceptance checklist. Its V167 baseline and historical version references describe when the plan was prepared.

The user's content-lock objective supersedes the old plan's suggestion of adding optional-game content after release: finalize or exclude content before declaring the dungeon finished; later updates should be bug fixes. V173 is a candidate for that acceptance, not a declaration that all runtime checks have passed.
