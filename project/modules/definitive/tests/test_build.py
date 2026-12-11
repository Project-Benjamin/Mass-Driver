"""Selection composition and disc-integrity regressions without a disc rebuild."""

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from modules.definitive import build
from modules.definitive.options import Options
from shared.tools.xgdisc import DirectoryEntry, IndexEntry


class CompositionTests(unittest.TestCase):
    def setUp(self):
        # Composition fixtures use invented payloads. Actual menu bytes and
        # fail-closed guards have separate retail/CPU coverage.
        frame_patch = patch.object(build, "build_frame_hp_replacements",
            side_effect=lambda _read, replacements: (dict(replacements), {}))
        self.frame_helper = frame_patch.start()
        self.addCleanup(frame_patch.stop)

    def source(self):
        return SimpleNamespace(disc=1, image=SimpleNamespace(path=Path("retail.bin")),
                               read=Mock(return_value=b"original executable"))

    def test_all_options_off_produces_no_replacements(self):
        source = self.source()
        with patch.object(build, "build_restoration_replacements") as mechanics, \
                patch.object(build, "patch_battle_dialogue") as battle_dialogue, \
                patch.object(build, "patch_rewards") as rewards, \
                patch.object(build, "build_encounter_replacements") as encounters, \
                patch.object(build, "patch_executable") as renderer, \
                patch.object(build, "patch_disc_dialogue", return_value=({}, {"runtime_status": "untested"})) as dialogue:
            replacements, audit = build.prepare_disc(source, Options(bug_fixes=False))
        self.assertEqual(replacements, {})
        self.assertEqual(set(audit), {"dialogue"})
        for operation in (mechanics, self.frame_helper, rewards, encounters, renderer, battle_dialogue):
            operation.assert_not_called()
        source.read.assert_not_called()
        dialogue.assert_called_once_with(source.image.path, 1, green_names=False,
                                         yellow_names=False, replacements={})

    def test_selected_patches_compose_without_losing_prior_resources(self):
        source = self.source()
        seen = {}

        def rewards(_reader, replacements):
            seen["rewards_input"] = dict(replacements)
            return {**replacements, 2618: b"double XP"}, {"applied": True}

        def dialogue(_path, _disc, *, green_names, yellow_names, replacements):
            seen["dialogue_input"] = dict(replacements)
            self.assertFalse(green_names)
            self.assertTrue(yellow_names)
            return {**replacements, 634: b"yellow name dialogue"}, {"applied": True}

        with patch.object(build, "build_restoration_replacements", return_value=({38: b"battle fix"}, {"applied": True})), \
                patch.object(build, "patch_rewards", side_effect=rewards), \
                patch.object(build, "build_encounter_replacements", return_value=({7: b"field encounters", 95: b"world encounters"}, {"applied": True})) as encounters, \
                patch.object(build, "patch_disc_dialogue", side_effect=dialogue), \
                patch.object(build, "patch_executable", return_value=b"yellow name renderer") as renderer:
            replacements, audit = build.prepare_disc(source, Options(yellow_names=True, double_xp=True, encounters="none"))
        self.assertEqual(seen["rewards_input"], {38: b"battle fix"})
        self.assertEqual(seen["dialogue_input"], {38: b"battle fix", 2618: b"double XP", 7: b"field encounters", 95: b"world encounters"})
        self.assertEqual(replacements, {**seen["dialogue_input"], 634: b"yellow name dialogue", 22: b"yellow name renderer"})
        self.assertEqual(set(audit), {"bug_fixes", "double_xp", "encounters", "dialogue"})
        encounters.assert_called_once_with(source.read, mode="none")
        source.read.assert_called_once_with(22)
        renderer.assert_called_once_with(b"original executable")

    def test_green_selection_uses_green_renderer_and_preserves_other_repairs(self):
        source = self.source()
        with patch.object(build, "build_restoration_replacements", return_value=({38: b"battle fix"}, {})), \
                patch.object(build, "patch_battle_dialogue",
                             side_effect=lambda _reader, replacements: (dict(replacements), {})) as battles, \
                patch.object(build, "patch_disc_dialogue", return_value=({38: b"battle fix", 634: b"marked names"}, {})) as dialogue, \
                patch.object(build, "patch_executable", return_value=b"green renderer") as renderer:
            replacements, _ = build.prepare_disc(source, Options(green_names=True))
        dialogue.assert_called_once_with(source.image.path, 1, green_names=True,
                                         yellow_names=False, replacements={38: b"battle fix"})
        renderer.assert_called_once_with(b"original executable", name_color="green")
        battles.assert_called_once_with(source.read, {38: b"battle fix", 634: b"marked names"})
        self.assertEqual(replacements, {38: b"battle fix", 634: b"marked names", 22: b"green renderer"})

    def test_frame_hp_finalizes_after_selected_weight_and_before_dialogue(self):
        for bug_fixes, weight_fix in ((False, False), (False, True), (True, False), (True, True)):
            with self.subTest(bug_fixes=bug_fixes, weight_fix=weight_fix):
                source = self.source()
                order = []
                restored = {38: b"restored battle", 2599: b"weight gain repair"}
                def restore(reader):
                    self.assertIs(reader, source.read)
                    order.append("restoration")
                    return dict(restored), {"repairs": {"prior": "retained"}}
                def weight(reader, previous):
                    self.assertIs(reader, source.read)
                    self.assertEqual(previous, restored if bug_fixes else {})
                    order.append("weight")
                    return {**previous, 38: b"weighted battle", 2599: b"weight gain repair"}, {}
                before_frame = restored if bug_fixes else {}
                if weight_fix:
                    before_frame = {**before_frame, 38: b"weighted battle", 2599: b"weight gain repair"}
                after_frame = {**before_frame, 2599: b"gain plus correct Frame HP"} if bug_fixes else before_frame
                def frame(reader, previous):
                    self.assertIs(reader, source.read)
                    self.assertEqual(previous, before_frame)
                    order.append("frame")
                    return dict(after_frame), {"id": "field_frame_hp_tier"}
                def dialogue(_path, _disc, **kwargs):
                    self.assertEqual(kwargs["replacements"], after_frame)
                    order.append("dialogue")
                    return dict(kwargs["replacements"]), {}
                self.frame_helper.reset_mock()
                self.frame_helper.side_effect = frame
                with patch.object(build, "build_restoration_replacements", side_effect=restore), \
                     patch("modules.definitive.body_weight.build_body_weight_replacements", side_effect=weight), \
                     patch.object(build, "patch_disc_dialogue", side_effect=dialogue):
                    result, audit = build.prepare_disc(source, Options(bug_fixes=bug_fixes, weight_fix=weight_fix))
                self.assertEqual(result, after_frame)
                self.assertEqual(order, (["restoration"] if bug_fixes else []) +
                    (["weight"] if weight_fix else []) + (["frame"] if bug_fixes else []) + ["dialogue"])
                self.assertEqual(self.frame_helper.call_count, int(bug_fixes))
                if bug_fixes:
                    self.assertEqual(audit["bug_fixes"]["repairs"],
                        {"prior": "retained", "field_frame_hp": {"id": "field_frame_hp_tier"}})
                else:
                    self.assertNotIn("bug_fixes", audit)

    def test_campaign_request_cannot_silently_emit_repair_only_disc(self):
        source = self.source()
        source.disc = 2
        with patch.object(build, "build_restoration_replacements") as repairs:
            with self.assertRaisesRegex(ValueError, "campaign composition"):
                build.prepare_disc(source, Options(mass_driver=True))
        repairs.assert_not_called()

    def test_evacuation_defaults_off_and_campaign_profile_enables_it(self):
        content = Path(__file__).resolve().parents[1] / "content"
        self.assertFalse(Options().evacuation)
        self.assertFalse(Options.load(content / "options.json").evacuation)
        self.assertTrue(Options.load(content / "campaign_options.json").evacuation)
        self.assertTrue(Options.from_dict({"evacuation": True}).evacuation)
        for value in (1, "true", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Options.from_dict({"evacuation": value})

    def test_evacuation_donor_is_checked_before_mechanics_or_dialogue(self):
        source = self.source(); source.disc = 2
        with patch.object(build, "build_restoration_replacements") as repairs, \
             patch.object(build, "patch_disc_dialogue") as dialogue:
            with self.assertRaisesRegex(ValueError, "checked USA retail Disc 1"):
                build.prepare_disc(source, Options(evacuation=True))
            with patch.object(build, "digest", return_value="foreign"):
                with self.assertRaisesRegex(ValueError, "checked USA retail Disc 1"):
                    build.prepare_disc(source, Options(evacuation=True),
                                       nisan_donor=Path("wrong-disc.bin"))
            with patch.object(build, "digest", side_effect=FileNotFoundError):
                with self.assertRaisesRegex(ValueError, "checked USA retail Disc 1"):
                    build.prepare_disc(source, Options(evacuation=True),
                                       nisan_donor=Path("absent.bin"))
        repairs.assert_not_called(); dialogue.assert_not_called()
        source.read.assert_not_called()

    def test_evacuation_cli_guard_runs_before_creating_an_output(self):
        # Remaining arguments intentionally do not exist: an invalid donor
        # must fail before output paths, source readers or staged work.
        args = SimpleNamespace(options=Path("options.json"), nisan_donor=None)
        with patch.object(build.Options, "load", return_value=Options(evacuation=True)), \
             patch.object(build, "RetailDisc") as reader:
            with self.assertRaisesRegex(ValueError, "checked USA retail Disc 1"):
                build.build(args)
        reader.assert_not_called()

    def test_evacuation_does_not_touch_disc1_or_default_disc2(self):
        for disc, enabled in ((1, True), (2, False)):
            source = self.source(); source.disc = disc
            with patch.object(build, "digest") as donor, \
                 patch("modules.definitive.nisan_evacuation.prepare_nisan_evacuation") as evacuation, \
                 patch.object(build, "patch_disc_dialogue", return_value=({}, {})):
                result, audit = build.prepare_disc(
                    source, Options(bug_fixes=False, evacuation=enabled))
            self.assertEqual(result, {}); self.assertEqual(set(audit), {"dialogue"})
            donor.assert_not_called(); evacuation.assert_not_called()
            source.read.assert_not_called()

    def test_evacuation_composes_after_mass_driver_and_before_green_dialogue(self):
        source = self.source(); source.disc = 2
        mission = {1840: b"Mass Driver story", 2058: b"control room"}
        evacuation = {**mission, 1840: b"Mass Driver plus evacuation", 844: b"street", 845: b"graphics"}
        archive = {**evacuation, 1842: b"archive story", 842: b"archive"}
        marked = {**archive, 844: b"street with green names"}
        with patch.object(build, "digest", return_value=build.RETAIL_SHA256[1]) as donor, \
             patch("modules.definitive.mass_driver_campaign.prepare_mass_driver_campaign",
                   return_value=(mission, {})) as mass_driver, \
             patch("modules.definitive.nisan_evacuation.prepare_nisan_evacuation",
                   return_value=(evacuation, {})) as incident, \
             patch("modules.definitive.anima_campaign.prepare_anima_campaign",
                   return_value=(archive, {})) as anima, \
             patch.object(build, "patch_disc_dialogue", return_value=(marked, {})) as dialogue, \
             patch.object(build, "patch_battle_dialogue",
                          side_effect=lambda _reader, replacements: (dict(replacements), {})), \
             patch.object(build, "patch_executable", return_value=b"green renderer"):
            result, audit = build.prepare_disc(source,
                Options(bug_fixes=False, mass_driver=True, evacuation=True,
                        anima=True, green_names=True), input_root=Path("inputs"),
                dialogue_root=Path("dialogue"), nisan_donor=Path("retail-disc1.bin"))
        donor.assert_called_once_with(Path("retail-disc1.bin"))
        mass_driver.assert_called_once_with(source.read, input_root=Path("inputs"),
            dialogue_root=Path("dialogue"), replacements={})
        incident.assert_called_once_with(source.read, donor_disc=Path("retail-disc1.bin"),
                                         replacements=mission)
        anima.assert_called_once_with(source.read, donor_disc=Path("retail-disc1.bin"),
                                     replacements=evacuation)
        dialogue.assert_called_once_with(source.image.path, 2, green_names=True,
                                         yellow_names=False, replacements=archive)
        self.assertEqual(result, {**marked, 22: b"green renderer"})
        self.assertEqual(set(audit), {"mass_driver", "evacuation", "anima",
                                     "dialogue", "battle_dialogue"})

    def test_golgoda_defaults_off_and_campaign_profile_enables_it(self):
        content = Path(__file__).resolve().parents[1] / "content"
        self.assertFalse(Options().golgoda)
        self.assertFalse(Options.load(content / "options.json").golgoda)
        self.assertTrue(Options.load(content / "campaign_options.json").golgoda)
        self.assertTrue(Options.from_dict({"golgoda": True}).golgoda)
        for value in (1, "true", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Options.from_dict({"golgoda": value})

    def test_golgoda_donor_is_checked_before_mechanics_or_dialogue(self):
        source = self.source(); source.disc = 2
        with patch.object(build, "build_restoration_replacements") as repairs, \
             patch.object(build, "patch_disc_dialogue") as dialogue:
            with self.assertRaisesRegex(ValueError, "Golgoda.*checked USA retail Disc 1"):
                build.prepare_disc(source, Options(golgoda=True))
            with patch.object(build, "digest", return_value="foreign"):
                with self.assertRaisesRegex(ValueError, "Golgoda.*checked USA retail Disc 1"):
                    build.prepare_disc(source, Options(golgoda=True),
                                       nisan_donor=Path("wrong-disc.bin"))
            with patch.object(build, "digest", side_effect=FileNotFoundError):
                with self.assertRaisesRegex(ValueError, "Golgoda.*checked USA retail Disc 1"):
                    build.prepare_disc(source, Options(golgoda=True),
                                       nisan_donor=Path("absent.bin"))
        repairs.assert_not_called(); dialogue.assert_not_called()
        source.read.assert_not_called()

    def test_golgoda_cli_guard_runs_before_creating_an_output(self):
        # Invalid donor must fail before output resolution or source staging.
        args = SimpleNamespace(options=Path("options.json"), nisan_donor=None)
        with patch.object(build.Options, "load", return_value=Options(golgoda=True)), \
             patch.object(build, "RetailDisc") as reader:
            with self.assertRaisesRegex(ValueError, "Golgoda.*checked USA retail Disc 1"):
                build.build(args)
        reader.assert_not_called()

    def test_golgoda_does_not_touch_disc1_or_default_disc2(self):
        for disc, enabled in ((1, True), (2, False)):
            source = self.source(); source.disc = disc
            with patch.object(build, "digest") as donor, \
                 patch("modules.definitive.golgoda_departure.prepare_golgoda_departure") as departure, \
                 patch.object(build, "patch_disc_dialogue", return_value=({}, {})):
                result, audit = build.prepare_disc(source, Options(bug_fixes=False, golgoda=enabled))
            self.assertEqual(result, {}); self.assertEqual(set(audit), {"dialogue"})
            donor.assert_not_called(); departure.assert_not_called(); source.read.assert_not_called()

    def test_golgoda_composes_after_evacuation_before_green_dialogue(self):
        source = self.source(); source.disc = 2
        mission = {1840: b"Mass Driver story", 2058: b"control room"}
        evacuation = {**mission, 1840: b"Mass Driver plus evacuation", 844: b"street"}
        golgoda = {**evacuation, 1840: b"all three617 adapters", 846: b"dock", 847: b"dock graphics"}
        archive = {**golgoda, 1842: b"archive story", 842: b"archive"}
        marked = {**archive, 846: b"dock with green names"}
        with patch.object(build, "digest", return_value=build.RETAIL_SHA256[1]), \
             patch("modules.definitive.mass_driver_campaign.prepare_mass_driver_campaign",
                   return_value=(mission, {})) as mass_driver, \
             patch("modules.definitive.nisan_evacuation.prepare_nisan_evacuation",
                   return_value=(evacuation, {})) as incident, \
             patch("modules.definitive.golgoda_departure.prepare_golgoda_departure",
                   return_value=(golgoda, {})) as departure, \
             patch("modules.definitive.anima_campaign.prepare_anima_campaign",
                   return_value=(archive, {})) as anima, \
             patch.object(build, "patch_disc_dialogue", return_value=(marked, {})) as dialogue, \
             patch.object(build, "patch_battle_dialogue",
                          side_effect=lambda _reader, replacements: (dict(replacements), {})), \
             patch.object(build, "patch_executable", return_value=b"green renderer"):
            result, audit = build.prepare_disc(source,
                Options(bug_fixes=False, mass_driver=True, evacuation=True,
                        golgoda=True, anima=True, green_names=True),
                input_root=Path("inputs"), dialogue_root=Path("dialogue"),
                nisan_donor=Path("retail-disc1.bin"))
        mass_driver.assert_called_once_with(source.read, input_root=Path("inputs"),
            dialogue_root=Path("dialogue"), replacements={})
        incident.assert_called_once_with(source.read, donor_disc=Path("retail-disc1.bin"), replacements=mission)
        departure.assert_called_once_with(source.read, donor_disc=Path("retail-disc1.bin"), replacements=evacuation)
        anima.assert_called_once_with(source.read, donor_disc=Path("retail-disc1.bin"), replacements=golgoda)
        dialogue.assert_called_once_with(source.image.path, 2, green_names=True,
                                         yellow_names=False, replacements=archive)
        self.assertEqual(result, {**marked, 22: b"green renderer"})
        self.assertEqual(set(audit), {"mass_driver", "evacuation", "golgoda", "anima",
                                     "dialogue", "battle_dialogue"})

    def test_soylent_request_requires_both_pinned_donors_before_any_changes(self):
        source = self.source()
        source.disc = 2
        with patch.object(build, "build_restoration_replacements") as repairs:
            for kwargs in ({}, {"soylent_donor": Path("disc1.bin")},
                           {"soylent_base": Path("base.bin")}):
                with self.assertRaisesRegex(ValueError, "both pinned"):
                    build.prepare_disc(source, Options(soylent=True), **kwargs)
        repairs.assert_not_called()

    def test_weight_only_selection_reaches_native_composer(self):
        source = self.source()
        with patch.object(build, "build_restoration_replacements") as repairs, \
                patch("modules.definitive.body_weight.build_body_weight_replacements",
                      return_value=({38: b"weighted battle", 2599: b"gain cap"}, {"applied": True})) as weight, \
                patch.object(build, "patch_disc_dialogue",
                             side_effect=lambda *args, **kw: (kw["replacements"], {})):
            result, audit = build.prepare_disc(source, Options(bug_fixes=False, weight_fix=True))
        repairs.assert_not_called()
        self.frame_helper.assert_not_called()
        weight.assert_called_once_with(source.read, {})
        self.assertEqual(result, {38: b"weighted battle", 2599: b"gain cap"})
        self.assertEqual(audit["body_weight"], {"applied": True})

    def test_nisan_request_requires_checked_donor_before_any_changes(self):
        source = self.source()
        source.disc = 2
        with patch.object(build, "build_restoration_replacements") as repairs:
            with self.assertRaisesRegex(ValueError, "USA retail Disc 1"):
                build.prepare_disc(source, Options(nisan=True))
        repairs.assert_not_called()

    def test_mutation_request_requires_checked_donor_before_any_changes(self):
        source = self.source()
        source.disc = 2
        with patch.object(build, "build_restoration_replacements") as repairs:
            with self.assertRaisesRegex(ValueError, "USA retail Disc 1"):
                build.prepare_disc(source, Options(mutation=True))
        repairs.assert_not_called()

    def test_nortune_request_requires_checked_donor_before_any_changes(self):
        source = self.source()
        source.disc = 2
        with patch.object(build, "build_restoration_replacements") as repairs:
            with self.assertRaisesRegex(ValueError, "USA retail Disc 1"):
                build.prepare_disc(source, Options(nortune=True))
        repairs.assert_not_called()

    def test_campaign_story_and_green_names_receive_composed_weight_repairs(self):
        source = self.source()
        source.disc = 2
        repaired = {38: b"known battle repairs", 2594: b"correct tooltips"}
        weighted = {**repaired, 38: b"repairs plus body weight", 2599: b"gain cap"}
        integrated = {**weighted, 1840: b"story hook", 2058: b"control room"}
        restored = {**integrated, 1952: b"Soylent hook", 1850: b"Soylent ending"}
        hub = {**restored, 1842: b"Nisan story hook", 796: b"Nisan cathedral"}
        wreck = {**hub, 1912: b"Mahanon wreck", 1916: b"Razael records"}
        infiltration = {**wreck, 1842: b"Nisan and Merkava story hooks", 822: b"Merkava entrance"}
        approach = {**infiltration, 1842: b"Nisan, Merkava and Nortune hooks", 834: b"Nortune approach"}
        response = {**approach, 1842: b"All four story adapters", 838: b"First response"}
        with patch.object(build, "build_restoration_replacements", return_value=(repaired, {})), \
                patch("modules.definitive.body_weight.build_body_weight_replacements",
                      return_value=(weighted, {})) as weight, \
                patch("modules.definitive.mass_driver_campaign.prepare_mass_driver_campaign",
                      return_value=(integrated, {})) as mission, \
                patch("modules.definitive.soylent_campaign.prepare_soylent_campaign",
                      return_value=(restored, {})) as soylent, \
                patch("modules.definitive.nisan_campaign.prepare_nisan_campaign",
                      return_value=(hub, {})) as nisan, \
                patch("modules.definitive.mahanon_campaign.prepare_mahanon_campaign",
                      return_value=(wreck, {})) as mahanon, \
                patch("modules.definitive.merkava_campaign.prepare_merkava_campaign",
                      return_value=(infiltration, {})) as merkava, \
                patch("modules.definitive.nortune_campaign.prepare_nortune_campaign",
                      return_value=(approach, {})) as nortune, \
                patch("modules.definitive.mutation_campaign.prepare_mutation_campaign",
                      return_value=(response, {})) as mutation, \
                patch.object(build, "patch_battle_dialogue",
                             side_effect=lambda _reader, replacements: (dict(replacements), {})), \
                patch.object(build, "patch_disc_dialogue", return_value=(response, {})) as dialogue, \
                patch.object(build, "patch_executable", return_value=b"green renderer"):
            result, audit = build.prepare_disc(
                source, Options(green_names=True, mass_driver=True, soylent=True,
                                nisan=True, mahanon=True, merkava=True, nortune=True,
                                mutation=True, weight_fix=True),
                input_root=Path("inputs"), dialogue_root=Path("dialogue"),
                soylent_donor=Path("donor.bin"), soylent_base=Path("normalized.bin"),
                nisan_donor=Path("retail-disc1.bin"))
        weight.assert_called_once_with(source.read, repaired)
        mission.assert_called_once_with(source.read, input_root=Path("inputs"),
                                        dialogue_root=Path("dialogue"), replacements=weighted)
        soylent.assert_called_once_with(source.read, donor_disc=Path("donor.bin"),
                                       base_disc=Path("normalized.bin"), replacements=integrated)
        nisan.assert_called_once_with(source.read, donor_disc=Path("retail-disc1.bin"),
                                     replacements=restored)
        mahanon.assert_called_once_with(source.read, replacements=hub)
        merkava.assert_called_once_with(source.read, replacements=wreck)
        nortune.assert_called_once_with(source.read, donor_disc=Path("retail-disc1.bin"),
                                       replacements=infiltration)
        mutation.assert_called_once_with(source.read, donor_disc=Path("retail-disc1.bin"),
                                         replacements=approach)
        dialogue.assert_called_once_with(source.image.path, 2, green_names=True,
                                         yellow_names=False, replacements=response)
        self.assertEqual(result[38], b"repairs plus body weight")
        self.assertEqual(result[2594], b"correct tooltips")
        self.assertEqual(result[22], b"green renderer")
        self.assertEqual(result[1952], b"Soylent hook")
        self.assertEqual(result[1842], b"All four story adapters")
        self.assertEqual(result[1916], b"Razael records")
        self.assertEqual(result[822], b"Merkava entrance")
        self.assertEqual(result[834], b"Nortune approach")
        self.assertEqual(result[838], b"First response")
        self.assertEqual(set(audit), {"bug_fixes", "body_weight", "mass_driver",
                                     "soylent", "nisan", "mahanon", "merkava", "nortune",
                                     "mutation", "dialogue", "battle_dialogue"})

    def test_anima_request_requires_checked_donor_before_any_changes(self):
        source = self.source(); source.disc = 2
        with patch.object(build, "build_restoration_replacements") as mechanics:
            with self.assertRaisesRegex(ValueError, "Anima"):
                build.prepare_disc(source, Options(anima=True))
        mechanics.assert_not_called(); source.read.assert_not_called()

    def test_anima_composes_after_mutation_before_dialogue(self):
        source = self.source(); source.disc = 2
        prior = {1842: b"mutation story", 840: b"patient room"}
        after = {**prior, 1842: b"anima story", 842: b"archive"}
        with patch("modules.definitive.mutation_campaign.prepare_mutation_campaign",
                   return_value=(prior, {})) as mutation, \
             patch("modules.definitive.anima_campaign.prepare_anima_campaign",
                   return_value=(after, {})) as anima, \
             patch.object(build, "patch_disc_dialogue", return_value=(after, {})) as dialogue:
            result, audit = build.prepare_disc(source,
                Options(bug_fixes=False, mutation=True, anima=True),
                nisan_donor=Path("retail-disc1.bin"))
        mutation.assert_called_once_with(source.read, donor_disc=Path("retail-disc1.bin"), replacements={})
        anima.assert_called_once_with(source.read, donor_disc=Path("retail-disc1.bin"), replacements=prior)
        dialogue.assert_called_once_with(source.image.path, 2, green_names=False,
                                        yellow_names=False, replacements=after)
        self.assertEqual(result, after); self.assertEqual(set(audit), {"mutation", "anima", "dialogue"})

    def test_overlap_rejects_before_dialogue_or_executable_can_be_published(self):
        source = self.source()
        with patch.object(build, "build_restoration_replacements", return_value=({38: b"battle fix"}, {})), \
                patch.object(build, "build_encounter_replacements", return_value=({38: b"conflicting change"}, {})), \
                patch.object(build, "patch_disc_dialogue") as dialogue, \
                patch.object(build, "patch_executable") as renderer:
            with self.assertRaisesRegex(ValueError, "overlap"):
                build.prepare_disc(source, Options(yellow_names=True, encounters="none"))
        dialogue.assert_not_called()
        renderer.assert_not_called()

    def test_unfinished_retranslation_cannot_trigger_partial_build(self):
        source = self.source()
        with patch.object(build, "build_restoration_replacements") as mechanics, \
                patch.object(build, "patch_disc_dialogue") as dialogue:
            with self.assertRaisesRegex(ValueError, "retranslation"):
                build.prepare_disc(source, Options(retranslation=True))
        mechanics.assert_not_called()
        dialogue.assert_not_called()
        source.read.assert_not_called()


def fake_disc(disc=1):
    """Minimal FAT with one data resource, one boot file, and native metadata."""
    shift = 5 if disc == 2 else 0
    boot = 22 - shift
    entries = [IndexEntry(index, 0, 0, "empty") for index in range(23)]
    entries[0] = IndexEntry(0, 50, 8, "file")
    entries[1] = IndexEntry(1, 0xFFFFFE, 0xFF000000, "metadata")
    entries[boot] = IndexEntry(boot, 60, 4, "file")
    payloads = {0: b"original", boot: b"boot"}
    image = SimpleNamespace(path=Path(f"disc{disc}.bin"),
        read_directories=Mock(return_value=[DirectoryEntry(0, 22 - shift), DirectoryEntry(4, 424 - shift)]),
        extract_entry=lambda entry: payloads[entry.index])
    return SimpleNamespace(disc=disc, entries=entries, image=image, payloads=payloads,
        read=lambda canonical: payloads[canonical - shift])


class ResourceVerificationTests(unittest.TestCase):
    def verify(self, source, actual, replacements=None):
        with patch.object(build, "RetailDisc", return_value=actual), \
                patch.object(build, "verify_executable_image", return_value={"verified": True}) as boot:
            report = build.verify_resources(source, Path("rebuilt.bin"), replacements or {})
        return report, boot

    def test_relocated_files_and_selected_patches_pass_on_both_disc_namespaces(self):
        for disc in (1, 2):
            with self.subTest(disc=disc):
                source, actual = fake_disc(disc), fake_disc(disc)
                canonical = 5 if disc == 2 else 0
                actual.entries[0] = replace(actual.entries[0], sector=900, size=7)
                actual.payloads[0] = b"patched"
                report, boot = self.verify(source, actual, {canonical: b"patched", 22: b"patched boot"})
                self.assertEqual(report["resource_files_verified"], 1)
                self.assertEqual(report["runtime_status"], "untested")
                boot.assert_called_once_with(Path("rebuilt.bin"), disc, b"patched boot")

    def test_corrupted_native_directory_table_is_rejected_with_intact_files(self):
        source, actual = fake_disc(), fake_disc()
        actual.image.read_directories.return_value[1] = DirectoryEntry(4, 425)
        with self.assertRaisesRegex(ValueError, "directory lookup"):
            self.verify(source, actual)

    def test_changed_nonfile_metadata_is_rejected_even_with_same_kind(self):
        source, actual = fake_disc(), fake_disc()
        actual.entries[1] = replace(actual.entries[1], size=0xFF000001)
        with self.assertRaisesRegex(ValueError, "Nonfile FAT metadata"):
            self.verify(source, actual)

    def test_metadata_group_start_tracks_its_relocated_following_file(self):
        source, actual = fake_disc(), fake_disc()
        # A group marker and its first file share a start sector. The legacy
        # rebuild may move the group, but may not change its count/size value.
        source.entries[1] = IndexEntry(1, 70, 0xFFFFFFFD, "metadata")
        actual.entries[1] = replace(source.entries[1], sector=700)
        source.entries[2] = IndexEntry(2, 70, 5, "file")
        actual.entries[2] = replace(source.entries[2], sector=700)
        source.payloads[2] = actual.payloads[2] = b"group"
        report, _ = self.verify(source, actual)
        self.assertEqual(report["resource_files_verified"], 2)
        actual.entries[1] = replace(actual.entries[1], sector=701)
        with self.assertRaisesRegex(ValueError, "Nonfile FAT metadata"):
            self.verify(source, actual)

    def test_empty_and_terminator_metadata_cannot_move(self):
        for index, before in [(2, IndexEntry(2, 0, 0, "empty")),
                              (21, IndexEntry(21, 0xFFFFFF, 0, "metadata"))]:
            with self.subTest(index=index):
                source, actual = fake_disc(), fake_disc()
                source.entries[index] = before
                actual.entries[index] = replace(before, sector=before.sector + 1)
                with self.assertRaisesRegex(ValueError, "Nonfile FAT metadata"):
                    self.verify(source, actual)

    def test_xa_movies_use_raw_sector_hashes_and_reject_stream_corruption(self):
        source, actual = fake_disc(), fake_disc()
        for disc in (source, actual):
            disc.entries[0] = IndexEntry(0, 41, 0xFFFFFFFF, "metadata")
            disc.entries[1] = IndexEntry(1, 41, 2336, "file")
            disc.entries[2] = IndexEntry(2, 42, 0, "metadata")
            disc.entries[3] = IndexEntry(3, 42, 5, "file")
            disc.payloads[3] = b"after"
            disc.image.raw_sector_sha256 = Mock(return_value="movie-sector-hash")
            # No logical payload is provided for movie 1; a mistaken 2048-byte
            # extraction would fail instead of being silently accepted here.
        report, _ = self.verify(source, actual)
        self.assertEqual(report["raw_xa_movies_verified"], 1)
        source.image.raw_sector_sha256.assert_called_once_with(41, 1)
        actual.image.raw_sector_sha256.assert_called_once_with(41, 1)
        actual.image.raw_sector_sha256.return_value = "corrupted-video-or-audio"
        with self.assertRaisesRegex(ValueError, "Raw XA movie sectors"):
            self.verify(source, actual)
        actual.image.raw_sector_sha256.return_value = "movie-sector-hash"
        with self.assertRaisesRegex(ValueError, "Unselected movie extent"):
            self.verify(source, actual, {1: b"unauthorized movie replacement"})

    def test_rebuilt_file_corruption_and_discarded_patch_are_rejected(self):
        for replacements, payload in [({}, b"corrupt!"), ({0: b"patched"}, b"original")]:
            with self.subTest(replacements=replacements):
                source, actual = fake_disc(), fake_disc()
                actual.payloads[0] = payload
                with self.assertRaisesRegex(ValueError, "differs from expected bytes"):
                    self.verify(source, actual, replacements)

    def test_file_record_kind_and_fat_length_changes_are_rejected(self):
        source, actual = fake_disc(), fake_disc()
        actual.entries[0] = replace(actual.entries[0], kind="empty")
        with self.assertRaisesRegex(ValueError, "record kind"):
            self.verify(source, actual)
        actual = fake_disc()
        actual.entries.pop()
        with self.assertRaisesRegex(ValueError, "entry count"):
            self.verify(source, actual)

    def test_explicit_empty_slot_allocation_requires_exact_payload_and_preimage(self):
        source, actual = fake_disc(), fake_disc()
        actual.entries[2] = IndexEntry(2, 70, 8, "file")
        actual.payloads[2] = b"new TIM!"
        with patch.object(build, "RetailDisc", return_value=actual), \
                patch.object(build, "verify_executable_image", return_value={}):
            result = build.verify_resources(source, Path("new.bin"), {2: b"new TIM!"},
                                            allocated_resources={2})
            self.assertEqual(result['allocated_resources_verified'], 1)
            with self.assertRaisesRegex(ValueError, "record kind"):
                build.verify_resources(source, Path("new.bin"), {2: b"new TIM!"})
            with self.assertRaisesRegex(ValueError, "differs from expected"):
                build.verify_resources(source, Path("new.bin"), {2: b"corrupt!"}, allocated_resources={2})
            with self.assertRaisesRegex(ValueError, "empty retail FAT"):
                build.verify_resources(source, Path("new.bin"), {0: b"new TIM!"}, allocated_resources={0})
            with self.assertRaisesRegex(ValueError, "nonempty replacement"):
                build.verify_resources(source, Path("new.bin"), {}, allocated_resources={2})


class DefinitivePlaylistTests(unittest.TestCase):
    def assert_paired_profile(self, profile):
        # Reuse the current registry fixture so this exercises real receipt,
        # descriptor, hash, and source-freshness checks rather than mocking them.
        from tests.test_project_releases import ProjectReleaseTests
        from shared import project_registry, project_releases

        fixture = ProjectReleaseTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        directory, receipt = fixture.build(profile=profile)
        (directory / "disc2.bin").write_bytes(b"second retail disc fixture")
        (directory / "disc2.cue").write_text(
            'FILE "disc2.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n', encoding="utf-8")
        (directory / "game.m3u").write_text("disc.cue\ndisc2.cue\n", encoding="utf-8")
        receipt["outputs"] = [
            {"path": path.name, **project_registry.fingerprint_file(path)}
            for path in sorted(directory.iterdir()) if path.name != "project-build.json"]
        fixture.write_receipt(directory, receipt)
        plan = project_releases.play_plan(fixture.root, fixture.registry, profile, "reviewed")
        self.assertEqual(Path(plan["media"]), directory / "game.m3u")
        self.assertEqual(plan["runtime_status"], "untested")
        self.assertFalse((fixture.root / "builds/current.json").exists())
        # Re-sign the broken descriptor in the fixture receipt: the semantic
        # distinct-disc guard must reject it, independently of the hash check.
        fixture.update_output(directory, receipt, "game.m3u", "disc.cue\ndisc.cue\n")
        with self.assertRaisesRegex(project_registry.ProjectError, "two distinct"):
            project_releases.play_plan(fixture.root, fixture.registry, profile, "reviewed")

    def test_definitive_selects_two_disc_playlist_and_rejects_duplicate_disc(self):
        self.assert_paired_profile('definitive')

    def test_campaign_selects_two_disc_playlist_and_rejects_duplicate_disc(self):
        self.assert_paired_profile('campaign')


class MerkavaSearchCompositionTests(unittest.TestCase):
    def setUp(self):
        # Composition fixtures use invented payloads. Actual menu bytes and
        # fail-closed guards have separate retail/CPU coverage.
        frame_patch = patch.object(build, "build_frame_hp_replacements",
            side_effect=lambda _read, replacements: (dict(replacements), {}))
        self.frame_helper = frame_patch.start()
        self.addCleanup(frame_patch.stop)

    def source(self, disc=2):
        return SimpleNamespace(disc=disc,image=SimpleNamespace(path=Path('retail.bin')),read=Mock())

    def test_option_defaults_off_campaign_on_and_strict_boolean(self):
        self.assertFalse(Options().merkava_search)
        content=Path(build.__file__).parent/'content'
        self.assertTrue(Options.load(content/'campaign_options.json').merkava_search)
        self.assertFalse(Options.load(content/'options.json').merkava_search)
        for value in(1,'true',None):
            with self.assertRaises(ValueError):Options.from_dict({'merkava_search':value})

    def test_disc1_and_default_disc2_do_not_call_search_adapter(self):
        for disc,enabled in((1,True),(2,False)):
            with patch('modules.definitive.merkava_search.prepare_merkava_search')as search, \
                    patch.object(build,'patch_disc_dialogue',side_effect=lambda _p,_d,**kw:(kw['replacements'],{})):
                result,_=build.prepare_disc(self.source(disc),Options(bug_fixes=False,merkava_search=enabled))
            self.assertEqual(result,{});search.assert_not_called()

    def test_search_preserves_all_prior_chapters_before_green_dialogue(self):
        source=self.source();mechanics={38:b'normal mechanics'}
        prior={**mechanics,1840:b'Mass Driver evacuation Golgoda',846:b'dock',1842:b'Anima story',842:b'archive'}
        prepared={**prior,1842:b'Anima plus search story',848:b'search bridge',849:b'graphics'}
        def paint(_path,_disc,**kwargs):
            self.assertTrue(kwargs['green_names']);self.assertEqual(kwargs['replacements'],prepared)
            return {**prepared,848:b'green search bridge'},{}
        with patch.object(build,'build_restoration_replacements',return_value=(mechanics,{})), \
                patch('modules.definitive.anima_campaign.prepare_anima_campaign',return_value=(prior,{}))as anima, \
                patch('modules.definitive.merkava_search.prepare_merkava_search',return_value=(prepared,{}))as search, \
                patch.object(build,'patch_disc_dialogue',side_effect=paint), \
                patch.object(build,'patch_battle_dialogue',side_effect=lambda _read,replacements:(replacements,{})), \
                patch.object(build,'patch_executable',return_value=b'green renderer'):
            result,audit=build.prepare_disc(source,Options(anima=True,merkava_search=True,green_names=True),nisan_donor=Path('disc1.bin'))
        anima.assert_called_once_with(source.read,donor_disc=Path('disc1.bin'),replacements=mechanics)
        search.assert_called_once_with(source.read,replacements=prior)
        self.assertEqual(result[846],b'dock');self.assertEqual(result[848],b'green search bridge')
        self.assertIn('merkava_search',audit)


class RefugeCompositionTests(unittest.TestCase):
    def source(self,disc=2):
        return SimpleNamespace(disc=disc,image=SimpleNamespace(path=Path('retail.bin')),read=Mock())

    def test_refuge_defaults_off_campaign_on_and_strict_boolean(self):
        content=Path(build.__file__).parent/'content'
        self.assertFalse(Options().refuge)
        self.assertFalse(Options.load(content/'options.json').refuge)
        self.assertTrue(Options.load(content/'campaign_options.json').refuge)
        self.assertTrue(Options.from_dict({'refuge':True}).refuge)
        for value in(1,'true',None):
            with self.subTest(value=value),self.assertRaises(ValueError):Options.from_dict({'refuge':value})

    def test_refuge_disc1_and_default_disc2_skip_adapter_and_source_reads(self):
        for disc,enabled in((1,True),(2,False)):
            source=self.source(disc)
            with patch('modules.definitive.refuge_response.prepare_refuge_response')as refuge, \
                 patch.object(build,'patch_disc_dialogue',side_effect=lambda _p,_d,**kw:(kw['replacements'],{})):
                result,audit=build.prepare_disc(source,Options(bug_fixes=False,refuge=enabled))
            self.assertEqual(result,{});self.assertEqual(set(audit),{'dialogue'})
            refuge.assert_not_called();source.read.assert_not_called()

    def test_refuge_uses_only_D2_sources_without_a_D1_donor(self):
        source=self.source();prepared={1842:b'checked refuge hook',850:b'refuge',851:b'graphics'}
        with patch('modules.definitive.refuge_response.prepare_refuge_response',return_value=(prepared,{}))as refuge, \
             patch.object(build,'patch_disc_dialogue',side_effect=lambda _p,_d,**kw:(kw['replacements'],{})):
            result,audit=build.prepare_disc(source,Options(bug_fixes=False,refuge=True))
        refuge.assert_called_once_with(source.read,replacements={})
        self.assertEqual(result,prepared);self.assertEqual(set(audit),{'refuge','dialogue'})

    def test_refuge_preserves_FrameHP_weight_Golgoda_search_before_green(self):
        source=self.source();order=[]
        repaired={38:b'normal battle repairs',2599:b'naming repairs'}
        weighted={**repaired,38:b'weighted native battle',2599:b'naming and gain cap'}
        framed={**weighted,2599:b'naming gain cap and correct FrameHP'}
        searched={**framed,1840:b'Mass Driver evacuation Golgoda',846:b'dock',847:b'dock graphics',
                  1842:b'Anima and search story',848:b'search bridge',849:b'search graphics'}
        prepared={**searched,1842:b'prior story plus refuge',850:b'civilian room',851:b'refuge graphics'}
        marked={**prepared,850:b'civilian room green Citan'}
        def perform(label,expected,result):
            def call(_reader,previous):
                self.assertIs(_reader,source.read);self.assertEqual(previous,expected);order.append(label)
                return dict(result),{}
            return call
        def paint(_path,_disc,**kw):
            self.assertEqual(kw['replacements'],prepared);self.assertTrue(kw['green_names']);order.append('dialogue')
            return marked,{}
        with patch.object(build,'build_restoration_replacements',return_value=(repaired,{'repairs':{'prior':'kept'}})), \
             patch('modules.definitive.body_weight.build_body_weight_replacements',side_effect=perform('weight',repaired,weighted)), \
             patch.object(build,'build_frame_hp_replacements',side_effect=perform('frame',weighted,framed)), \
             patch('modules.definitive.merkava_search.prepare_merkava_search',side_effect=lambda read,**kw:perform('search',framed,searched)(read,kw['replacements'])), \
             patch('modules.definitive.refuge_response.prepare_refuge_response',side_effect=lambda read,**kw:perform('refuge',searched,prepared)(read,kw['replacements'])), \
             patch.object(build,'patch_disc_dialogue',side_effect=paint), \
             patch.object(build,'patch_battle_dialogue',side_effect=lambda _read,previous:(previous,{})), \
             patch.object(build,'patch_executable',return_value=b'green renderer'):
            result,audit=build.prepare_disc(source,Options(weight_fix=True,merkava_search=True,refuge=True,green_names=True))
        self.assertEqual(order,['weight','frame','search','refuge','dialogue'])
        self.assertEqual(result,{**marked,22:b'green renderer'})
        self.assertEqual(audit['bug_fixes']['repairs']['prior'],'kept')
        self.assertIn('field_frame_hp',audit['bug_fixes']['repairs']);self.assertIn('refuge',audit)

    def test_bad_refuge_guard_stops_before_dialogue_or_renderer(self):
        source=self.source()
        with patch('modules.definitive.refuge_response.prepare_refuge_response',side_effect=ValueError('refuge preimage changed')), \
             patch.object(build,'patch_disc_dialogue')as dialogue,patch.object(build,'patch_executable')as renderer:
            with self.assertRaisesRegex(ValueError,'preimage'):build.prepare_disc(source,Options(bug_fixes=False,refuge=True,green_names=True))
        dialogue.assert_not_called();renderer.assert_not_called()


class AssaultPreparationCompositionTests(unittest.TestCase):
    def source(self, disc=2):
        return SimpleNamespace(disc=disc, image=SimpleNamespace(path=Path('retail.bin')), read=Mock())

    def test_defaults_off_campaign_on_and_strict_boolean(self):
        content = Path(build.__file__).parent / 'content'
        self.assertFalse(Options().assault_preparation)
        self.assertFalse(Options.load(content / 'options.json').assault_preparation)
        self.assertTrue(Options.load(content / 'campaign_options.json').assault_preparation)
        for value in (1, 'true', None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Options.from_dict({'assault_preparation': value})

    def test_disc1_and_default_disc2_skip_adapter_and_source_reads(self):
        for disc, enabled in ((1, True), (2, False)):
            source = self.source(disc)
            with patch('modules.definitive.assault_preparation.prepare_assault_preparation') as assault, \
                    patch.object(build, 'patch_disc_dialogue', side_effect=lambda _p, _d, **kw: (kw['replacements'], {})):
                result, _ = build.prepare_disc(source, Options(bug_fixes=False, assault_preparation=enabled))
            self.assertEqual(result, {})
            assault.assert_not_called()
            source.read.assert_not_called()

    def test_missing_input_roots_stop_before_mechanics_or_dialogue(self):
        for inputs, dialogue in ((None, None), (Path('inputs'), None), (None, Path('content'))):
            with patch.object(build, 'build_restoration_replacements') as mechanics, \
                    patch.object(build, 'patch_disc_dialogue') as paint:
                with self.assertRaisesRegex(ValueError, 'Assault preparation requires'):
                    build.prepare_disc(self.source(), Options(assault_preparation=True),
                                       input_root=inputs, dialogue_root=dialogue)
            mechanics.assert_not_called()
            paint.assert_not_called()

    def test_story_composition_keeps_prior_payloads_before_reward_and_green(self):
        source = self.source()
        mechanics = {38: b'normal mechanics'}
        prior = {**mechanics, 1840: b'Mass Driver Golgoda', 1842: b'prior council hooks', 850: b'refuge'}
        prepared = {**prior, 1944: b'669 recovery hook', 852: b'hall', 853: b'hall graphics', 854: b'magazine', 855: b'magazine graphics'}
        rewarded = {**prepared, 2614: b'exp selection'}
        order = []
        def refuge(_read, *, replacements):
            order.append('refuge')
            self.assertEqual(replacements, mechanics)
            return prior, {}
        def assault(_read, *, input_root, dialogue_root, replacements):
            order.append('assault')
            self.assertEqual((input_root, dialogue_root), (Path('inputs'), Path('content')))
            self.assertEqual(replacements, prior)
            return prepared, {}
        def rewards(_read, replacements):
            order.append('reward')
            self.assertEqual(replacements, prepared)
            return rewarded, {}
        def paint(_path, _disc, **kwargs):
            order.append('green')
            self.assertTrue(kwargs['green_names'])
            self.assertEqual(kwargs['replacements'], rewarded)
            return {**rewarded, 852: b'green hall'}, {}
        with patch.object(build, 'build_restoration_replacements', return_value=(mechanics, {})), \
                patch.object(build, 'build_frame_hp_replacements', side_effect=lambda _read, replacements: (replacements, {})), \
                patch('modules.definitive.refuge_response.prepare_refuge_response', side_effect=refuge), \
                patch('modules.definitive.assault_preparation.prepare_assault_preparation', side_effect=assault), \
                patch.object(build, 'patch_rewards', side_effect=rewards), \
                patch.object(build, 'patch_disc_dialogue', side_effect=paint), \
                patch.object(build, 'patch_battle_dialogue', side_effect=lambda _read, replacements: (replacements, {})), \
                patch.object(build, 'patch_executable', return_value=b'green renderer'):
            result, audit = build.prepare_disc(source, Options(refuge=True, assault_preparation=True,
                double_xp=True, green_names=True), input_root=Path('inputs'), dialogue_root=Path('content'))
        self.assertEqual(order, ['refuge', 'assault', 'reward', 'green'])
        self.assertEqual(result[1842], prior[1842])
        self.assertEqual(result[855], prepared[855])
        self.assertIn('assault_preparation', audit)

    def test_failed_source_guard_stops_before_dialogue_or_renderer(self):
        with patch('modules.definitive.assault_preparation.prepare_assault_preparation', side_effect=ValueError('assault preimage changed')), \
                patch.object(build, 'patch_disc_dialogue') as dialogue, \
                patch.object(build, 'patch_executable') as renderer:
            with self.assertRaisesRegex(ValueError, 'preimage'):
                build.prepare_disc(self.source(), Options(bug_fixes=False, assault_preparation=True,
                    green_names=True), input_root=Path('inputs'), dialogue_root=Path('content'))
        dialogue.assert_not_called()
        renderer.assert_not_called()


if __name__ == "__main__":
    unittest.main()
