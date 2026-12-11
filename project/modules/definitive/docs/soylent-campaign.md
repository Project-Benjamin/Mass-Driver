# Soylent in the original campaign

This adapter inserts the eighteen-room Surface Soylent dungeon into its
original Disc 2 episode. It is an authored fan reconstruction, not recovered
developer content. The full campaign route now has native acceptance on exact
campaign-r3 media; the evidence below is separate from historical standalone
tests and does not certify every later candidate.

The existing canonical V241 builder and its source/output guards remain
unchanged. `prepare_soylent_campaign(read, *, donor_disc, base_disc,
replacements=None)` composes its checked content without a standalone title.
`base_disc` must be the pinned normalized V166 source, SHA-256
`8906228ef633a567d6c72d42d9f51e37cbf66ddcd3f6ba011bfe91f886b7a63d`.
`donor_disc` must be the checked Disc 1 story source, SHA-256
`52ad103964db1c3937355e15ff1e1f5e5ac4f202c85f98abec79da81e0528600`.

The adapter imports no title, captured GameState, player record, learned-move
grant, field/battle overlay, worldmap replacement, or one-hit override. All
normal clinic dependencies already match clean retail Disc 2 exactly; battle
resources remain untouched.

## Story boundaries

The original order remains Mass Driver → Mobile Surface Supremacy Weapon →
limiter-release consequences → surface Soylent → Anima episodes. Field 618's
original branches and field 273's intervening scenes remain intact.

Retail field 673 / parameter 1 ends its Krelian/Gazel interlude by loading
Fei 0, Elly 1, and Sword Citan 9, assigning Citan's Gear 11. The adapter
preserves that cutscene, every component, and every old bytecode instruction
except the five-byte change-field command at PC 0237. An appended initializer
then enters the new facility threshold, 623 / parameter 0. Mission selection
is restricted to the existing three characters; their live records remain.

The original facility montage 621 → 620 → 623 → 624 → 626 → 625 → 622 becomes
an explorable route with clinic registration, quarantine, service annexes,
sorting, core controls and the existing staged Meld observation. The canonical
623 cover-identity introduction now checks previous field 673; ordinary
in-dungeon returns and native Continue do not replay it.

The canonical normal Sufal battle, sword/blood mercy, Sophia echo, Fei/Elly
exchange and local shutdown acknowledgement remain intact. Its final secured
commit restores the original GameProgress 0107 outcome and changes to the
original 618 / parameter 1. The existing pending-victory recovery still skips
another boss battle. A completed resume follows the same original exit.

Field 618 retains the entire original treatment/Sophia aftermath, its
transition to 273 / parameter 10, roster/frame cleanup, and intended HP/MP/Gear
heals. The adapter does not replay its earlier facility montage or skip
directly to a later Anima scene.

## Playable discovery

Stored native montage dialogue remains in the canonical room resources.
Retired retrospective directors stay retired. Three brief records attach to
existing player-triggered controls and appear once per campaign:

| Control | Discovery | Original fact preserved |
| --- | --- | --- |
| 549 archive registration terminal | Earlier biological experimentation and mental conditioning | 621 facility origin |
| 624 living-tissue feed | Molecular separation/fusion and a single weapon lifeform | 623/624 processing purpose |
| 626 Fusion control | Gazel Ministry authority and the M Plan | 626 attribution |

The last two records cannot appear during the early undercover clinic visit.
No new character dialogue grants unexplained knowledge of Krelian's later
plans. Existing patient hopes, the live Meld observation, and the original
post-Sufal mercy dramatize the suffering described by the retired 625 recap;
its speculative blood-call narration is not newly asserted as established
scientific fact.

## Isolated state and resources

| New operand | Purpose | Canonical operand isolated |
| --- | --- | --- |
| 03DA | Inactive / active / completed chapter phase | New |
| 03DC | Objective/pending-victory bits; low bits 0–2 mark records read | 03FA |
| 03DE | Appointment alias, clock snapshot and office stage | 03EE |
| 03E0 | Security and Quarantine credentials | 021A |
| 03E2 | Legacy scanner/interlock state | 021C |
| 03E4 | Tone/interlock state | 021E |
| 03E6 | Legacy annex state | 0222 |

The explicit content contract guards 353 actual operand sites before applying
their new addresses. It does not replace arbitrary two-byte strings. Quest
mirrors receive the exact authored post-reset values once; original campaign
flags and all Mass Driver words 03E8–03FE stay untouched. Both save rooms,
590 and 622, retain their checked native parameter-0 Continue initializers.

Original pre-Sufal cards also work without granting new dungeon objectives.
The original field622 saved return parameter0054=2, which Continue copies to
0002 before placing the party. The campaign adapter aliases only that old
cinematic arrival to the checked ordinary entrance at(-700,-136), triangle15;
normal arrivals0/1 are unchanged. Its original(0,0) point was inside containment
materialF8. The ordinary initializer writes0054=0 for later saves. With GP0102
and the new private bank still zero, the existing confrontation confirmation
reaches native Sufal battle9, followed by mercy and the original GP0107 outcome.
This compatibility change copies no saved records and invents no earned flags.

The seven new words were audited against 730 valid Disc 1 and 205 valid Disc 2
retail field scripts, packed flag candidates, and both initial GameStates.
Raw coordinate, branch-target and character-FB matches were disambiguated
before claiming isolation. This evidence concerns native script/data use;
actual combined native Save/Continue is established separately by the r3 Ward
card-only cold-boot check below.

The thirty owned resources are eighteen room bundles, eleven donor graphics
files, and story bundle 1952. All twenty-two annex destinations were separate
24-byte retail dummy files, SHA-256
`aafefb97ceb8e4667c719b99c4250b286e03087315b61848d196300140a95a2c`.
No original area or usable graphics are displaced. All seven original
facility graphics remain byte-identical retail files. No FAT slot allocation
is needed, and no owned resource intersects Mass Driver's campaign resources.

## Verification boundary

Focused tests execute emitted boundary instructions with arbitrary live-record
and simultaneous chapter-state sentinels, bind the original roster/Gear
setup and successful outcome, preserve every native dialogue payload and
unowned component, and execute field 618's real roster/frame cleanup in a
restricted model. They do not simulate GPU presentation, actor timing,
full menu behavior, memory-card I/O, or a complete playthrough.

Exact r3 native acceptance starts with a fresh Sony boot and the untouched full
card's actual No06, then follows the original story into 673/1 and 623. It covers
clinic registration and normal security victory, both credentials, Quarantine,
both annexes, native five-tone entry, Ward recovery, Sorting/Core/Meld and
Generation. A genuine native Ward 590 Save cold-loads through a fresh Sony boot
with party 0/1/9, chapter state and the separate Mass Driver bank preserved.

Normal Sufal victory used the card's actual learned abilities, with no item use,
KO, retry, stat edit or learned-move grant. The giant's active native Gear HP
pool is 4,800; its inactive on-foot field remains 6,000. Both natural two-/four-Cube
patrol formations were also defeated normally in finite branches. The full
original Elly film, Sophia/mercy presentation and retail 618/1 aftermath follow;
GameProgress reaches 0x0107 and original party cleanup resumes. The four-Cube
branch is traced to its earlier naturally encountered same-image checkpoint,
not a forced formation.

The mandatory clinic call displays correctly in a separate uninterrupted
75,740-frame fresh Sony control. Repeated PCSX CPU-state restores had hidden
that window despite valid native data; no game-source defect was established.
Native Format/Save was completed together on a private card clone, then verified
by a fresh boot. Original cards were never changed.

Original No07 compatibility also reached safe 622 through native r4 Continue
without granting new objectives; normal Sufal/mercy then reached the Nisan
handoff. That legacy branch is distinct from the complete new-r3 route.

See the [exact r3 ledger](../../../work/campaign-20261023/native-r3-soylent/soylent-native-entry-clinic-ledger.json),
[readable result](../../../work/campaign-20261023/native-r3-soylent/soylent-native-route-result.md)
and [campaign acceptance limits](../../../docs/campaign-native-acceptance.md).
The Generation 622 native Save path and the whole game retain separate acceptance
requirements. Bounded historical r5 Nisan/Mahanon checks are linked centrally;
r6 visual/arrival fixes are not accepted by inheritance.
