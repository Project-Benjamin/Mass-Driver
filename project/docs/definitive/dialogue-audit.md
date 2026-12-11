# Retail dialogue inventory and speaker colors

The green option added on 2026-10-23 colors existing field and battle-event
speaker labels on both discs, including named dialogue with continuation pages. It retains all words,
page breaks, portraits, timing controls, dimensions and dialogue IDs. It does
not add names to originally unlabelled dialogue or identify mystery speakers.

| Initial green field inventory | Disc 1 | Disc 2 |
| --- | ---: | ---: |
| Field slots inspected | 768 | 768 |
| Fields changed | 411 | 116 |
| Verified named dialogue IDs | 9,893 | 2,925 |
| Field parse/rebuild failures | 0 | 0 |

These are stored field dialogue counts, including duplicated/unused content,
not a count of unique conversations or evidence of a whole-game playthrough.
The original single-page yellow pass and its historical inventory follow below.

The shared API is `patch_executable(source, name_color="green")`; omitting the
keyword preserves the exact legacy yellow renderer used by Rico. The field
pass accepts `green_names=True` and rejects enabling both colors together.
Only explicit, reviewed retail labels and native party-name substitutions are
eligible. Original spelling variants and aliases are preserved.

Green uses native PSX sprite modulation RGB `(0,128,0)`. A page-leading
`0F 0B FE` selects a named first row; `0F 0B FD` restores ordinary text on an
unnamed continuation page. All other escape-0B values keep their original
two-byte consumption. The renderer also checks the native scroll flag so a
body row cannot inherit the name color after the name scrolls away. Queue
reset clears the marker before another block. Both sprite halves and frame
buffers use the same checks. The change stays in the already verified kernel
spans, using no new RAM, globals, executable growth or saved state.

Local engine evidence is `work/noah-decomp/NoahLib/kernel/messageWindow.cpp`:
`updateDialogTextImage` implements native New's optional newline consumption
and sets `m10_flags.m01` on scrolling; `updateAndRenderTextForDialogWindow`
clears page state and draws the row sprites. The compiler preserves the
optional newline before inserting its page marker. `OP_SETUP_MULTICHOICE` in
`field/opcodes.cpp` installs the native choice palette after text completion;
the green helper preserves native selected-row handling for ordinary rows.

Validation: 31 focused dialogue/renderer tests passed, including real retail
and Perfect Works USA kernel donors for both discs, actual R3000A branch/load
delays, all 256 escape arguments, scroll states, sprite halves, buffers,
per-page markers, alias safety, payload/control preservation, and the legacy
yellow behavior. Complete in-memory field rebuild audits are in
`work/green-speakers-20261023/disc1-green-audit.json` and
`disc2-green-audit.json`. No donor image was changed. These checks do not
establish native emulator visual acceptance.

Inline name-plus-speech rows would need a separate glyph-level renderer; no
such known-speaker label forms were found in the configured retail field
inventory. Unlabelled NPC speech, system text, menus, movie
subtitles and two pre-existing ambiguous terminal-control blocks are preserved.

## Native battle-event coverage

Actual r2 Sony-BIOS playtesting first confirmed a green field Fei label, then
found Fei's battle label still white on `Hiyaaaaa!` and the next
`Huff, huff... That's one down!?` message. This exposed a separate string
archive omitted from the field-only pass. Those r2 screenshots and untouched
RAM snapshots are historical failure evidence, not acceptance for a later
candidate.

The native battle-event archive is directory `0x20`, local file 2, canonical
3088 (Disc 2 physical 3083). Both USA discs have the identical 38,368-byte
archive, SHA256
`cffb36a5065025cd16d810a1c6dbfb058ef8162fd9e1d1ac69610a85c344e6ad`.
It contains 48 script/string pairs. The odd string members use the same native
indexed dialogue format and kernel renderer as fields. Local primary engine
evidence is `work/noah-decomp/NoahLib/battle/battleEvent/battleEvent.cpp`:
`battleEventEntry` selects `eventIndex*2+1`, and `battleEvent_DisplayDialog` queues its
message through `addDialogWindowsToOTSub2`. `battle.cpp`'s
`drawDialogPortrait` calls `updateAndRenderTextForDialogWindow`. The original
opening event's decoded member 3 is byte-exact at native r2 RAM `0x801AF130`.

`modules.definitive.battle_dialogue.patch_battle_dialogue(read_canonical,
replacements=None)` adds the same green page markers to 318 of 357 stored
blocks, covering 320 verified named pages in 34 odd members. Seven exact
empty placeholders and all 48 compressed event scripts stay byte-exact.
Five additional labels are copied from actual native first rows: Pirate,
Achtzehn, Spectators, Referee and Bart's Officer. Their ordinary continuation
pages receive the existing ordinary-text marker. Names are never inferred for
unlabelled cries, narration or computer messages.

The writer requires the exact retail archive and accepts only its original
or exact already-produced replacement. It reuses the canonical archive
repacker and field name policy. Every unselected compressed member, the
header cushion, event IDs, text, controls and dimensions are preserved; archive
offsets move with the changed compressed sizes. Retail LZSS completion may add
zero allocation padding after the original decoded tail. Battle overlay 38
and the kernel renderer receive no additional modifications, and the legacy
yellow option is unchanged. Six focused archive tests check both discs,
opening messages, every block/page, script preservation, placeholders,
additional labels, composition and rejection of foreign replacements.
Fresh native acceptance of both opening battle messages remains required on
the new image; CPU states from r2 must not be reused on changed media.

## Historical single-page yellow inventory

The 2026-09-07 inventory read both configured USA retail images without
modifying them. It decoded every populated field dialogue component in the
retail field group; there were no field parse failures. This is a field-text
inventory, not a complete gameplay or translation acceptance test.

| Inventory | Disc 1 | Disc 2 |
| --- | ---: | ---: |
| Field slots before the next FAT resource group | 768 | 768 |
| Fields with dialogue directories | 643 | 180 |
| Fields with native no-dialogue sentinels | 87 | 25 |
| CDMAKE placeholders for fields absent on this disc | 0 | 525 |
| Empty field slots | 38 | 38 |
| Dialogue IDs, including aliases and blank blocks | 18,182 | 6,154 |
| Eligible standalone speaker rows | 6,426 | 1,864 |
| Fields containing eligible rows | 379 | 106 |
| Multipage blocks requiring renderer review | 4,225 | 1,272 |
| Choice blocks preserved | 1,502 | 1,117 |
| Unidentified/ordinary/blank blocks preserved | 6,027 | 1,901 |
| Terminal-control blocks requiring review | 2 | 0 |

Disc duplicates and aliases are counted separately by dialogue ID; these
totals are not a count of unique lines in the story. The 38 empty slots are
730 through 767. A metadata record at the next slot begins other resource
types and prevents accidentally treating non-field archive assets as scenes.

The optional pass currently colors a verified name occupying the complete
first row of a single-page block. Exact party-name tokens and an explicit
list of labels observed in the retail inventory establish a speaker; capital
letters alone never do. Names in prose, choices, unknown labels, later pages,
or ambiguous control sequences remain unchanged and are counted for review.
Native dimensions, dialogue IDs, alias relationships, and all original
payload bytes remain intact. The only inserted payload bytes are the three
bytes of the shared renderer's opt-in marker. The writer rebuilds checked
16-bit offsets and refuses growth beyond the component's 65,535-byte limit.

Retail dialogue contains forms that authored-text validation intentionally
rejects: multiple IDs sharing an offset, unused data after the first Close,
and native variable-length controls whose conservative token interpretation
does not show a Close. The inventory reader preserves these forms without
relaxing `shared.tools.xgdialog`'s strict authored-text writer. The two
terminal-control cases are Disc 1 field 127/block 6 and field 209/block 98;
those blocks are preserved and left for control-flow review.

The kernel renderer implementation now lives at
`shared/tools/xgdialog_name_color.py`. Rico imports the same implementation
through its compatibility module; no kernel instructions changed during the
extraction. Its existing differential instruction tests still check branch
and load delays, the five native substitution tables, marker consumption,
both sprite halves/parities, and resetting the next queued block. Existing
boot-file, embedded FAT, and executable-region checks still pass.

`modules.definitive.dialogue.patch_disc_dialogue(image_path, disc,
yellow_names=False, replacements=None, include_text=False)` returns a mapping
of canonical file IDs to replacement bytes and a JSON audit. Supplied
translation replacements are read before the donor, then preserved in the
returned mapping. A changed field is rebuilt with canonical shared field
helpers, preserving every other compressed component byte-for-byte. The
caller must install the shared executable renderer if it enables markers.

The local full inventories are generated as
`builds/definitive-audit/dialogue-disc1.json` and `dialogue-disc2.json`. They
include field/file/block identities, original dimensions, source hashes,
text, classifications, and coverage limitations. Regenerate either with:

```powershell
python -m modules.definitive.dialogue '<retail image.bin>' --disc 1 --include-text --output builds/definitive-audit/dialogue-disc1.json
```

Validation: 14 focused dialogue/inventory safety tests and all 7 existing
Rico kernel-renderer tests passed. An in-memory pass rebuilt all 379 Disc 1
and 106 Disc 2 eligible fields without parse or rebuild failures; its audits
are `builds/definitive-audit/yellow-names-disc1.json` and
`yellow-names-disc2.json`. Full-profile checks and rebuilt-media
verification belong to the definitive build receipt. No emulator playthrough
or whole-game visual review has been performed for this option. Inline and
multipage speaker coloring, unidentified NPC labels, non-field text, menus,
battle text, and movie subtitles remain outside the current completed pass.
