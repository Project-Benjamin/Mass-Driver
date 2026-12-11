# Nisan relief in the original campaign

This optional adapter replaces the original field618/1 treatment retrospective
with a short playable visit to Nisan cathedral. It is authored restoration using
retail maps and facts, not recovered developer content or a claim about their
unreleased plans. Bounded historical r5 native traversal, care, saving and story
departure have passed. Exact r6 post-care Save/cold Continue also passed; its
entrance-camera0 failed framing and is corrected to4 for the next candidate.

## Story and player actions

Original618 heals, roster cleanup, availability and Gear assignments run before
the hub. Its roster remains Fei0, Sword Citan9, Elly1. The retrospective call at
077C is skipped while its original text remains stored. The original07AC
transition enters the cathedral instead of immediately entering273/10.

Speak to the care worker and listen to one patient with Elly. The treatment
claims follow original618 blocks8–12: mild cases can recover their former
bodies, advanced cases remain difficult, and patients receive both physical
care and attention. The scene grants no universal cure and repeats none of the
Soylent blood-mercy presentation. An optional pilgrim asks about the Sophia
rumor without confirming Elly's identity or resolving her later conflict.

The library offers three original ambient conversations: renewing worn scrolls,
war's persistence, and a chronicler's wish that the party return alive. No
recovered Sophia archive or new Anima knowledge is invented. The optional
portrait action uses its original camera and a quiet pause, with no added
dialogue, first-recognition scene, Lacan whisper or past-life revelation.

Leave by the original outside doorway after the two care interactions. Yes/No
confirmation leads directly to the unchanged private Gazel scene273/10 and its
original return to618/2. The original Anima introduction remains afterward.
The party never receives information from the Ministry's private conversation.

## Maps, native Cube and source guards

| Field | Native space | Resources |
|---|---|---|
|95|Cathedral nave and gallery|796/797|
|97|Library|800/801|
|98|Sophia portrait room|802/803|
|99|Ground-to-gallery stair|804/805|
|100|Gallery-to-portrait stair|806/807|

Both actual stairs remain. Native95 entry2 is on the ground, entries1/3/4 on
the gallery. Door animations, trigger IDs, walkmeshes, models and graphics
remain retail. Ground entry0 keeps its native position(0,-1335), floor and
facing; only its inherited camera byte changes fromFF to4, selecting orbit0.
Native entry setup8009FA54 writes orbit AF9E6; the frame routine derives the
separate view AF98C from eye/target coordinates. In exact r6 evidence, byte0
produced orbit2048/view0 and the roof hid the care area. Ordinary R1x4 reached
orbit0/view-2048 and cleared both care actors. The next candidate must prove
byte4 first arrival and cold Continue visually; CPU checks establish the
handler distinction, not GPU acceptance. All other entry records remain retail. There is
no substitute teleporter or access to dummy94.
The exact ten Disc2 destination files are guarded24-byte dummy entries, so no
empty FAT slot is allocated or usable campaign area overwritten. The donor must
be the checked clean USA Disc1 image; per-resource identities are also guarded.

The nave contains a real native memory Cube with the ordinary menu/save action.
It replaces retired Margie bank1 with original field385's same-index actor,
palette and sprite sheet. Both native VRAM mappings are exactly(896,0,0,0).
Bank counts/order and all other banks remain unchanged. Care worker/patient
sprites use preserved nun0/sheet0; all300 native frame-piece references fit that
sheet and do not use the replaced sheet1. No global sprite, title or player
record is copied. Native Cube presentation and a post-care save write now have
r5 evidence. Exact r6 post-care Save/cold Continue preserves all11 character
records,20 Gear records,300 inventory bytes and21 campaign words byte-exact;
repeat patient/worker dialogue also returns control. The finite private ledger
is `work/campaign-20261023/native-r6-nisan-postcare-acceptance.json` and records
the camera0 failure separately from successful persistence.

The Cube writes native save return0054=0. Continue reuses the nave's original
ground entrance and does not run the story entry or reset care progress.
That same explicit camera applies to both first arrival and cold Continue.
Required nave actions and optional library actions have verified approaches on
connected ordinary native walkmesh. Sanctuary random battles are disabled.

## State and preservation

Only campaign word03D8 is allocated: entered bit0, care-worker bit1, patient-aid
bit2, departed bit3. Both initial retail GameStates are zero there. Both-disc
typed and corrected packed-flag audits cover even and odd byte aliases; native
FE0A/FE0B/FB tests confirm encoded>>4 followed by getVariable/setVar's odd alias.
No MD03E8–03FE or Soylent03DA–03E6 word is written.

Original Disc1 chapter directors and party-staging updates are retired. Active
scripts write only03D8, native0054, and field-local0408/0416/0418. Old0102,
0128 and012C writes are unreachable. Native entry tables already determine
physical floors, so the old cross-room staging flag needs no new mirror.

Player stats, inventory, abilities, names, Gear records and available-party
bits remain live. Hub selection is temporarily restricted to the existing
0/9/1 cast; departure restores the original618 all-frame/unlocked outcome.
Current roster/order and original GameProgress remain unchanged.

## Verification and remaining acceptance

Focused tests cover source/destination guards, exact story boundaries, original
text/component preservation, real Cube assets and menu bytes, ordinary-floor
approaches, both native stairs and reciprocal doors, live-record preservation,
once-only care, declined/confirmed departure, and resumed original chronology.
A complete reachable-script audit using the local primary opcode metadata has
no unknown instructions and finds no old plot writes in active scripts.

Those tests alone do not establish GPU presentation or memory-card I/O. The
[native Nisan ledger](../../../work/campaign-20261023/native-nisan-acceptance.json)
now records 38 captures from an uninterrupted 83,000-frame r5 Sony run, without
CPU-state imports. Cold Continue from a genuine r4 Cube Save preserves all 11
character records, all 20 Gear records, the 300-byte inventory and chapter words.
Patient-first care follows state 1→5→7; both stairs, the gallery, all three
library conversations, portrait inspection, restored camera/control/menu and
return to the ground work through ordinary inputs.

A native post-care Cube save writes a private card decoded as field 95,
GameProgress 0x0107, care state 7. Leave No retains state 7; Yes sets departed
state 0x000F and reaches original 273/10 Cain/Gazel scenes, the 618 Anima
introduction/member menu and original Gear field 628, with party 0/9/3.
Original cards and source files remain unchanged; separate MD/Mahanon words
remain zero. This record does not claim a captured Save Finished message or
the later post-care cold-Continue check.

Portrait inspection now explicitly restores normal party camera tracking with
the canonical OP9A0/OP9B8,8 release sequence before FE24/FE53. The original
field98 e36/script4(0735..0794) only sets/interpolates a fixed camera and ends;
it does not release tracking. FE24 waits for party coordinates and FE53
restores controls, so neither replaces the OP9A release. The native helper and
portrait scene bytes remain unchanged. The r5 native traversal now verifies
inspection and subsequent normal camera tracking, movement and menus.

During native r5 traversal, the inherited ground-entry heading put the native
roof across the care area. Ordinary R1 rotation to-2048 exposed the entire
party and both care NPCs. The later source correction changes only byte6 of
field95's entry table; its original e0 projection, e43–49 native trigger/zoom
scripts, model visibility, and all other original bytecode remain unchanged.
Cold Continue and care-area presentation with this correction require a new
build; the r5 rotation evidence is not acceptance of the corrected media.
