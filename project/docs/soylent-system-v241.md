# Soylent System V241 standalone

The finished normal-combat build is **`soylent-v241-normal-final-20261020`**. Native checks passed the clinic, both patrol formations, rewards, Escape, Sufal and the completed original ending. Its 18 field resources, five title resources and 656 dialogue blocks retain the accepted R7 content; normal combat removes the two one-hit enemy archive replacements. V241 develops the Ignas Surface Soylent dungeon around its original story sequence, native title and saving, and Service Manifold patrols. It retains **18 rooms and 40 directed door routes**. Public packaging and combined-profile acceptance are separate.

| Normal-combat release | Status |
| --- | --- |
| BIN identity | **698,826,240 bytes**, SHA-256 `d497b1e22ebeab9eaeb009205720fe26a686124d55e40713e5d51b822c0b68b6` |
| Staged content | **34 replacements; 18 rooms; five title resources; 656 dialogue blocks** |
| Standalone combat option | **`one_hit_kills: false`** |

The earlier accepted release, **`soylent-v241-final-20261020`**, used one-hit combat. Its BIN was **698,826,240 bytes**, SHA-256 `2a44860269b442b5bfec02715d79411f53f6874b3a7926fe38a259e7658aa8cc`, with **36 replacements**. That identity and the evidence below describe the earlier media, not the normal-combat candidate.

Earlier native gameplay was tested with PCSX-ReARMed r26, Sony BIOS and audio decoding enabled, using ordinary pad input and private memory-card copies. No game RAM or progression flags were written by QA. That acceptance combines actual R7 run segments with earlier evidence for byte-identical installed content; it does not imply one uninterrupted New Game-to-finale run. Its battle checks used one-hit combat. The [normal gameplay record](../work/soylent-normal-20261020/normal-gameplay-acceptance.json) separately establishes normal victories, rewards and returns; the [independent normal audit](../work/soylent-normal-20261020/independent-normal-r1-audit.json) verifies all 34 installed resources and confirms the original Sufal encounter is on foot. The original ending and saving evidence remains recorded below, along with the desktop player's separate native-boot and save-routing check.

## Normal combat acceptance

The [clinic record](../work/soylent-normal-20261020/normal-clinic-native-qa.json), [patrol record](../work/soylent-normal-20261020/normal-r1-patrol-native-qa-ledger.json) and aggregate record above bind native pad-input checks to the normal image. Enemy current/max HP loaded as Guards 200, Cubes 180, Sufal supports 1,300 and giant 4,800. Native defense modes, counters, elemental absorption, ordinary healing and deathblows remained active. No game RAM or progression flags were written. The [normal profile suite](../work/soylent-development-20261019/v241-normal-profile-tests.log) passed: 987 tests run, two skips, 280.688 seconds.

## Dialogue and original scene

The guarded [dialogue pass](../modules/soylent_system/tools/surface_soylent_canonical_dialogue.py) changes **66 authored blocks in nine fields**. Its [revision ledger](../modules/soylent_system/content/soylent_dialogue_revision.json) checks every target's exact V240 text hash and dimensions, preserves non-layout controls, and excludes choice menus. Within that V240 inventory, **572 other stored blocks, all 26 menus, and original field-622 blocks 0–21 remain unchanged**. That pass reduces stored pages from 931 to 927; these totals include dormant donor text and precede the appended arrival and presentation windows.

The changes remove script walkthroughs from facility messages, replace the Intake boy's meme with a personal wish, make patient conversations less repetitive, and avoid patients explaining unrevealed causes as settled fact. Four native arrival windows establish the patient cover and assumed name, acknowledge Solaris, and use Fei, Elly, Citan and Fei portraits without printed speaker labels. Native tests verify the complete text, held-input separation, portrait clearing and returned movement. The fused bodies and final threat form one continuous event. The ending reports local production shutdown rather than a global cure. Existing medical terminology, clues, records and the PW foundation's names remain.

The [canonical scene adapter](../modules/soylent_system/tools/surface_soylent_canonical_scene.py) reconnects Elly's sword request, blood-mercy presentation, live address, Sophia echo, and Fei's response using retained original dialogue and checked native staging fragments. The original scene's concern is the afflicted people's suffering and Elly's response to it. The original English sequence is transcribed in [chapter 57, Soylent System Facility 1850](https://xenogears.us/static/media/57_Break_the_Seal.91e3ac4d1441388af9b9.txt), and the local [retail extraction](../work/soylent-development-20261019/retail-disc2-original.md) provides field/block locators.

The retained **FE60/FE61** handoff plays the original animated blood-mercy presentation. R7 native acceptance covers Sufal victory, the sword request, both Sophia echoes, the complete retained exchange, delayed completion commit, camera return, walking and the original ramp exit. The [R7 finale ledger](../work/soylent-development-20261019/v241-r7-sufal-ending-native-qa-ledger.json) records the exact inputs, screenshots and state checks.

The finale appends **seven windows** using the reviewed opening/closure wording, assigns each speaker's native portrait, and clears the portrait for neutral narration and the final receipt. It leaves **all 62 pre-existing field-622 blocks stored unchanged**, including original blocks 0–21. These seven copies do not increase the 66-block prose-revision count. Native R7 testing verifies every portrait and neutral window, including held Cross at the final receipt. Completion commits only after that acknowledgement closes; a secured repeat does not replay Sufal. Automated recovery checks retain the pending-victory path through the postbattle sequence.

## Title and native saving

The standalone title uses native **New Game / Continue / Sound** with no chapter selector. New Game retains the existing Soylent reset and party bootstrap. Continue follows native memory-card loading and does not run that New Game reset. The [title/save adapter](../modules/soylent_system/tools/surface_soylent_native_title.py) preserves the checked native font, image, and menu resources together.

The same standalone adapter repairs three inherited initial-state test bytes: Elly's two level bytes return from 70 to her captured **52**, and her Gear assignment returns from slot 10 to **Vierge (2)**. Her complete restored character record matches the captured record used by the current Mass Driver release. HP **335**, EP **66**, all other stats, experience, equipment, and every learned deathblow mask remain unchanged. Fei remains **53** and Citan **50** with their complete captured records. This modifies only standalone New Game resource **2595**, whose guarded output SHA-256 is `df2a8044cc17be44c9d510a7617e0fcb2d4d1d00fa255019680b7f5f1cb7a9b3`; the frozen donor/campaign input is unchanged. Existing cards are not rewritten.

Both save rooms explicitly initialize native return parameter **`0x0054`**:

| Save room | Field | Return entry |
| --- | ---: | ---: |
| Stabilization Ward | 590 | 0 |
| Generation Hall | 622 | 0 |

Generation entry 0 is the ordinary entrance landing at **(-700, -136)**. Actual native Save, a full Sony boot, Continue, walking and another Save-control interaction passed on R7. The completed save preserves campaign **`FBF0`**, appointment **`4005`** and native return parameter **`0054 = 0`**. All fifteen relocated crowd positions match their original native coordinates after cold Continue. See the [production/save ledger](../work/soylent-development-20261019/v241-r7-production-save-native-qa-ledger.json) and [completed-save ledger](../work/soylent-development-20261019/v241-r7-completed-save-native-qa-ledger.json). Earlier cards retain their saved arrival until saved again in this build; existing cards and savestates are not rewritten.

## Desktop launcher and save separation

Soylent uses a dedicated portable copy of the existing **DuckStation c66b** runtime, with separate settings, memory-card, savestate, cheats and patches folders. The shared registry's optional per-profile `emulator_tool` selects **`duckstation_soylent`** for Soylent; its executable path is configured privately in `project.local.json`. The default Mass Driver player remains unchanged.

The [real frontend boot report](../work/soylent-development-20261019/soylent-isolated-duckstation-boot.json) verifies native BIOS/kernel boot with accepted R7 media and memory-card routing under `work/soylent-player-20261020/emulator/memcards`. Source runtime settings remained unchanged and the existing emulator process was left running. This check establishes frontend boot and isolated storage; the native gameplay segments above were tested separately.

## Encounters and current combat option

Native clinic testing found that the physician's unused contact event could repeatedly interrupt his scheduled postbattle escape while Fei stood beside him. The guarded [contact adapter](../modules/soylent_system/tools/surface_soylent_clinic_collision.py) suppresses that contact event with native opcode CD. His solid collision, Cross interaction, battle, dialogue, and progression remain intact. A fresh field load is required to test this initialization change.

Native testing found ordinary approaches could stop outside the Resonance and Interface Annex return doors' 36-unit interaction reach because their physical seals have 44-unit effective radius. A guarded [return adapter](../modules/soylent_system/tools/surface_soylent_resonance_exit.py) widens only their two interaction half-bounds to `0x18` (64-unit reach). Resonance arrival 0 moves from `(340,120)` to `(300,80)`; Interface arrival 0 moves from `(-85,-230)` to `(-125,-190)`. Both move farther along their existing interior ray so held Cross cannot immediately exit again, and both have a continuous 16-unit player halo on the unchanged flat walkmesh. Layer, direction, camera, physical seals, original tone demonstration, leaf animation, and return destinations are preserved.

The [Quarantine floor controllers](../modules/soylent_system/tools/surface_soylent_quarantine_floor.py) provide ordinary Cross targets for the four diagnostic relays. Their original scenic ring actors float above the player's reachable height. Four hidden controllers on ordinary floor call the original ring actions, preserving their animation, tint, text, and toggle logic. Four blank actor records are inserted at the scripted/static boundary; every original actor record remains byte-identical, including the four relocated static model records. No room geometry or walkmesh changes.

The [encounter policy](../modules/soylent_system/encounters.py) activates random patrols only in the restricted **Service Manifold (565)**. It uses exact native Solaris field-551 formations **6 and 0**, containing two and four Security Cubes, at weights **3:1**. The movement window is **1,200 input ticks**, with one native encounter-timer entry. Native models, AI, arena, rewards and ordinary Escape remain together. Earlier Sony-firmware checks produced actual victories and ordinary Escape for both formations with one-hit combat. The [patrol notes](../modules/soylent_system/docs/v241-patrol-acceptance.md) identify their tested media; the [installed-payload relation audit](../work/soylent-development-20261019/v241-r7-historical-payload-relations.json) establishes their code and battle-resource identity with R7, before the normal-combat change.

The existing secured flag disables patrols on completed visits. The completed branch explicitly executes **F7 with count 0**, clearing a carried encounter timer rather than relying solely on the ordinary disable instruction. All other rooms have zero random weights. Human enemies and patients are not used as random encounters. The clinic's fixed slot 15 and Sufal's fixed slot 9 retain their formation records and remain excluded from random selection.

## Playable production rooms

Sorting's original maintenance floor was covered by an overhead static model; two feed targets also stood on excluded conveyor triangles. The guarded [Sorting adapter](../modules/soylent_system/tools/surface_soylent_sorting_floor.py) hides only roof node125 with native visibility flag `0x20` and moves the existing A/C targets onto the ordinary catwalk. Every model and walkmesh byte remains unchanged. R7 native testing verifies all three feed controls and safe forward commitment, alongside the retained Ward-return evidence.

The Core and Meld rooms have broad placeholder walkmesh planes rather than rendered walkable decks. Allowing free movement made the party walk through machinery or stand in air. The [Core control scene](../modules/soylent_system/tools/surface_soylent_core_control_scene.py) keeps the native machinery active, presents the existing Fusion/Pattern/Containment actions through one menu, and retains their exact staged choices and safe-commit gate. Its **Return** discards uncommitted settings; **Continue** commits only after the existing receipt closes. Both approaches use the same unobstructed machinery view.

The [Meld observation scene](../modules/soylent_system/tools/surface_soylent_meld_observation.py) keeps the party offscreen while the existing exchange uses native Elly, Fei and Citan portrait windows. It writes the existing witness flag only after the entire exchange closes, then offers **Continue** to Generation Hall or **Return** to the Core. Existing dialogue blocks remain stored unchanged; five speaker/presentation copies and one neutral choice block are appended. Neither scene adds lore, persistent flags, model geometry or a fictitious floor. Both explicitly clear carried encounter timers.

Meld uses the checked retail containment shot and original focal length, so the fused bodies are visible rather than cropped below the free-roam camera. Its menu explicitly remains open when its directing actor is offscreen. Native tests cover all three speaker portraits, held input, a fresh exit choice, both reciprocal destinations and the same composition on return.

Generation's [floor-control adapter](../modules/soylent_system/tools/surface_soylent_generation_floor.py) moves only the two invisible Save/confrontation anchors from excluded pool triangles onto the original illuminated entrance landing and containment rim. Native Save/cancel and boss confirmation/Not yet now work from ordinary approaches. All existing save, battle, story and progression actions remain exact; the new targets do not overlap each other or the arrival.

After mercy and on completed room loads, fifteen checked original crowd routines restore their native gathering positions. All seventeen authored survivor actors and their Cross scripts remain available. This keeps the emergency aisle traversable while preserving the approach queue before the finale. R7 native checks cover a relocated NPC conversation, a secured confrontation repeat with no battle, **622→623→622**, all four ordinary directions at emergency entry 1, and the complete entry-1-to-Save route. No jump or geometry change is needed.

Sorting's natural battle handoff failed on two emulator cores despite valid native enemy/arena dependencies; reducing its actor count or changing arena did not repair it. The release therefore does not enable encounters there. The native Service corridors supply the patrols, where both formations, victories and Escape work. This is a deliberate encounter-placement decision; the underlying camera-room battle handoff is not described as fixed.

**Normal combat is selected: `one_hit_kills: false`.** The [setting](../modules/soylent_system/content/playtest.json) leaves the audited donor enemy HP intact: clinic records **200/180**, Sufal support **1,300**, and the boss's Gear HP **4,800**. Native AI, rewards, misses, formation selection and Escape remain intact. Normal preparation stages 34 replacements, omitting the two one-hit enemy archives. Normal native checks passed the clinic battle, both two- and four-Cube patrol victories and Escape, and Sufal followed by the completed ending and ordinary field control. The patrols awarded 1,000/2,000 EXP per character. These are finite run segments, not one uninterrupted whole-dungeon playthrough. The receipt and manifest record the option actually built.

## Foundation and preservation

The V240 construction, intermediate identities and original donor contracts remain a frozen foundation beneath the final passes. The [R7 installed audit](../work/soylent-development-20261019/v241-r7-independent-payload-audit.json) verifies all 18 rooms and **656 stored dialogue blocks**. Field component changes remain confined to **5 (scripts), 6 (encounters), and 7 (dialogue)**. Model geometry, room graphics, textures, sprites, walkmeshes and trigger components remain unchanged. Among original actor records, only Sorting's roof visibility flag changes. Quarantine's four blank floor-controller records are inserted at the script/static boundary while all original records remain exact. Runtime scene staging moves the party and restores the fifteen native crowd positions.

The standalone profile now declares three source inputs:

- `mass_driver_base`: the pinned normalized V166 Disc 2 donor, unchanged.
- `pw_disc1`: the newly rebuilt official PW 0.10.2 story-script Disc 1 donor.
- `retail_disc2`: the clean retail Disc 2 input for native title resources.

The [donor restoration report](../work/soylent-development-20261019/donor-restoration.json) distinguishes the rebuilt Disc 1 image from the unavailable prior image:

| Disc 1 donor | SHA-256 |
| --- | --- |
| Rebuilt official 0.10.2 story-script image used now | `52ad103964db1c3937355e15ff1e1f5e5ac4f202c85f98abec79da81e0528600` |
| Unavailable historical donor | `c9f25ff33f89f660dd121bfd0900e2330e31ec24b9cc9765f9eda04f07f25bc0` |

The rebuilt image is **718,408,992 bytes**. It reproduces **all 34 V240 prepared resources byte for byte**, with the original source, donor, battle, music, intermediate, and final guards passing unchanged. It does not claim the lost image's identity. The normalized V166 source was not replaced with raw PW Disc 2.

## Earlier accepted evidence

- The [previous full-profile run](../work/soylent-development-20261019/v241-final-profile-tests.log) ran **987 tests in 288.913 seconds: 985 passed, two skipped**, before the normal-combat change. Its game content was identical to the accepted R7 image.
- The [installed audit](../work/soylent-development-20261019/v241-r7-independent-payload-audit.json) verifies all **36 replacements, 18 rooms, five title resources and 656 dialogue blocks** against the R7 contract. All 3,674 unlisted ordinary resources, 12 XA extents and executable bytes outside the embedded FAT match the pinned donor.
- [Fresh native New Game](../work/soylent-development-20261019/v241-r7-newgame-native-qa-ledger.json) verifies the four portraits, held input, complete text, portrait cleanup, walking and starting party statistics.
- [Native production and saving](../work/soylent-development-20261019/v241-r7-production-save-native-qa-ledger.json) verifies Sorting, Core, Meld, Generation entry and a real native save, without importing an older candidate's CPU state.
- [Native Sufal and ending](../work/soylent-development-20261019/v241-r7-sufal-ending-native-qa-ledger.json) verifies the original presentation and Sophia sequence, all seven new windows, held final commit, ramp exit, survivor interaction, secured repeat and reciprocal emergency route.
- [Completed save and cold Continue](../work/soylent-development-20261019/v241-r7-completed-save-native-qa-ledger.json) verifies preserved completion, all fifteen exact native crowd positions, ordinary movement and the Save control after a full process restart and Sony boot.
- The [historical-payload relation audit](../work/soylent-development-20261019/v241-r7-historical-payload-relations.json) supports carrying forward earlier clinic, Quarantine, Ward, annex and Service battle proofs for unchanged installed code/data. These retain their original tested-media scope and do not become a new uninterrupted run.

The earlier [R5 scene](../work/soylent-development-20261019/v241-r5-sufal-canonical-native-qa-ledger.md) and [R5 save](../work/soylent-development-20261019/v241-r5-generation-save-qa-ledger.json) records preserve the portrait inheritance and crowded-entry failures that prompted the final corrections. They describe historical candidates. R7 native evidence above verifies the corrected behavior with one-hit combat. Normal-combat acceptance is being checked separately. Public packaging and combined-profile acceptance remain separate; no release upload is implied.

For local play, identify the selected release with `python project.py status`, run `PLAY_SOYLENT_SYSTEM.cmd --check-only`, then use the launcher. The [player guide](soylent-system-player-guide.md) contains the route and puzzle solutions. Build and selection are explicit; a newer folder or familiar title screen alone does not identify the loaded candidate.
