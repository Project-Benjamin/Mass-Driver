# First mutation response

This authored campaign incident lets Fei, Elly and Citan assist one frightened
person after the original victory/mutation presentation. They bring him into
an inn, arrange for someone to remain with him and hear a report that others
have gone to a facility seeking help. His symptoms do not disappear. The next
investigation remains the existing Soylent chapter, with normal combat.

This is connective fan content, not recovered developer material. The original
presentation names celebrations throughout Ignas and mutations worldwide; it
does not locate the first response in a specific town. Nisan is an authored
location choice. The inn provides temporary shelter, distinct from the later
cathedral care chapter and its successful treatments.

## Original story boundary

Only field618 PC06D9 (`98 11 81 09 80`) is redirected. Its complete actor29/5
presentation returns normally before the original fade, actor30 cleanup calls,
party finalization and0248 bit2 clear. The chapter inherits GP0102, live roster
Fei0/Sword Citan9/Elly1 and the native final Gear assignments. Bart's final Gear
is12: the original0679 Gear10 assignment is followed by native22C6 Gear12.

Departure returns directly to original273/9. The original273→673/1 private
sequence and existing6730237→623 Soylent adapter are retained. The incident
never resumes the old618 caller or repeats its cleanup.

The builder accepts exactly eight complete earlier story variants: original,
Nisan, Merkava and both, each with or without Nortune. They are reconstructed
through canonical module helpers and checked against complete size/hash pins.
Unknown prior appends and a repeated mutation adapter fail closed.

## Native assets and movement

Clean USA Disc1 field93 and87 are cloned into the four independently qualified
Disc2 dummy files838–841, as fields116/117. Their geometry, model placements,
graphics, walkmeshes, actor packets, sprite data, encounters and original
stored dialogue remain byte-exact. Only scripts and appended dialogue change.

The native93 inn door is actor42, with transition1177→87/0. The inn's actor18
returns031E→93/6. These are actual neighboring doors in the primary scripts;
older field-name labels must not be used to infer a different town layout.
The original door model placements and `OP46` initialization remain. Native
`C4` opens the current door model, followed by the original movement convention
`15 C4 xx 1F 11 47 xx`. Only destinations are redirected to the cloned fields.
The old inn transition to474 and all unrelated original plot exits are retired.

The elderly civilian uses exterior bank2 and inn bank0: their entire4592-byte
actor bundle is identical, with native prebacked texture mappings in each map.
No sprite transplant, palette replacement, monster texture or new pose is
installed. A short native walk ends before the player's doorway approach;
the normal room transition represents helping him indoors. Sitting, lying,
carrying and bodily transformation animations are not claimed.

Exterior entry/door approach is(555,-1077), layer1. The patient at(620,-1000),
witness at(700,-1000), interactions and short walk to(600,-1040) lie on connected
ordinary floor. The inn uses its native(164,0) entry, layer0; patient(80,80),
attendant(60,-100) and their60-unit approaches share its connected ordinary
lobby. Back rooms and beds were not used for interactions because the strict
ordinary-floor graph did not connect them to the lobby arrival.

The exterior explicitly selects camera4 and the inn camera6. R12 native
pad-only rotation sampled all eight inn angles at exact entry and the patient,
attendant and exit approaches. Camera6 keeps the required lobby interactions
visible; camera4 obscured them behind the wall. The exit is the near-side
cutaway opening in this view. Only the inn entry camera byte changes for r13;
screen geometry, positions, door behavior and exterior initialization remain
native. Fresh r13 original No06 gameplay confirms automatic camera6 at both
first entry and reentry, with no camera-button input anywhere in the run.
The patient, attendant, player and ordinary exit approach remain visible.
The chapter inherits the preceding presentation's music.

## Cast, knowledge and player state

Native PC initialization loads the live0/9/1 party. Source93's Citan portrait
convention is retained: logical portrait2. Native logical2 and9 both map to
portrait17, canonical509; Fei and Elly map to492/498. The field overlay and all
three portrait resources are source-guarded. Named dialogue uses the ordinary
speaker format for the existing green-name pass.

Characters observe pain and fear; they do not diagnose Krelian's virus, explain
private plans, promise a cure or use the later suppressant assembler. The
attendant's facility report is expressly hearsay, matching the current623
arrival's belief that people are seeking treatment. It does not place the
facility immediately beside Nisan or disclose the deeper620/625 machinery.

There are no new battles, rewards, item requirements, heals, Gear assignments,
party imports, frame-availability writes or character-record resets. Native
F7(0,0) empties the encounter scheduler in these shelter fields. Ordinary menus
remain available with native Save disabled; no Cube or artificial save alias
is added. The incoming ordinary story route is already on foot. Native field
transition and save synchronization continue to own their usual bookkeeping.

## Private state

Only03CE is reserved, with odd alias03CF included in the independent original
disc scans. Both initial states contain0000. Existing chapter words remain
separate. No whole-word initialization discards upper bits.

| Bit | Meaning |
| --- | --- |
|0|Initial local briefing seen|
|1|Patient agreed/help requested|
|2|Transport committed to inn|
|3|Attendant handoff and witness lead heard|
|4|Departed to original273/9|

The story gate merely branches: departed→273/9, transported→117/0, otherwise
116/0. Repeat interactions supply reminders. Canceling a choice changes only
native choice scratch0014. Explicit persistent scene writes touch only03CE;
ordinary transition metadata is handled by the original engine.

## Validation and remaining acceptance

The focused tests cover all eight compositions, every five-bit phase and
upper-bit sentinels, cancellation, transport, return, handoff, departure,
asset/packet preservation, retained native cleanup, reachable opcode/variable
whitelists and ordinary-floor geometry. Emitted control tests compare the
full0x2358-byte state buffer; they acknowledge native door/CD presentation,
rather than claiming to emulate it.

Both original discs also run actual MIPS portrait/character lookup and the
03CE bit-writing consumer with the complete kernel and0x800-byte field-variable
buffer guarded. Those fixtures are isolated CPU tests, not rendered gameplay.

Both r11 native routes found a control lock after the exterior briefing. A
slot1 director ending in STOP restarted its cinematic opening each frame.
Both map directors now release control once and remain in an explicit native
wait/jump loop. Regression checks reach that loop across all phase states,
compare the full state buffer and follow4096 idle steps without a STOP,
cinematic restart or further dialogue/state writes. The failed r11 runs remain
recorded as failures; acceptance comes from the later exact-media runs below.

The original retail No06 r12 card-only run completes the normal Nortune battle
and original aftermath, then both incident maps. It confirms movement/menu
recovery, help cancellation, early-door and early-exit reminders, optional
witness/patient dialogue, transport, handoff, Stay, return, repeated attendant
dialogue and departure. Exact273/9 then673/1 continue into ordinary623/0
Soylent gameplay, including walking and the menu. The first r12 inn view fails
framing; four eight-angle native matrices select camera6 instead.

Fresh r13 No06 gameplay verifies the corrected automatic arrival rather than
relying on those rotations. The run uses no L1 or R1 input: it reaches clear
114/0 automatically at camera4, finishes the normal battle and original
aftermath, then reaches117/0 automatically at camera6. Patient dialogue,
correct Elly/Citan portraits and green names, ordinary walking/menu, the full
attendant handoff and exit choice all pass. Stay returns116/6; ordinary reentry
again selects camera6 without repeating the escort. Yes then reaches unchanged
273/9 with03CE=001F. A native table blocks one attempted straight path, and
ordinary movement around it succeeds; there is no control lock.

Both accepted runs use a cold Sony-BIOS boot, an untouched full original No06
card and ordinary Continue/controller inputs. There are no CPU-state imports
or game-RAM writes. Input and exported131072-byte cards retain the complete
original hash. All1804 character,3280 Gear and300 inventory bytes stay exact
from116 through the tested handoff. GP0102, foot roster0/9/1, BartGear12,
CitanGear11 and0248clear remain intact. Other chapter banks remain zero through
the original private sequence; the existing Soylent adapter then initializes
its own bank and orders its party normally.

Private receipts bind the media, host, schedules, captures and complete records:

| Receipt | Bounded result |
| --- | --- |
| `work/campaign-20261023/native-r12-mutation-compat/mutation-native-verification.json` |89 probes,86670 frames; full No06 response and original273/9→673/1→623 continuation pass; initial inn camera4 fails.|
| `work/campaign-20261023/native-r13-mutation-compat/mutation-native-verification.json` |25 probes,51320 frames; corrected automatic114/0 and first/reentry117/0 views, inn interactions/menu/backtracking and departure273/9 pass without camera input.|

This does not claim whole-game acceptance, every escort/door animation frame,
every camera angle or every possible incoming save. The r13 run stops at273/9;
its unchanged673/1→623 continuation is historical r12 evidence, paired with
the independent comparison showing only the allowed entry-camera bytes changed.
The r13 genuine post-MassDriver114/0 and114/1 route is tracked by the Nortune
chapter; it is separate from this original-No06 receipt. No save is made inside
116/117, where Save is intentionally disabled. Save/Continue at real upstream
or downstream checkpoints must be reported separately. The builder's static
`runtime_status: untested` is not a substitute for these bounded native receipts.
