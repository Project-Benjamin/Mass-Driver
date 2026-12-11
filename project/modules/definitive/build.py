"""Build original-campaign candidates from checked USA retail discs."""
from __future__ import annotations
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import shutil

from shared.tools.xgdisc import Mode2Image, streamed_movie_entries, XA_STORED_SECTOR_SIZE
from shared.tools.xenoiso_build import command_build
from shared.tools.xgdialog_name_color import patch_executable, verify_executable_image
from modules.definitive.options import Options
from modules.definitive.dialogue import patch_disc_dialogue
from modules.definitive.battle_dialogue import patch_battle_dialogue
from modules.definitive.restoration import build_restoration_replacements
from modules.definitive.frame_hp_fix import build_frame_hp_replacements
from modules.definitive.qol import patch_rewards
from modules.definitive.encounters import build_encounter_replacements

ROOT = Path(__file__).resolve().parents[2]
RETAIL_SHA256 = {
    1: "39c547a9afc6da15d847ef81a2c6cea1a6516bdfa562cf13b0999b04e8598bda",
    2: "5eab85c683d4d7087d345b587472db9c44df29b35ce66553c2626d26018b947e",
}
PLAYLIST = "Xenogears_Definitive.m3u"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class RetailDisc:
    def __init__(self, path, disc):
        if disc not in (1, 2):
            raise ValueError("Expected disc 1 or 2")
        self.disc = disc
        self.image = Mode2Image(path)
        self.entries = self.image.read_index()

    def read(self, canonical):
        physical = canonical - (5 if self.disc == 2 else 0)
        if not 0 <= physical < len(self.entries):
            raise ValueError(f"Resource {canonical} is outside disc {self.disc}")
        entry = self.entries[physical]
        if entry.kind == "empty" and entry.sector == 0 and entry.size == 0:
            return b""
        return self.image.extract_entry(entry)


def _require_evacuation_donor(path):
    message = "Nisan evacuation requires the checked USA retail Disc 1 donor"
    if path is None:
        raise ValueError(message)
    try:
        identity = digest(path)
    except OSError as error:
        raise ValueError(message) from error
    if identity != RETAIL_SHA256[1]:
        raise ValueError(message)


def _require_golgoda_donor(path):
    message = "Golgoda departure requires the checked USA retail Disc 1 donor"
    if path is None:
        raise ValueError(message)
    try:
        identity = digest(path)
    except OSError as error:
        raise ValueError(message) from error
    if identity != RETAIL_SHA256[1]:
        raise ValueError(message)


def prepare_disc(source: RetailDisc, options: Options, *, input_root=None, dialogue_root=None,
                 soylent_donor=None, soylent_base=None, nisan_donor=None):
    options.validate()
    if options.mass_driver and source.disc == 2 and (input_root is None or dialogue_root is None):
        raise ValueError("Mass Driver requires the checked campaign composition and explicit input/dialogue roots")
    if options.assault_preparation and source.disc == 2 and (input_root is None or dialogue_root is None):
        raise ValueError("Assault preparation requires explicit checked Mass Driver input/dialogue roots")
    if options.soylent and source.disc == 2 and (soylent_donor is None or soylent_base is None):
        raise ValueError("Soylent requires both pinned campaign donor images")
    if options.nisan and source.disc == 2 and nisan_donor is None:
        raise ValueError("Nisan requires the checked USA retail Disc 1 donor")
    if options.nortune and source.disc == 2 and nisan_donor is None:
        raise ValueError("Nortune requires the checked USA retail Disc 1 donor")
    if options.mutation and source.disc == 2 and nisan_donor is None:
        raise ValueError("First mutation response requires the checked USA retail Disc 1 donor")
    if options.anima and source.disc == 2 and nisan_donor is None:
        raise ValueError("Anima record visits require the checked USA retail Disc 1 donor")
    if options.evacuation and source.disc == 2:
        _require_evacuation_donor(nisan_donor)
    if options.golgoda and source.disc == 2:
        _require_golgoda_donor(nisan_donor)
    replacements, audit = {}, {}
    if options.bug_fixes:
        replacements, audit["bug_fixes"] = build_restoration_replacements(source.read)
    if options.weight_fix:
        from modules.definitive.body_weight import build_body_weight_replacements
        replacements, audit["body_weight"] = build_body_weight_replacements(
            source.read, replacements)
    if options.bug_fixes:
        # Finalize shared menus after both owners have composed their
        # exact retail preimages; their strict acceptance stays intact.
        replacements, frame_hp = build_frame_hp_replacements(source.read, replacements)
        audit["bug_fixes"].setdefault("repairs", {})["field_frame_hp"] = frame_hp
    if options.mass_driver and source.disc == 2:
        from modules.definitive.mass_driver_campaign import prepare_mass_driver_campaign
        replacements, audit["mass_driver"] = prepare_mass_driver_campaign(
            source.read, input_root=Path(input_root), dialogue_root=Path(dialogue_root),
            replacements=replacements)
    if options.evacuation and source.disc == 2:
        from modules.definitive.nisan_evacuation import prepare_nisan_evacuation
        replacements, audit["evacuation"] = prepare_nisan_evacuation(
            source.read, donor_disc=Path(nisan_donor), replacements=replacements)
    if options.golgoda and source.disc == 2:
        from modules.definitive.golgoda_departure import prepare_golgoda_departure
        replacements, audit["golgoda"] = prepare_golgoda_departure(
            source.read, donor_disc=Path(nisan_donor), replacements=replacements)
    if options.soylent and source.disc == 2:
        from modules.definitive.soylent_campaign import prepare_soylent_campaign
        replacements, audit["soylent"] = prepare_soylent_campaign(
            source.read, donor_disc=Path(soylent_donor), base_disc=Path(soylent_base),
            replacements=replacements)
    if options.nisan and source.disc == 2:
        from modules.definitive.nisan_campaign import prepare_nisan_campaign
        replacements, audit["nisan"] = prepare_nisan_campaign(
            source.read, donor_disc=Path(nisan_donor), replacements=replacements)
    if options.mahanon and source.disc == 2:
        from modules.definitive.mahanon_campaign import prepare_mahanon_campaign
        replacements, audit["mahanon"] = prepare_mahanon_campaign(
            source.read, replacements=replacements)
    if options.merkava and source.disc == 2:
        from modules.definitive.merkava_campaign import prepare_merkava_campaign
        replacements, audit["merkava"] = prepare_merkava_campaign(
            source.read, replacements=replacements)
    if options.nortune and source.disc == 2:
        from modules.definitive.nortune_campaign import prepare_nortune_campaign
        replacements, audit["nortune"] = prepare_nortune_campaign(
            source.read, donor_disc=Path(nisan_donor), replacements=replacements)
    if options.mutation and source.disc == 2:
        from modules.definitive.mutation_campaign import prepare_mutation_campaign
        replacements, audit["mutation"] = prepare_mutation_campaign(
            source.read, donor_disc=Path(nisan_donor), replacements=replacements)
    if options.anima and source.disc == 2:
        from modules.definitive.anima_campaign import prepare_anima_campaign
        replacements, audit["anima"] = prepare_anima_campaign(
            source.read, donor_disc=Path(nisan_donor), replacements=replacements)
    if options.merkava_search and source.disc == 2:
        from modules.definitive.merkava_search import prepare_merkava_search
        replacements, audit["merkava_search"] = prepare_merkava_search(
            source.read, replacements=replacements)
    if options.refuge and source.disc == 2:
        from modules.definitive.refuge_response import prepare_refuge_response
        replacements, audit["refuge"] = prepare_refuge_response(
            source.read, replacements=replacements)
    if options.assault_preparation and source.disc == 2:
        from modules.definitive.assault_preparation import prepare_assault_preparation
        replacements, audit["assault_preparation"] = prepare_assault_preparation(
            source.read, input_root=Path(input_root), dialogue_root=Path(dialogue_root),
            replacements=replacements)
    if options.assault_screening and source.disc == 2:
        from modules.definitive.assault_screening import prepare_assault_screening
        replacements, audit["assault_screening"] = prepare_assault_screening(
            source.read, replacements=replacements)
    if options.double_xp:
        replacements, audit["double_xp"] = patch_rewards(source.read, replacements)
    if options.encounters != "normal":
        encounter_patches, audit["encounters"] = build_encounter_replacements(source.read, mode=options.encounters)
        if replacements.keys() & encounter_patches.keys():
            raise ValueError("Encounter and mechanics patches overlap; explicit composition is required")
        replacements.update(encounter_patches)
    replacements, audit["dialogue"] = patch_disc_dialogue(
        source.image.path, source.disc, green_names=options.green_names,
        yellow_names=options.yellow_names,
        replacements=replacements)
    if options.green_names:
        replacements, audit["battle_dialogue"] = patch_battle_dialogue(source.read, replacements)
        replacements[22] = patch_executable(source.read(22), name_color="green")
    elif options.yellow_names:
        replacements[22] = patch_executable(source.read(22))
    return replacements, audit


def verify_resources(source: RetailDisc, output: Path, replacements: dict[int, bytes],
                     *, allocated_resources=()):
    actual = RetailDisc(output, source.disc)
    allocated = frozenset(allocated_resources)
    shift = 5 if source.disc == 2 else 0
    for canonical in allocated:
        physical = canonical - shift
        if (not 0 <= physical < len(source.entries)
                or canonical not in replacements or not replacements[canonical]):
            raise ValueError(f"Allocated resource {canonical} lacks a valid nonempty replacement")
        original = source.entries[physical]
        if original.kind != "empty" or original.sector != 0 or original.size != 0:
            raise ValueError(f"Allocated resource {canonical} is not an empty retail FAT slot")
    if len(actual.entries) != len(source.entries):
        raise ValueError("Rebuilt FAT entry count differs from retail")
    if actual.image.read_directories() != source.image.read_directories():
        raise ValueError("Rebuilt native directory lookup table differs from retail")
    movies = {entry.index: entry for entry in streamed_movie_entries(source.entries)}
    if {entry.index for entry in streamed_movie_entries(actual.entries)} != movies.keys():
        raise ValueError("Rebuilt streamed movie group changed")
    checked = 0
    movies_checked = 0
    allocations_checked = 0
    for entry in source.entries:
        canonical = entry.index + (5 if source.disc == 2 else 0)
        if canonical in allocated:
            if actual.entries[entry.index].kind != "file":
                raise ValueError(f"Allocated resource {canonical} was not installed as a file")
            if actual.read(canonical) != replacements[canonical]:
                raise ValueError(f"Allocated resource {canonical} differs from expected bytes")
            checked += 1
            allocations_checked += 1
            continue
        if actual.entries[entry.index].kind != entry.kind:
            raise ValueError(f"FAT record kind changed for {canonical}")
        if entry.kind != "file":
            following = entry.index + 1
            expected_sector = entry.sector
            if (following < len(source.entries) and source.entries[following].kind == "file"
                    and source.entries[following].sector == entry.sector):
                expected_sector = actual.entries[following].sector
            rebuilt = actual.entries[entry.index]
            if rebuilt.size != entry.size or rebuilt.sector != expected_sector:
                raise ValueError(f"Nonfile FAT metadata changed for {canonical}")
            continue
        if entry.index in movies:
            rebuilt = actual.entries[entry.index]
            if canonical in replacements or rebuilt.size != entry.size or rebuilt.sector != entry.sector:
                raise ValueError("Unselected movie extent was modified")
            sectors = entry.size // XA_STORED_SECTOR_SIZE
            if (actual.image.raw_sector_sha256(rebuilt.sector, sectors)
                    != source.image.raw_sector_sha256(entry.sector, sectors)):
                raise ValueError(f"Raw XA movie sectors changed for {canonical}")
            movies_checked += 1
            continue
        if canonical == 22:
            continue
        expected = replacements.get(canonical)
        if expected is None:
            expected = source.image.extract_entry(entry)
        if actual.read(canonical) != expected:
            raise ValueError(f"Rebuilt resource {canonical} differs from expected bytes")
        checked += 1
    boot = verify_executable_image(output, source.disc, replacements.get(22, source.read(22)))
    return {"resource_files_verified": checked, "raw_xa_movies_verified": movies_checked,
            "allocated_resources_verified": allocations_checked, "boot": boot,
            "runtime_status": "untested", "note": "Byte verification is not an emulator playthrough."}


def build(args):
    options = Options.load(args.options)
    if options.mass_driver and (not args.input_root or not args.dialogue_root):
        raise ValueError("Campaign Mass Driver integration requires --input-root and --dialogue-root")
    if options.assault_preparation and (not args.input_root or not args.dialogue_root):
        raise ValueError("Campaign assault preparation requires --input-root and --dialogue-root")
    if options.soylent and (not args.soylent_donor or not args.soylent_base):
        raise ValueError("Campaign Soylent integration requires --soylent-donor and --soylent-base")
    if options.nisan and not args.nisan_donor:
        raise ValueError("Campaign Nisan integration requires --nisan-donor")
    if options.nortune and not args.nisan_donor:
        raise ValueError("Campaign Nortune integration requires --nisan-donor")
    if options.mutation and not args.nisan_donor:
        raise ValueError("Campaign first mutation integration requires --nisan-donor")
    if options.anima and not args.nisan_donor:
        raise ValueError("Campaign Anima integration requires --nisan-donor")
    if options.evacuation:
        _require_evacuation_donor(args.nisan_donor)
    if options.golgoda:
        _require_golgoda_donor(args.nisan_donor)
    output = args.output.resolve()
    paths = {1: args.disc1.resolve(), 2: args.disc2.resolve()}
    if paths[1] == paths[2]:
        raise ValueError("Disc 1 and Disc 2 must be different files")
    sources = {}
    for disc, path in paths.items():
        if path == output or path.is_relative_to(output):
            raise ValueError("Source discs must be outside the build destination")
        identity = digest(path)
        if identity != RETAIL_SHA256[disc]:
            raise ValueError(f"Disc {disc} does not match the audited USA retail image: {identity}")
        sources[str(disc)] = {"path": str(path), "sha256": identity, "size": path.stat().st_size}
    if not args.prepare_only and (not args.xenoiso or not args.xenoiso.is_file()):
        raise ValueError("A configured Xenoiso executable is required")
    output.mkdir(parents=True, exist_ok=True)
    stage = output / "stage"
    stage.mkdir(exist_ok=False)
    manifest = {"format": "xenogears-definitive-build-v1", "options": asdict(options),
                "sources": sources, "discs": {}, "runtime_status": "untested",
                "scope": "Original retail two-disc campaign with selected repairs and presentation; each restored chapter has a separate audit. No standalone chapter startup or save format changes.",
                "completion": "Development candidate; restored chapter runtime acceptance and whole-game regression are recorded separately"}
    cues = []
    for disc in (1, 2):
        print(f"Auditing Disc {disc} and preparing selected changes...", flush=True)
        source = RetailDisc(paths[disc], disc)
        replacements, audit = prepare_disc(source, options,
            input_root=args.input_root, dialogue_root=args.dialogue_root,
            soylent_donor=args.soylent_donor, soylent_base=args.soylent_base,
            nisan_donor=args.nisan_donor)
        directory = stage / f"disc{disc}"
        directory.mkdir()
        files, records = [], []
        for canonical, data in sorted(replacements.items()):
            path = directory / f"{canonical:04}.bin"
            path.write_bytes(data)
            files.append((canonical, path))
            records.append({"canonical_id": canonical, "size": len(data),
                            "sha256": hashlib.sha256(data).hexdigest()})
        (directory / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
        record = {"replacements": records, "audit": f"stage/disc{disc}/audit.json"}
        manifest["discs"][str(disc)] = record
        if args.prepare_only:
            continue
        destination = output / f"Xenogears_Definitive_CD{disc}.bin"
        cue = destination.with_suffix(".cue")
        if destination.exists() or cue.exists():
            raise ValueError("Refusing to overwrite existing build media")
        allocations = audit.get("mass_driver", {}).get("allocated_resources", [])
        if allocations:
            from shared.tools.xgallocate import materialize_empty_disc2_resources
            if disc != 2:
                raise ValueError("Campaign resource allocations are restricted to Disc 2")
            intermediate = directory / "campaign-base.bin"
            ordinary = [(canonical, path) for canonical, path in files if canonical not in allocations]
            command_build(argparse.Namespace(xenoiso=args.xenoiso, source=paths[disc],
                          output=intermediate, replacement=ordinary, disc=disc, force=False))
            record["resource_allocation"] = materialize_empty_disc2_resources(
                intermediate, {canonical: replacements[canonical] for canonical in allocations},
                output_path=destination, expected_image_sha256=digest(intermediate))
            # The staging BIN is not launch media. Do not leave a second CUE
            # pointing at an intermediate that the release receipt excludes.
            intermediate.with_suffix(".cue").unlink()
            cue.write_text(f'FILE "{destination.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n', encoding="utf-8")
        elif files:
            command_build(argparse.Namespace(xenoiso=args.xenoiso, source=paths[disc],
                          output=destination, replacement=files, disc=disc, force=False))
        else:
            with paths[disc].open("rb") as src, destination.open("xb") as dst:
                shutil.copyfileobj(src, dst, 8 * 1024 * 1024)
            cue.write_text(f'FILE "{destination.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n', encoding="utf-8")
        print(f"Verifying every Disc {disc} resource and native boot executable...", flush=True)
        record["verification"] = verify_resources(source, destination, replacements,
                                                   allocated_resources=allocations)
        cues.append(cue.name)
    if not args.prepare_only:
        (output / PLAYLIST).write_text("\n".join(cues) + "\n", encoding="utf-8")
    path = output / "definitive-build-manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Recorded candidate manifest: {path}", flush=True)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--disc1", type=Path, required=True)
    parser.add_argument("--disc2", type=Path, required=True)
    parser.add_argument("--options", type=Path, default=ROOT / "modules/definitive/content/options.json")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--xenoiso", type=Path)
    parser.add_argument("--input-root", type=Path,
                        help="Pinned extracted Mass Driver inputs for the campaign composition")
    parser.add_argument("--dialogue-root", type=Path,
                        help="Current Mass Driver authored content for the campaign composition")
    parser.add_argument("--soylent-donor", type=Path, help="Pinned Perfect Works Disc 1 Soylent donor")
    parser.add_argument("--soylent-base", type=Path, help="Pinned normalized V166 Soylent base")
    parser.add_argument("--nisan-donor", type=Path, help="Checked USA retail Disc 1 Nisan maps")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--force", action="store_true", help="Registry compatibility; existing stage/media are never overwritten")
    args = parser.parse_args(argv)
    try:
        build(args)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
