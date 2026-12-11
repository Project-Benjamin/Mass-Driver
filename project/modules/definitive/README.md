# Xenogears Definitive

This is the independent `definitive` profile for the original USA retail campaign.
It is a development candidate, not a completed full-game restoration. It selects
no expansion modules, new scenes, new fields, or new save-state allocations.

The separate **`campaign`** profile combines this module with the guarded Mass
Driver and Soylent campaign adapters. It follows the original two-disc New Game and story,
with green speaker labels and live campaign progress. See
[campaign scope and acceptance](../../docs/campaign-restoration.md). The
standalone chapter startup and anthology selector are not used there.

Open `PATCH_XENOGEARS_DEFINITIVE.cmd` at the workspace root for the local patcher.
It checks both source disc identities, records immutable option selections, runs
the profile tests, creates separate BIN/CUE/M3U media, verifies every resource
and native lookup/boot table, then activates only the successful release.
`PLAY_DEFINITIVE.cmd` uses the normal checked project launcher. Existing disc
sources, saves, memory cards, chapter sources and donor contracts are preserved.

Available candidate switches: the documented bug-fix bundle, green existing
speaker labels across native field and battle-event pages, body weight affecting physical Attack and
readiness, double enemy XP, and no random encounters.
Green labels and body-weight combat are selected by the current defaults; XP and encounter changes
are off. Legacy yellow-name selections remain readable. Both field and world-map random dispatch are handled; forced
battle code is unchanged. Runtime verification of every feature is pending.

The bug-fix bundle includes the Mahanon Deus HP-halving camera guard, Def Up,
Charger recovery, Billy elemental-ammunition refresh, Gear-shop Ether amplifier
preservation, the Bulimy weight-gain cap correction, and native-verified item
descriptions. The Deus guard
uses one declared transient battle byte; no save format or story state changes.
Native CPU regression checks are separate from emulator gameplay acceptance.

Body-weight combat is an authored rule requested for this restoration. Each
character's retail starting weight is neutral. Weight gain raises physical
Attack and delays readiness, and loss does the reverse, with changes capped
at 20% Attack and ten readiness ticks. It consumes the native saved weight
bytes and introduces no save-format change. Gear and enemies keep their
existing rules; this is not a claim of a recovered developer formula.

The patcher also exports the supplied HD portraits as an uninstalled DuckStation
texture-pack candidate. These images retain their 256x256 dimensions. Native
console images cannot supply HD replacement textures by themselves.

Full fan translation, guessed names for unlabelled dialogue, all bugs/spells/items, half
encounters, persistent max gold, one-hit story mode and whole-game acceptance
remain unfinished. Incomplete switches reject a request instead of silently
emitting an unchanged image under a success label.

See `docs/definitive/status.md` at the workspace root for scope, evidence,
acceptance work, and links to detailed inventories.

```powershell
python project.py status definitive
python project.py tools
python project.py test definitive
python project.py build definitive --release my-unique-release --activate
python project.py play definitive --check-only
python project.py play definitive
```

The default options are in `content/options.json`. The patcher writes immutable
files in `content/selections/` and supplies one with `--patch-options`; it does
not overwrite another window's selection. Required extra dependency for HD
export: `python -m pip install -r modules/definitive/requirements.txt`.
Optional native CPU audit dependency:
`python -m pip install -r modules/definitive/requirements-audit.txt`.
