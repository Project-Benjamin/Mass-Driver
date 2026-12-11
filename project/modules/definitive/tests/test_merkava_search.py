"""Story boundary and interaction-order checks; no rendering claims."""
from pathlib import Path
import json,struct,unittest
ROOT=Path(__file__).resolve().parents[3]
from modules.definitive import merkava_search as p
from modules.definitive.build import RetailDisc
from modules.definitive import dialogue
from shared.tools import xgdialog_name_color as color
from modules.definitive.tests.test_nisan_campaign import NisanVM
from modules.mass_driver import build as md
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgatel import AtelScript as AuditScript,load_native_metadata,reachable_instructions,variable_operands
class SearchVM(NisanVM):
 # The native 0400+ bank is transient field RAM, not the saved-kernel roster
 # that happens to occupy state1930+0400 in the older compact test fixture.
 def __init__(self,script):
  super().__init__(script);self.locals=bytearray(0x400)
  self.actor=12;self.portraits={1:0,12:27,15:255,40:255};self.portrait_dialogue=[]
  decoded,warnings=reachable_instructions(AuditScript(script),*load_native_metadata())
  if warnings:raise AssertionError(warnings)
  self.portrait_ops={pc for pc,i in decoded.items()if i.opcode==0xFC or i.extended_opcode==0x0D}
 def word(self,operand,value=None):
  if operand<0x400:return super().word(operand,value)
  at=operand-0x400
  if value is not None:struct.pack_into('<H',self.locals,at,value&0xFFFF)
  return struct.unpack_from('<H',self.locals,at)[0]
 def execute(self,pc,*,stop=(),limit=2500):
  # Native FC copies the speaker's portrait into the current actor. FE0D
  # sets that same byte; literal FC means no portrait. CPU-qualified only
  # for these emitted literal forms, without dialogue rendering claims.
  for _ in range(limit):
   pc=super().execute(pc,stop=tuple(set(stop)|self.portrait_ops),limit=limit)
   if pc in stop:return pc
   if pc not in self.portrait_ops:return pc
   if self.code[pc]==0xFC:
    speaker=self.code[pc+1];block=struct.unpack_from('<H',self.code,pc+2)[0]
    self.portraits[self.actor]=self.portraits[speaker]&255
    self.portrait_dialogue.append((block,self.portraits[self.actor],speaker,self.actor))
    self.dialogue.append(block);pc+=5
   else:
    value=struct.unpack_from('<H',self.code,pc+2)[0]&0x7FFF
    self.portraits[self.actor]=255 if value==0xFC else value&255;pc+=4
  raise AssertionError('Portrait interaction did not stop')
class SearchTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.d=RetailDisc(ROOT/'Xenogears (Disc 2).bin',2);cls.original=cls.d.read(1842)
  cls.variants=p._prior_variants(cls.original);cls.contract=json.loads(p.CONTRACT.read_text())
  cls.result,cls.audit=p.prepare_merkava_search(cls.d.read,replacements={12345:b'prior'})
  cls.room=parse_field(cls.result[848]);cls.script=AtelScript(cls.room.parts[5].data);cls.blocks=cls.audit['bridge']['blocks']
 def vm(self,choice=1):
  vm=SearchVM(self.script.to_bytes());vm.choice=choice
  vm.state[:]=bytes((i*17+3)&255 for i in range(len(vm.state)))
  vm.word(p.LOCAL_REPORT,0);return vm
 def test_all32_exact_source_compositions_single_hook_only(self):
  self.assertEqual(len(self.variants),32)
  self.assertEqual({(k,len(v),p.sha(v))for k,v in self.variants.items()},{(q['kind'],q['size'],q['sha256'])for q in self.contract['story']['allowed_prior_variants']})
  for kind,source in self.variants.items():
   result,audit=p._story(self.original,source,self.contract['story'])
   a,b=(parse_field(v)for v in(source,result))
   for part in range(len(a.parts)):
    if part!=5:self.assertEqual(a.parts[part].data,b.parts[part].data)
   x,y=(AtelScript(v.parts[5].data)for v in(a,b))
   self.assertEqual(x.to_bytes()[:x.bytecode_offset],y.to_bytes()[:y.bytecode_offset])
   self.assertEqual(x.bytecode[:0xAD6],y.bytecode[:0xAD6]);self.assertEqual(x.bytecode[0xADB:],y.bytecode[0xADB:])
   self.assertEqual(y.bytecode[0xAD6:0xADB],md._change_field(121,0));self.assertEqual(audit['prior_variant'],kind)
 def test_only_owned_resources_and_original_assets_preserved(self):
  self.assertEqual(set(self.result),{848,849,1842,12345});self.assertEqual(self.result[12345],b'prior')
  original=parse_field(self.d.read(1186))
  for part in(0,1,2,3,4,6,8):self.assertEqual(self.room.parts[part].data,original.parts[part].data)
  self.assertEqual(self.result[849],self.d.read(1187))
 def test_narration_knowledge_and_native_text_retained(self):
  before=parse_dialogue(parse_field(self.d.read(1186)).parts[7].data).blocks
  after=parse_dialogue(self.room.parts[7].data).blocks
  self.assertEqual([b.payload for b in before],[b.payload for b in after[:len(before)]])
  self.assertEqual([b.text for b in after[len(before):]],list(p.TEXT.values()))
  self.assertEqual(AtelScript(parse_field(self.result[1842]).parts[5].data).bytecode[0x1DFF:0x1E05],bytes.fromhex('F52900539C00'))
 def test_repeated_notyet_without_report_first_then_depart(self):
  vm=self.vm(2);start=self.script.get_script_pointer(12,2);before=bytes(vm.state)
  for _ in range(3):vm.execute(start);self.assertIsNone(vm.field)
  self.assertEqual(vm.dialogue.count(self.blocks['report']),1)
  self.assertEqual(vm.word(p.LOCAL_REPORT),1)
  vm.choice=1;vm.execute(start);self.assertEqual(vm.field,(618,4))
  self.assertEqual(vm.dialogue[-1],self.blocks['fei'])
  expected=bytearray(before);struct.pack_into('<H',expected,0x1930+0x14,1)
  self.assertEqual(vm.state,expected)
 def test_crew_first_and_door_departure_same_original_return(self):
  vm=self.vm();vm.execute(self.script.get_script_pointer(15,2));self.assertEqual(vm.word(p.LOCAL_REPORT),1)
  vm.execute(self.script.get_script_pointer(40,2));self.assertEqual(vm.field,(618,4))
  self.assertEqual(vm.dialogue.count(self.blocks['report']),1)
 def test_sigurd_portrait_both_report_orders_repeated_postponement_and_door(self):
  for report_first in(0,1):
   for choice in(0,2):
    with self.subTest(report_first=report_first,choice=choice):
     vm=self.vm(choice)
     if report_first:
      vm.actor=15;vm.execute(self.script.get_script_pointer(15,2))
     for actor in(12,40,12,40):
      vm.actor=actor;vm.execute(self.script.get_script_pointer(actor,2))
      self.assertIsNone(vm.field);self.assertEqual(vm.portraits[12],27)
      lines=[x for x in vm.portrait_dialogue if x[0]==self.blocks['sigurd']]
      self.assertEqual(lines[-1][1],27)
     self.assertEqual(vm.dialogue.count(self.blocks['report']),1)
     self.assertEqual(vm.word(p.LOCAL_REPORT),1)
 def test_sigurd_and_door_yes_keep_Fei_portrait_and_original_return(self):
  for actor in(12,40):
   with self.subTest(actor=actor):
    vm=self.vm(2);vm.actor=12;vm.execute(self.script.get_script_pointer(12,2))
    vm.choice=1;vm.actor=actor;vm.execute(self.script.get_script_pointer(actor,2))
    self.assertEqual(vm.field,(618,4))
    self.assertEqual(vm.portrait_dialogue[-1],(self.blocks['fei'],0,1,actor))
 def test_reachable_code_no_new_roster_heals_save_or_state(self):
  decoded,warnings=reachable_instructions(AuditScript(self.room.parts[5].data),*load_native_metadata());self.assertFalse(warnings)
  self.assertEqual({v&~1 for i in decoded.values()for _,v in variable_operands(i)if v<0x400},{0x14})
  self.assertFalse({i.extended_opcode for i in decoded.values()}&{0x18,0x19,0x1A,0x42,0x56,0xCF,0xA1,0xA4})
  self.assertFalse({i.opcode for i in decoded.values()}&{0x79,0x7A})
  self.assertTrue(any(i.extended_opcode==0x99 and i.raw==bytes.fromhex('FE9901')for i in decoded.values()))
  self.assertEqual(md._read_field_entry(self.script.to_bytes(),0),md.FieldEntryAddition(0,640,0,4,4))
 def test_director_keeps_controls_after_first_release(self):
  start=self.script.get_script_pointer(13,1);code=self.script.bytecode;idle=code.index(b'\xFE\x53',start)+2
  self.assertEqual(self.vm().execute(start,stop=(idle,)),idle)
  self.assertEqual(code[idle:idle+3],md._wait());self.assertEqual(code[idle+3:idle+6],md._jump(idle))
 def test_invalid_inputs_refused(self):
  bad=bytearray(self.original);bad[-1]^=1
  with self.assertRaisesRegex(p.SearchError,'Unknown full'):p._story(self.original,bytes(bad),self.contract['story'])
  with self.assertRaisesRegex(p.SearchError,'Resource overlap'):p.prepare_merkava_search(self.d.read,replacements={848:b'occupied'})
  with self.assertRaisesRegex(p.SearchError,'Source 848'):p.prepare_merkava_search(lambda i:b'bad'if i==848 else self.d.read(i))
 def test_named_speakers_green_unnamed_operator_unaltered(self):
  marked,audit=dialogue.mark_dialogue(self.room.parts[7].data,name_color='green')
  original=dialogue.retail_blocks(self.room.parts[7].data);after=dialogue.retail_blocks(marked)
  for key in('sigurd','fei'):
   block=self.blocks[key];self.assertIn(block,audit['marked_block_ids'])
   self.assertTrue(after[block].text.startswith(color.MARKER_TOKEN))
   self.assertEqual(after[block].text.replace(color.MARKER_TOKEN,'').replace(color.ORDINARY_TOKEN,''),original[block].text)
  report=self.blocks['report'];self.assertNotIn(report,audit['marked_block_ids'])
  self.assertEqual(after[report].payload,original[report].payload)
 def test_original_music_carries_without_extra_heal_or_music(self):
  self.assertEqual(AtelScript(parse_field(self.original).parts[5].data).bytecode[0x138:0x13B],bytes.fromhex('753880'))
  decoded,_=reachable_instructions(AuditScript(self.room.parts[5].data),*load_native_metadata())
  self.assertFalse(any(i.opcode in(0x75,0x79,0x7A)for i in decoded.values()))
if __name__=='__main__':unittest.main(verbosity=2)
