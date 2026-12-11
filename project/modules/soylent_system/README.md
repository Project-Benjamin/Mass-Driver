# Soylent System V241

This is the **Disc 2 Surface Soylent V241** standalone. The finished normal-combat build is `soylent-v241-normal-final-20261020`. Native checks passed the clinic, both patrol formations, rewards, Escape, Sufal and the completed ending. Its eighteen field resources, five title resources and 656 dialogue blocks retain the accepted R7 content. `project.py status soylent_system` identifies the selected release; the [technical notes](../../docs/soylent-system-v241.md) distinguish current verification from the earlier one-hit build's evidence.

The eighteen-room dungeon and forty directed door routes retain the clinic confrontation, two keycards, diagnostic and resonance puzzles, interface cutoff, recovery/save checkpoint, production decisions, Sufal confrontation, persistent shutdown, and reciprocal emergency return. Four native portrait windows establish the party's patient cover on New Game. V241 revises 66 authored dialogue blocks in nine fields and reconnects the original Elly sword request, blood-mercy presentation, Sophia echo, and Fei response. Seven appended finale windows provide correct portraits while preserving all 62 pre-existing field-622 blocks, including original blocks 0–21. The title uses native **New Game / Continue / Sound**. Both save rooms resume at entry 0; completed Generation Save/Continue preserves shutdown and ordinary movement.

Automated Security Cube patrols appear in the restricted Service Manifold, using native two- and four-Cube formations with ordinary Escape behavior. Completed local shutdown disables those patrols. Treatment rooms and survivor areas remain safe. Sorting exposes its maintenance catwalk with a roof cutaway and reachable feed controls. Core and Meld use contained native views with explicit choices and reciprocal exits. Fifteen original crowd routines restore native gathering positions after mercy and on completed loads, keeping the emergency aisle traversable and all seventeen authored survivor actors available. All model geometry, room graphics and walkmeshes are preserved; only Sorting's roof visibility flag changes among existing actor records. The V240 construction and intermediate checks remain the frozen foundation. Optional instructions, memoranda, care planning and shutdown-aware conversations remain.

The [player guide](../../docs/soylent-system-player-guide.md) gives the route and puzzle solutions. Normal-combat acceptance uses finite native battle and ending segments on the normal image. Earlier R7 route, presentation and Save/Continue evidence carries forward through exact installed-resource identity. This is not one uninterrupted full playthrough. Public packaging and combined-profile acceptance are separate.

Use `python project.py status` to identify the selected release, then `PLAY_SOYLENT_SYSTEM.cmd --check-only` before launching. New Game enters Soylent directly; Continue uses native saved data. Existing savestates can retain an earlier room's scripts or enemy data.

The profile selects **`duckstation_soylent`** through the shared registry's optional `emulator_tool`; configure its private executable path in `project.local.json`. This dedicated portable copy of the existing DuckStation c66b runtime keeps Soylent settings, memory cards, savestates, cheats and patches separate. The default Mass Driver player is unchanged. Its [real native-boot/card-routing check](../../work/soylent-normal-20261020/normal-final-duckstation-boot.json) verifies the selected normal image separately from gameplay. The [normal profile suite](../../work/soylent-development-20261019/v241-normal-profile-tests.log) passed with **987 tests run, two skips**, in **280.688 seconds**. See the [normal gameplay record](../../work/soylent-normal-20261020/normal-gameplay-acceptance.json).

Build from the project root with the project Python environment. Choose a new release name for each build; this is an illustrative local name:

```powershell
.\.venv\Scripts\python.exe project.py build soylent_system --release soylent-local-review-001 --activate
```

The standalone profile requires three explicit sources: **`mass_driver_base`**, the pinned normalized V166 Disc 2 donor; **`pw_disc1`**, the verified rebuilt official PW 0.10.2 story-script image; and **`retail_disc2`**, the clean retail input for native title resources. The rebuilt Disc 1 image has its own identity and reproduces all 34 V240 prepared resources exactly. The normalized V166 donor remains unchanged. Source paths belong in private `project.local.json`; [project.json](../../project.json) declares the profile.

Standalone New Game restores Elly's captured level **52** and **Vierge** assignment, removing three inherited test bytes. Her HP, stats, experience, equipment, and learned deathblows are preserved; Fei and Citan are unchanged. Continue preserves the actual saved party.

The combined profile instead composes reviewed Mass Driver, Surface Soylent, and Rico resources from its declared source variants. Standalone and combined acceptance remain separate.

The Quarantine keycard room (field 593) remains unoccupied: the doctor and patient do not spawn. Its terminal, keycard pickup, stored record, and return door retain their existing behavior. The other examination rooms retain their NPCs.

**Normal combat is selected: `one_hit_kills: false`.** The [setting](content/playtest.json) leaves the audited donor enemy HP intact: clinic records **200/180**, Sufal support **1,300**, and the boss's Gear HP **4,800**. Native AI, rewards, formation selection and Escape remain intact. The normal build stages 34 replacements instead of adding the two one-hit enemy archives. Native normal-combat checks passed clinic and Sufal victories and both patrol formations' victories and ordinary Escape. Earlier one-hit battle records remain historical evidence.

- [Campaign builder](build.py) and [base field builder](base.py)
- [V241 technical notes](../../docs/soylent-system-v241.md), [encounter policy](encounters.py), and [authored dialogue revision](content/soylent_dialogue_revision.json)
- [Authored content and donor plans](content/), [module tools](tools/), and [tests](tests/)
- [Historical V240 / content 1.1 notes](../../docs/soylent-system-polish-1.1.md) and [player guide](../../docs/soylent-system-player-guide.md)
- [Earlier final content 1.0 notes](../../docs/soylent-system-final-1.0.md)
- [Earlier V238 expansion notes](../../docs/soylent-system-v238.md) and [V237 completion notes](../../docs/soylent-system-v237.md)
- [Retained campaign guide](docs/surface-soylent-campaign.md), whose V233 release narrative and development endpoint describe historical builds
- [Shared resource/state ledger](../../shared/resources.json)

The original `tools/build_surface_soylent_campaign.py` and `tools/build_surface_soylent_dungeon.py` commands remain compatibility entry points.
