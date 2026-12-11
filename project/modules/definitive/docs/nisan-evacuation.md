# Nisan evacuation

The campaign's `evacuation` option adds one short playable Elly interlude
between the two Anima searches. It defaults off and is enabled by the campaign
profile. This is authored connective content, not recovered developer work.
Historical R16 native checks cover the automatic arrival, normal menus and
player movement, but resident B's second walk blocked and left controls locked.
The shortened routes below require fresh native acceptance before the episode
can be considered complete.

## Original story placement

The checked original chain is273/11→164/0→272/0→617/3. Dominia's warning and
the Elements restraining Ramsus remain private audience knowledge. Original
617 selects Elly alone at0864–086A and calls actor31/script12 at0890. The
episode retains narration19–21, then gives control before narration22 and
the complete original Elly/Ramsus confrontation. Cleanup0893–08C5 rebuilds
the original0/9/1 roster, assigns sword Citan Gear11 and enters273/12 once.
The private aftermath and original618/3 second Anima search remain intact.

## Playable scene

Clean USA Disc1 Nisan field93/resources792–793 supplies a human-scale
lower-road segment. Its geometry, graphics, models and sprite packets remain
exact. Disc2 field119/resources844–845 use the qualified unique24-byte dummy
slots; the original Disc1 field119 is untouched.

Elly directs two frightened residents toward the cathedral in either order.
Each independently takes one walk along the ordinary road, then waits at
an endpoint. Completed residents resume there with further activation
disabled. No carrying, paired walking, injury pose, cure, battle or reward is
invented. A still-present third resident reports that the others are inside
and receives Elly's final line before a fade to the original narration22.
Original field93 block54 establishes that this road leads to the cathedral.

Arrival is(0,812), layer0; resident positions are(−174,1577)/(174,1439),
their revised final positions are(−174,1700)/(174,1700), and the guide is(0,2002).
All interaction points and walk samples share one124-triangle ordinary connected
component. Historical R16 camera4 showed the automatic arrival clearly; fresh
acceptance of the revised walking and interaction views remains necessary.

The removed second legs led toward(−80,1900)/(80,1900). Actual R16 resident B
completed the first leg but stopped at(91,1874) during the second blocking4A.
Its PC1911 and position remained unchanged for1100 frames, so the following
progress bit and FE53 control release never ran. Elly stood far behind the
resident. The precise collision cause is unqualified; static-floor reachability
did not prove physical model clearance. The correction deletes both second
walk packets rather than replacing them with zero-distance blocking walks.
The same revised endpoints supply completed-resident reconstruction. The guide's
report is authored local context, not a claim these two visible residents have
already entered the cathedral.

Actual donor93 Elly actor3 init0490 `160180FE0D018000` is retained. The
ordinary A7/STOP arm04A1 supplies her update; the old0498 packed plot guard
is retired. Original617 already freshly adds Elly into slot0 on foot. The
new street adds noFE18/FE42, party, availability, record or stat import.
Original32/4 owns its frame/lock bookkeeping; original32/5 owns the later
availability/Gear assignments after the full confrontation.

Director actor1 retains native93 BC00 init0082. Its new update slot releases
controls with FE53, then remains in a WAIT/JUMP loop so STOP cannot restart
FE54 each frame. Native screen prefix005C–006F is retained on whole instruction
boundaries. Music39 is the original617/3 cue at00DC; FE4F enables menus and
FE9901 disables Save. There is no new Cube,0054 write, member selector, shop,
heal, encounter or item grant.

## State and native handoff

Private campaign word03CA/odd alias03CB uses bits0–5 for intro, residentA,
residentB, departure requested, confrontation completed and arrival seen.
Upper bits survive. First entry clears only stale known subprogress bits
individually. Incomplete active entries return to the street; only completed
assistance plus departure resumes the original confrontation.

The original09 at0890 remains untouched. Its child reaches a top-level STOP
before caller0893 can load another field. No queued/blocked caller is moved
across fields. Original182E–18B8 is copied for the first intro. On return,
the checked presentation prefix is rebuilt while omitting only the three
finished narration+WAIT pairs, then jumps to exact original18B9–1B14. Its
eight native callbacks retain their original roots and contain no new global,
healing, party, Gear, inventory or story-outcome command. Only caller0893,
after that full native tail returns, marks confrontation completed.

Original617 init restores all11 characters' HP/MP and all20 Gears' HP/fuel
on each load. The appended wrapper keeps BC then003A on first, unrelated or
completed entries. Only parameter3 with intro set and confrontation clear
takes BC then003E, skipping the repeat heal. Entry table0–7 is unchanged;
no entry8 overwrites the initializer. Debug617/6 retains the original full
child. Whole prior1840 inputs must match exact retail or canonical Mass Driver
variants; unknown compositions fail closed.

## Verification and remaining work

Canonical source/control tests cover both exact prior compositions, protected
bytecode/header/components, both assistance orders, all phase/parameter
branches, director idling, endpoint reconstruction and negative source/contract
guards. Each assistance now has exactly one4A, followed by its progress bit,
FE53, activation disable and STOP. All9048 kernel bytes stay exact outside03CA;
the helped bit cannot be written before the modeled walk acknowledgement.
Their control model acknowledges presentation/walk effects and is not a
rendering or physical collision test.

Separate private evidence covers both-disc730/205 field/raw/packed/initial
state and four-group worldmap scans, unique dummy ownership,12 complete
kernel/overlay ownership scans, native09/STOP10 cases, original healing12
handler cases, persistent-bank14 cases and original Elly foot bookkeeping96
cases. FE65 sound effect119 belongs to an audio namespace, not field119.

The supplemental native dispatcher proof passes4096 post-BC cases and20864
actual handler executions across both retail36 overlays and both prior
compositions. Deliberately damaged full9048-byte kernels receive exactly the
original heal on the intended branches and remain exact on strict active
reentry; all2048 VM bytes remain unchanged. Six actual BC invocation traces
stop at80076AC0, before the sprite constructor. Constructor completion,
position return and an end-to-end full-wrapper claim are explicitly outside
that CPU evidence.

Source evidence is retained under
`work/campaign-20261023/nisan-evacuation-source/`. The historical R16 run was a
fresh Sony boot from a genuine prepared Cube card, using ordinary recorded pad
inputs and no CPU/RAM import. It reproduced both original Anima1 boss wins and
reached119 naturally. Automatic arrival, normal Status/Items, Save-disabled File,
ordinary player control and repeat premature-guide reminders passed bounded
checks. All11 character records,20 Gears and inventory bytes stayed exact from
the original617/3 baseline through the failure; only the expected03CA intro and
arrival bits changed. It cleanly stopped after258990 frames. The exact failure
and rerunnable verifier are under
`work/campaign-20261023/native-r16-anima1-long-live/`.

The independently reviewed correction changes only the two removed walk packets,
two reconstructed endpoint coordinates and required script-pointer relocations.
Other script bytes, dialogue, field components, graphics and both native story
compositions remain exact. Its proof and focused checks are under
`work/campaign-20261023/evacuation-endpoint-review/`. Both revised assistance
orders, actual endpoint clearance/control release, original confrontation and
cleanup, second archive118/3 and genuine641 CubeSave/cold remain pending.
The street has no ordinary return door, Cube or member-menu reload; if normal
menus retain actor instances, reconstruction coverage remains source/VM-only.
Existing source/control/CPU checks do not replace native acceptance.

The unnamed NPC line explicitly clears its current portrait before the existing
FC window. Native FC otherwise retains the previous party speaker on repeats.
Only presentation instructions and required script relocations change; the
next immutable build still requires real portrait regression checks.
