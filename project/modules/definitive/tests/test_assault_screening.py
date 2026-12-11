"""Source/control regressions; no scene, GPU, CD or balance model."""
from pathlib import Path
import hashlib,itertools,json,struct,sys,unittest
from dataclasses import replace
from modules.definitive import build
from modules.definitive.options import Options
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).parent
from modules.definitive import assault_screening as s
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_nisan_campaign import NisanVM
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgencounter import EncounterTable

class VM(NisanVM):
 def __init__(self,script,state=None):
  super().__init__(script)
  if state is not None:self.state=bytearray(state)
  self.editor=AtelScript(script);self.custom={pc:i for pc,i in s.decode(script).items()if i.opcode in(9,0xBA,0xBB,0xC6)or i.extended_opcode in(0x18,0x19,0x1A,0x41,0x42,0x84,0xA1,0xC7,0xE1)}
  self.calls=[];self.copies=[];self.assignments=[];self.battle=None
 def execute(self,pc,*,stop=(),limit=10000):
  for _ in range(limit):
   pc=super().execute(pc,stop=tuple(set(stop)|self.custom.keys()),limit=limit)
   if pc in stop or pc not in self.custom:return pc
   i=self.custom[pc];op=i.opcode;raw=i.raw
   if op==9:
    e,k=raw[1],raw[2]&31;self.calls.append((e,k))
    if (e,k)in((30,4),(30,5)):self.execute(self.editor.get_script_pointer(e,k))
   elif op in(0xBA,0xBB):
    mask=int.from_bytes(self.state[0x1D30:0x1D32],'little');mask=mask|(1<<raw[1])if op==0xBA else mask&~(1<<raw[1]);self.state[0x1D30:0x1D32]=mask.to_bytes(2,'little')
   elif op==0xC6:pass
   elif i.extended_opcode==0xC7:
    char,dest=struct.unpack_from('<HH',raw,2);assert char&0x8000
    self.word(dest,self.state[0x26C+(char&0x7FFF)*0xA4+0xA0])
   elif i.extended_opcode==0xE1:
    a,b=[v&0x7FFF for v in struct.unpack_from('<HH',raw,2)];self.copies.append((a,b))
    self.state[0x978+b*0xA4:0x978+(b+1)*0xA4]=self.state[0x978+a*0xA4:0x978+(a+1)*0xA4]
   elif i.extended_opcode==0xA1:
    c,g=[v&0x7FFF for v in struct.unpack_from('<HH',raw,2)];self.state[0x26C+c*0xA4+0xA0]=g;self.assignments.append((c,g))
   elif i.extended_opcode in(0x18,0x19):
    char=raw[2];party=[x for x in self.state[0x1D34:0x1D37]if x!=255]
    if i.extended_opcode==0x18 and char not in party and len(party)<3:party.append(char)
    elif i.extended_opcode==0x19 and char in party:party.remove(char)
    self.state[0x1D34:0x1D37]=bytes(party+[255]*(3-len(party)))
   elif i.extended_opcode==0x1A:pass # CD/constructor boundary, deliberately unmodeled.
   elif i.extended_opcode in(0x41,0x42):
    slot=int.from_bytes(raw[2:4],'little')&0x7FFF;self.state[0x22B1+slot]=int(i.extended_opcode==0x41)
   elif i.extended_opcode==0x84:
    self.battle=tuple(v&0x7FFF for v in struct.unpack_from('<HHHH',raw,2));return pc
   else:raise AssertionError(i)
   pc+=i.size
  raise AssertionError('Private VM did not stop')

class AssaultScreeningTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.r=RetailDisc(ROOT/'Xenogears (Disc 2).bin',2)
  options=replace(Options.load(ROOT/'modules/definitive/content/campaign_options.json'),assault_screening=False,green_names=False)
  cls.prior,_=build.prepare_disc(cls.r,options,input_root=ROOT/'work',dialogue_root=ROOT/'modules/mass_driver/content',
   soylent_donor=ROOT/'work/soylent-development-20261019/cd1-story-script.bin',
   soylent_base=ROOT/'output/Xenogears_PW_CD2_mass_driver_standalone_v166.bin',nisan_donor=ROOT/'Xenogears (Disc 1).bin')
  cls.out,cls.audit=s.prepare_assault_screening(cls.r.read,replacements=cls.prior)
  cls.story=parse_field(cls.out[1842]).parts[5].data;cls.hub=parse_field(cls.out[858]).parts[5].data
  cls.kernel=cls.r.read(2595)[:0x2358]
 def vm(self,hub=False,bart=4,entry=7,result=2):
  v=VM(self.hub if hub else self.story,self.kernel);v.state[0x26C+3*0xA4+0xA0]=bart;v.word(2,entry);v.word(0x46,result);v.writes.clear();return v
 def test_only_private_three_resources_and_no_new_persistent_word(self):
  self.assertEqual(set(self.out)-set(self.prior),{858,859});self.assertEqual({k for k in self.prior if self.prior[k]!=self.out[k]},{1842});self.assertEqual(self.audit['allocated_words'],[]);self.assertEqual(self.audit['allocated_resources'],[])
  self.assertEqual(self.audit['runtime_status'],'untested');self.assertEqual(self.audit['source_status'],'qualified_native_pending')
 def test_all_other_current618_bytes_and_assets_exact(self):
  oldp,newp=parse_field(self.prior[1842]),parse_field(self.out[1842]);old,new=AtelScript(oldp.parts[5].data),AtelScript(newp.parts[5].data)
  for n in range(9):
   if n!=5:self.assertEqual(oldp.parts[n].data,newp.parts[n].data)
  expected=bytearray(old.bytecode)
  for a,b in self.audit['story']['changed_original_code_spans']:expected[a:b]=new.bytecode[a:b]
  self.assertEqual(new.bytecode[:old.bytecode_size],expected)
  prefix=bytearray(old.to_bytes()[:old.bytecode_offset]);changed=new.to_bytes()[:new.bytecode_offset]
  # The only entry change is0/0. Obtain its actual directory offset by diff.
  self.assertLessEqual(sum(a!=b for a,b in zip(prefix,changed)),2)
  for e in range(old.entity_count):
   for k in range(32):
    if(e,k)!=(0,0):self.assertEqual(old.get_script_pointer(e,k),new.get_script_pointer(e,k))
 def test_original294_genesis_miang_aftermath_and_movies_excluded(self):
  self.assertTrue(all(self.out.get(k)==self.prior.get(k)for k in(1194,1944,2062,2063,1186,1187,1980)))
  old=AtelScript(parse_field(self.r.read(1842)).parts[5].data);new=AtelScript(self.story)
  for a,b in((0xC59,0xCAE),(0xCCC,0xCF8),(0xCF8,0xD8C),(0x2216,0x22F2)):
   self.assertEqual(old.bytecode[a:b],new.bytecode[a:b])
 def test_first_preflight_is_exact_original_upgrade_program(self):
  v=self.vm();v.execute(self.audit['story']['preflight']);self.assertEqual(v.field,(126,0));self.assertEqual(v.copies,[(16,11),(4,12),(5,13),(6,14)])
  self.assertEqual(v.calls,[(30,4),(30,5)]);self.assertEqual(v.state[0x1D34:0x1D37],bytes((0,3,9)))
  raw=VM(self.story,self.kernel);raw.word(2,7);raw.word(0x46,2);raw.execute(0xCAE,stop=(0xCB1,))
  # Independent assembled-sequence comparison against unchanged original tail.
  original=VM(parse_field(self.r.read(1842)).parts[5].data,self.kernel);original.word(2,7);original.word(0x46,2);original.execute(0xCAE,stop=(0xCF1,))
  self.assertEqual(v.state,original.state)
 def test_original_mobilization_restore_and_account_run_once(self):
  for bart,want in((4,0x63),(12,0x68)):
   v=self.vm(bart=bart);self.assertEqual(v.execute(AtelScript(self.story).get_script_pointer(0,0),stop=(0x63,0x68)),want)
   v.execute(self.audit['story']['narration_wrapper'],stop=(0xC4B,));self.assertEqual(v.calls,[(29,15)]if bart==4 else[])
  for entry in range(14):
   if entry==7:continue
   v=self.vm(bart=12,entry=entry);self.assertEqual(v.execute(AtelScript(self.story).get_script_pointer(0,0),stop=(0x63,0x68)),0x63)
 def test_prepared_revisit_and_postmovie_skip_preserve_combat_damage(self):
  v=self.vm();v.execute(self.audit['story']['preflight']);v.field=None;v.copies.clear();g=0x978+12*0xA4
  struct.pack_into('<I',v.state,g+0x60,1234);struct.pack_into('<H',v.state,g+0x38,567);before=bytes(v.state)
  self.assertEqual(v.execute(self.audit['story']['preflight'],stop=(0xC59,)),0xC59);self.assertEqual(v.state,before);self.assertFalse(v.copies)
  self.assertEqual(v.execute(self.audit['story']['duplicate_wrapper'],stop=(0xCCC,)),0xCCC)
  v.execute(0xCCC,stop=(0xCF1,));self.assertEqual(v.state[g:g+0xA4],before[g:g+0xA4]);self.assertFalse(v.copies)
 def test_native_unprepared_copy_fallback_keeps_original_tail(self):
  v=self.vm();self.assertEqual(v.execute(self.audit['story']['duplicate_wrapper'],stop=(0xCB7,)),0xCB7);self.assertEqual(v.copies,[(16,11)])
 def test_return_entry_outcome_and_marker_all_required(self):
  e=AtelScript(self.hub);pc=e.get_script_pointer(13,1);idle=self.audit['bridge']['idle']
  for entry,result,bart in itertools.product((0,1,2,3),(0,1,2,3,255),(4,12)):
   v=self.vm(hub=True,bart=bart,entry=entry,result=result);v.execute(pc,stop=(idle,))
   self.assertEqual(v.field,(618,7)if(entry,result,bart)==(1,0,12)else None)
   self.assertFalse(v.copies);self.assertEqual(v.word(0x46),result)
 def test_not_yet_and_menu_preserve_records_and_never_complete(self):
  e=AtelScript(self.hub)
  for actor,choice in itertools.product((4,40),(0,2,255)):
   v=self.vm(hub=True,bart=12,entry=0,result=0);v.choice=choice;before=bytes(v.state);v.execute(e.get_script_pointer(actor,2))
   self.assertIsNone(v.field);self.assertIsNone(v.battle);self.assertEqual(v.state[:0x1930],before[:0x1930]);self.assertFalse(v.copies)
 def test_launch_uses_native_Gear_slots_and_ordinary_escape_enabled_formation(self):
  e=AtelScript(self.hub);v=self.vm(hub=True,bart=12,entry=2,result=2);v.choice=1;v.execute(e.get_script_pointer(4,2))
  self.assertEqual(v.battle,(0,0,126,1));self.assertIsNone(v.field);self.assertEqual(v.state[0x22B1:0x22B4],b'\1\1\1');self.assertFalse(v.copies)
  t=EncounterTable(parse_field(self.out[858]).parts[6].data);self.assertEqual(t.formation(0).hex(),'48404600000000008181ffffffffffff0000ffffffffffff0102ffffffffffff');self.assertEqual(t.weights,tuple([0]*16))
 def test_native_paid_service_and_save_context_are_explicit(self):
  self.assertIn(bytes.fromhex('FE5A1080FE87'),AtelScript(self.hub).bytecode)
  self.assertNotIn(bytes.fromhex('FEA4'),s.prepare(0,self.audit['bridge']['blocks']))
  self.assertIn(bytes.fromhex('FE9901FE55FE87'),s.prepare(0,self.audit['bridge']['blocks']))
  self.assertFalse(self.audit['bridge']['Cube']);self.assertFalse(self.audit['bridge']['member_selection'])
 def test_original_bridge_assets_and_unused_plot_reachability(self):
  old,new=parse_field(self.r.read(1186)),parse_field(self.out[858])
  for n in(0,1,2,3,4,8):self.assertEqual(old.parts[n].data,new.parts[n].data)
  e=AtelScript(self.hub);self.assertEqual(e.bytecode[e.get_script_pointer(12,0):][:3],bytes.fromhex('BC2A00'))
  globals_={a&~1 for i in s.decode(self.hub).values()for _,a in __import__('shared.tools.xgatel',fromlist=['variable_operands']).variable_operands(i)if a<0x400}
  self.assertEqual(globals_,{2,0x14,0x46})
 def test_repeated_full_input_and_asset_overrides_fail_closed(self):
  for cid in(36,38,492,1944,1842,2762,2916):
   changes=dict(self.prior);data=changes.get(cid,self.r.read(cid));changes[cid]=data[:-1]+bytes((data[-1]^1,))
   with self.assertRaises(s.ScreeningError):s.prepare_assault_screening(self.r.read,replacements=changes)
  for cid in(858,859):
   with self.assertRaises(s.ScreeningError):s.prepare_assault_screening(self.r.read,replacements={**self.prior,cid:b'foreign'})
  with self.assertRaises(s.ScreeningError):s.prepare_assault_screening(self.r.read,replacements=self.out)
  with self.assertRaises(s.ScreeningError):s.prepare_assault_screening(self.r.read,replacements={1842:self.prior[1842]})
 def test_native_victory_and_green_composition_keep_choice_white(self):
  from modules.definitive.dialogue import mark_dialogue
  from shared.tools.xgdialog import parse_dialogue
  data,_=mark_dialogue(parse_field(self.out[858]).parts[7].data,name_color='green')
  rows=parse_dialogue(data).blocks;ids=self.audit['bridge']['blocks']
  for key in('bart','victory'):self.assertTrue(rows[ids[key]].payload.startswith(bytes.fromhex('0F0BFE')))
  for key in('launch','prepare','not_ready'):self.assertFalse(rows[ids[key]].payload.startswith(bytes.fromhex('0F0BFE')))
  self.assertEqual(len(self.prior[1842]),71552)
  self.assertEqual(hashlib.sha256(self.prior[1842]).hexdigest(),'49587fde4629504caa39f7f622036daa36fe6d3eb708c3efd3d0bf48a4a6972d')
  self.assertEqual(hashlib.sha256(self.out[1842]).hexdigest(),'376201d11ba9ccdb13e9b4dc30d07d57e8926bcd0db669c10d01e25f86a0982b')

if __name__=='__main__':unittest.main(verbosity=2)
