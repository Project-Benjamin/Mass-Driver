"""The new optional chapter cannot silently weaken existing option sets."""
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
from modules.definitive.options import Options
from modules.definitive import build

ROOT=Path(__file__).resolve().parents[3]
class AssaultScreeningOptionTests(unittest.TestCase):
 def test_default_off_and_qualified_campaign_preset_on(self):
  self.assertFalse(Options().assault_screening)
  options=Options.load(ROOT/'modules/definitive/content/campaign_options.json')
  self.assertTrue(options.assault_screening);options.validate()
 def test_every_required_dependency_is_rejected_early(self):
  good=Options.load(ROOT/'modules/definitive/content/campaign_options.json')
  required=('bug_fixes','weight_fix','mass_driver','soylent','nisan','mahanon','merkava','nortune','mutation','anima','evacuation','golgoda','merkava_search','refuge','assault_preparation')
  for key in required:
   source=SimpleNamespace(disc=2,read=Mock(),image=SimpleNamespace(path=Path('not-read.bin')))
   with patch.object(build,'build_restoration_replacements')as mechanics,patch.object(build,'patch_disc_dialogue')as paint:
    with self.assertRaisesRegex(ValueError,'qualified complete campaign preset'):
     build.prepare_disc(source,replace(good,**{key:False}))
   mechanics.assert_not_called();paint.assert_not_called();source.read.assert_not_called()
 def test_old_valid_partial_assault_option_is_unchanged(self):
  self.assertFalse(Options(assault_preparation=True).validate().assault_screening)
  self.assertFalse(Options(refuge=True,assault_preparation=True,green_names=True).validate().assault_screening)
 def test_new_boolean_is_strict(self):
  for value in(0,1,'true',None):
   with self.assertRaisesRegex(ValueError,'assault_screening must be true or false'):Options.from_dict({'assault_screening':value})
 def test_dispatch_is_after_assault_before_preferences_and_color(self):
  source=SimpleNamespace(disc=2,read=Mock(),image=SimpleNamespace(path=Path('not-read.bin')))
  order=[];prepared={1842:b'qualified pre-green',1944:b'assault',852:b'hall'};screened={**prepared,1842:b'screening',858:b'new bridge',859:b'graphics'}
  def assault(_read,**kw):order.append('assault');return prepared,{}
  def screen(_read,*,replacements):
   order.append('screen');self.assertEqual(replacements,prepared);return screened,{}
  def reward(_read,replacements):order.append('reward');self.assertEqual(replacements,screened);return replacements,{}
  def color(_path,_disc,**kw):order.append('color');self.assertEqual(kw['replacements'],screened);return kw['replacements'],{}
  # Isolate dispatch from dependency validation; the dependency test above
  # separately proves real invalid profiles stop before any source work.
  options=Options(bug_fixes=False,assault_preparation=True,assault_screening=True,double_xp=True)
  with patch.object(Options,'validate'),patch('modules.definitive.assault_preparation.prepare_assault_preparation',side_effect=assault),patch('modules.definitive.assault_screening.prepare_assault_screening',side_effect=screen),patch.object(build,'patch_rewards',side_effect=reward),patch.object(build,'patch_disc_dialogue',side_effect=color):
   result,audit=build.prepare_disc(source,options,input_root=Path('inputs'),dialogue_root=Path('text'))
  self.assertEqual(order,['assault','screen','reward','color']);self.assertEqual(result,screened);self.assertIn('assault_screening',audit)
 def test_default_off_or_disc1_never_calls_new_owner(self):
  for disc,enabled in((1,True),(2,False)):
   source=SimpleNamespace(disc=disc,read=Mock(),image=SimpleNamespace(path=Path('not-read.bin')))
   with patch.object(Options,'validate'),patch('modules.definitive.assault_screening.prepare_assault_screening')as screen,patch.object(build,'patch_disc_dialogue',side_effect=lambda _p,_d,**kw:(kw['replacements'],{})):
    result,_=build.prepare_disc(source,Options(bug_fixes=False,assault_screening=enabled))
   self.assertEqual(result,{});screen.assert_not_called();source.read.assert_not_called()
