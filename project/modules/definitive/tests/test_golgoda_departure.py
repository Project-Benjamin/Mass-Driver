"""Golgoda source/control tests; native rendering and I/O are not simulated."""
from pathlib import Path
import copy,json,struct,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3]
from modules.definitive import golgoda_departure as p
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_nisan_campaign import NisanVM
from modules.mass_driver import build as md
from shared.tools.xgscript import AtelScript
from shared.tools.xgfield import parse_field
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgatel import AtelScript as AuditScript,load_native_metadata,reachable_instructions,variable_operands
@unittest.skipUnless(all((ROOT/f"Xenogears (Disc {n}).bin").is_file()for n in(1,2)),"Checked USA retail discs required")
class DepartureTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.d1,cls.d2=[RetailDisc(ROOT/f'Xenogears (Disc {n}).bin',n)for n in(1,2)]
  cls.original=cls.d2.read(1840);cls.variants=p._prior_variants(cls.original);cls.contract=json.loads(p.CONTRACT.read_text())
  cls.prepared={k:p.prepare_golgoda_departure(cls.d2.read,donor_disc=ROOT/'Xenogears (Disc 1).bin',replacements={1840:v,12345:b'earlier'})for k,v in cls.variants.items()}
  cls.output,cls.audit=cls.prepared['retail'];cls.hangar=parse_field(cls.output[846]);cls.script=AtelScript(cls.hangar.parts[5].data)
 def test_exact_four_finite_compositions(self):
  self.assertEqual(set(self.prepared),{'retail','mass_driver','retail_evacuation','mass_driver_evacuation'})
  for kind,(result,audit)in self.prepared.items():
   self.assertEqual(set(result),{846,847,1840,12345});self.assertEqual(result[12345],b'earlier')
   self.assertEqual(audit['story']['prior_variant'],kind);self.assertIsNone(audit['story']['persistent_state'])
   self.assertEqual(audit['runtime_status'],'untested');self.assertEqual(audit['allocated_resources'],[])
 def test_story_changes_only_postreturned_five_bytes(self):
  for kind,(result,_)in self.prepared.items():
   old,new=[parse_field(v)for v in(self.variants[kind],result[1840])]
   for i in range(9):
    if i!=5:self.assertEqual(old.parts[i].data,new.parts[i].data)
   a,b=[AtelScript(v.parts[5].data)for v in(old,new)];expected=bytearray(a.bytecode);expected[0x9D0:0x9D5]=md._change_field(120,0)
   self.assertEqual(b.bytecode,bytes(expected));self.assertEqual(b.to_bytes()[:b.bytecode_offset],a.to_bytes()[:a.bytecode_offset])
   self.assertEqual(a.bytecode[0x9BE:0x9D0],b.bytecode[0x9BE:0x9D0]);self.assertEqual(a.bytecode[0x1BA4:0x1DC1],b.bytecode[0x1BA4:0x1DC1])
 def test_all_original_heals_party_Gears_debug_and_rescue_unchanged(self):
  a=AtelScript(parse_field(self.original).parts[5].data);b=AtelScript(parse_field(self.output[1840]).parts[5].data)
  for lo,hi in((0x39,0x3E),(0x987,0x9D0),(0x1DC6,0x1EA2),(0x1FA0,0x2030)):
   self.assertEqual(a.bytecode[lo:hi],b.bytecode[lo:hi])
  self.assertEqual(a.bytecode[0x1E70:0x1E76],bytes.fromhex('FEA101800280'))
  self.assertNotIn(1920,self.output);self.assertNotIn(1844,self.output)
 def test_source_assets_and_static_platform_models_exact(self):
  donor=parse_field(self.d1.read(1480));self.assertEqual(self.output[847],self.d1.read(1481))
  self.assertEqual(donor.header[:0x100],self.hangar.header[:0x100]);self.assertEqual(donor.header[0x154:],self.hangar.header[0x154:])
  for i in(0,1,2,3,4,6,8):self.assertEqual(donor.parts[i].data,self.hangar.parts[i].data)
  old=AtelScript(donor.parts[5].data)
  for entity in(19,21):self.assertEqual(self.script.get_script_pointer(entity,0),old.get_script_pointer(entity,0))
 def test_native_Elly_actor_prefix_and_update(self):
  code=self.script.bytecode;start=self.script.get_script_pointer(3,0)
  self.assertEqual(code[start:start+8],bytes.fromhex('160180FE0D018000'));self.assertEqual(self.script.get_script_pointer(3,1),0x380)
  self.assertEqual(code[0x380:0x382],b'\xA7\x00')
 def test_no_hidden_old_plot_or_Gear_runtime_reachable(self):
  basic,extended=load_native_metadata();dec,warnings=reachable_instructions(AuditScript(self.script.to_bytes()),basic,extended)
  self.assertEqual(warnings,[])
  self.assertEqual({v&~1 for i in dec.values()for _,v in variable_operands(i)if v<0x400},{0x14})
  forbidden=(b'\xFE\x18',b'\xFE\x19',b'\xFE\x1A',b'\xFE\x23',b'\xFE\x3A',b'\xFE\x41',b'\xFE\x42',b'\xFE\x84',b'\xFE\xA1',b'\xFE\xA4')
  self.assertFalse(any(i.raw.startswith(forbidden)for i in dec.values()));self.assertFalse(any(i.opcode in(0x08,0x09,0x12,0x47,0x79,0x7A,0x87)for i in dec.values()))
  self.assertEqual([struct.unpack_from('<HH',i.raw,1)for i in dec.values()if i.opcode==0x98],[(0x8291,0x8000)])
 def test_authored_arrival_and_connected_floor(self):
  self.assertEqual(md._read_field_entry(self.hangar.parts[5].data,0),p.ARRIVAL)
  self.assertEqual(self.audit['hangar']['ordinary_floor']['connected_ordinary_triangles'],84)
  self.assertEqual(self.audit['hangar']['ordinary_floor']['layer'],0)
 def vm(self,choice):
  vm=NisanVM(self.script.to_bytes());vm.state[:]=bytes((i*37+13)&255 for i in range(len(vm.state)));vm.choice=choice;return vm
 def test_notyet_repeat_stays_control_and_preserves_full_records(self):
  vm=self.vm(2);before=bytes(vm.state);start=self.script.get_script_pointer(19,2)
  for _ in range(5):vm.execute(start);self.assertIsNone(vm.field)
  expected=bytearray(before);struct.pack_into('<H',expected,0x1930+0x14,2);self.assertEqual(bytes(vm.state),bytes(expected))
  self.assertEqual(vm.dialogue,[self.audit['hangar']['blocks']['leave']]*5)
 def test_confirm_direct_original_return_and_no_rewards(self):
  vm=self.vm(1);before=bytes(vm.state);vm.execute(self.script.get_script_pointer(19,2))
  self.assertEqual(vm.field,(657,0));expected=bytearray(before);struct.pack_into('<H',expected,0x1930+0x14,1)
  self.assertEqual(bytes(vm.state),bytes(expected));self.assertEqual(vm.dialogue,list(self.audit['hangar']['blocks'].values()))
 def test_director_releases_then_waits_without_STOP_restart(self):
  code=self.script.bytecode;start=self.script.get_script_pointer(0,1);idle=code.index(b'\xFE\x53',start)+2
  vm=self.vm(1);self.assertEqual(vm.execute(start,stop=(idle,)),idle)
  self.assertEqual(code[idle:idle+3],md._wait());self.assertEqual(code[idle+3:idle+6],md._jump(idle))
 def test_stored_native_text_unchanged_and_new_text_terse(self):
  old=parse_dialogue(parse_field(self.d1.read(1480)).parts[7].data).blocks;new=parse_dialogue(self.hangar.parts[7].data).blocks
  self.assertEqual([b.payload for b in old],[b.payload for b in new[:len(old)]])
  self.assertEqual([b.text for b in new[len(old):]],list(p.TEXT.values()))
 def test_negative_guards_reject_unknown_prior_dummy_and_overlap(self):
  original=self.variants['retail'];bad=bytearray(original);bad[-1]^=1
  with self.assertRaisesRegex(p.DepartureError,'Unknown earlier'):p._story(self.original,bytes(bad),self.contract['story'])
  with self.assertRaisesRegex(p.DepartureError,'Target overlap'):p.prepare_golgoda_departure(self.d2.read,donor_disc=ROOT/'Xenogears (Disc 1).bin',replacements={846:b'occupied'})
  read=lambda cid:b'bad'if cid==846 else self.d2.read(cid)
  with self.assertRaisesRegex(p.DepartureError,'D2dummy'):p.prepare_golgoda_departure(read,donor_disc=ROOT/'Xenogears (Disc 1).bin')
  with self.assertRaisesRegex(p.DepartureError,'Checked clean USA Disc1'):p.prepare_golgoda_departure(self.d2.read,donor_disc=ROOT/'Xenogears (Disc 2).bin')
  read=lambda cid:b'bad'if cid==1840 else self.d2.read(cid)
  with self.assertRaisesRegex(p.DepartureError,'Original617'):p.prepare_golgoda_departure(read,donor_disc=ROOT/'Xenogears (Disc 1).bin')
 def test_contract_cannot_redirect_owned_resources_or_introduce_state(self):
  for change in('format','field','state','target','runtime','donor','story'):
   altered=copy.deepcopy(self.contract)
   if change=='format':altered['format']='foreign'
   elif change=='field':altered['target_field']=119
   elif change=='state':altered['persistent_state']='03CA'
   elif change=='target':altered['target_resources'][0]['resource']=844
   elif change=='runtime':altered['runtime_resources'][0]['resource']=38
   elif change=='donor':altered['donor_bundle']['resource']=792
   elif change=='story':altered['story']['source']['resource']=1842
   with self.subTest(change=change),patch.object(p.json,'loads',return_value=altered):
    with self.assertRaises(p.DepartureError):p.prepare_golgoda_departure(self.d2.read,donor_disc=ROOT/'Xenogears (Disc 1).bin')
 def test_green_names_mark_only_new_spoken_line_and_preserve_choice(self):
  from modules.definitive.dialogue import mark_dialogue,retail_blocks
  before=self.hangar.parts[7].data;after,audit=mark_dialogue(before,name_color='green')
  blocks=retail_blocks(after);ids=self.audit['hangar']['blocks']
  self.assertIn(ids['elly'],audit['marked_block_ids']);self.assertNotIn(ids['leave'],audit['marked_block_ids'])
  self.assertEqual(blocks[ids['leave']].payload,retail_blocks(before)[ids['leave']].payload)
if __name__=='__main__':unittest.main(verbosity=2)
