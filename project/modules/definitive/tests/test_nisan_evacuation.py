"""Evacuation composition/control/source tests; no native rendering claim."""
from pathlib import Path
import copy,itertools,json,re,struct,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[3]
from modules.definitive import nisan_evacuation as p
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_nisan_campaign import NisanVM
from modules.mass_driver import build as md
from shared.tools.xgatel import AtelScript as AuditScript,load_native_metadata,decode_instruction,reachable_instructions,variable_operands
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript
BASIC,EXTENDED=load_native_metadata()

class EvacuationVM(NisanVM):
 """Native presentation/calls/walk acknowledgements are modeled, not rendered."""
 def __init__(self,script):super().__init__(script);self.calls=[];self.walks=[];self.latest_position=None
 def execute(self,pc,*,stop=(),limit=2500):
  for _ in range(limit):
   try:return super().execute(pc,stop=stop,limit=limit)
   except AssertionError as error:
    match=re.fullmatch(r'Unexpected Nisan scene opcode([0-9A-F]{2}) at([0-9A-F]{4})',str(error))
    if not match:raise
    op,pc=(int(v,16)for v in match.groups());ins=decode_instruction(AuditScript(self.script.to_bytes()),pc,BASIC,EXTENDED)
    if op in(0x08,0x09):self.calls.append(tuple(self.code[pc+1:pc+3]))
    elif op==0x4A:self.walks.append(struct.unpack_from('<hh',self.code,pc+1))
    elif op==0x19:self.latest_position=struct.unpack_from('<hh',self.code,pc+1)
    elif op in(0x0B,0x18,0x1A,0x5F):pass
    elif op in(0x29,0xC0,0xC6):pass
    elif op==0xFE and ins.extended_opcode==0x77:pass
    else:raise
    pc+=ins.size
  raise AssertionError('Prototype control did not finish')

@unittest.skipUnless(all((ROOT/f'Xenogears (Disc {n}).bin').is_file()for n in(1,2)),
                     'Checked USA retail discs required')
class EvacuationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.d1,cls.d2=[RetailDisc(ROOT/f'Xenogears (Disc {n}).bin',n)for n in(1,2)]
  cls.contract=json.loads(p.CONTRACT.read_text());cls.original=cls.d2.read(1840)
  cls.source_parts=parse_field(cls.original);cls.donor_parts=parse_field(cls.d1.read(792))
  cls.variants=p._prior_variants(cls.original)
  cls.prepared={}
  for kind,prior in cls.variants.items():
   result,audit=p.prepare_nisan_evacuation(cls.d2.read,donor_disc=ROOT/'Xenogears (Disc 1).bin',replacements={1840:prior,12345:b'prior'})
   cls.prepared[kind]=(result,audit)
  cls.result,cls.audit=cls.prepared['mass_driver']
  cls.story=parse_field(cls.result[1840]).parts[5].data;cls.street=parse_field(cls.result[844]).parts[5].data
 def vm(self,script,phase=0,param=3):
  vm=EvacuationVM(script)
  vm.state[:]=bytes((i*37+19)&255 for i in range(len(vm.state)))
  vm.word(p.STATE,phase);vm.word(2,param);vm.state[0x1D34:0x1D37]=bytes((1,255,255));vm.writes.clear()
  return vm
 def assert_state(self,vm,before,value):
  expected=bytearray(before);struct.pack_into('<H',expected,0x1930+p.STATE,value)
  self.assertEqual(vm.state,expected,'Full kernel records/inventory/oldbanks changed outside03CA')
 def test_exact_two_prior_whole_variants_and_protected_bytes(self):
  for kind,(result,audit)in self.prepared.items():
   self.assertEqual(set(result),{844,845,1840,12345});self.assertEqual(result[12345],b'prior')
   self.assertEqual(audit['allocated_resources'],[]);self.assertEqual(audit['runtime_status'],'untested')
   prior_parts=parse_field(self.variants[kind]);new=parse_field(result[1840])
   for i in range(9):
    if i!=5:self.assertEqual(new.parts[i].data,prior_parts.parts[i].data)
   old,after=AtelScript(prior_parts.parts[5].data),AtelScript(new.parts[5].data)
   expected=bytearray(old.bytecode);expected[0x893:0x896]=md._jump(audit['story']['caller_gate_pc'])
   self.assertEqual(after.bytecode[:len(old.bytecode)],expected)
   oldheader=bytearray(old.to_bytes()[:old.bytecode_offset]);newheader=after.to_bytes()[:after.bytecode_offset]
   for actor,slot in((0,0),(31,12)):
    at=0x84+actor*0x40+slot*2;oldheader[at:at+2]=newheader[at:at+2]
   self.assertEqual(oldheader,newheader)
   self.assertEqual(old.get_script_pointer(9,1),after.get_script_pointer(9,1))
   self.assertEqual(after.bytecode[:0x39],old.bytecode[:0x39])
   self.assertEqual(after.bytecode[0x18B9:0x1B15],old.bytecode[0x18B9:0x1B15])
 def test_all_donor_geometry_graphics_models_banks_and_old_dialogue_exact(self):
  result=parse_field(self.result[844])
  for n in range(9):
   if n not in(5,7):self.assertEqual(result.parts[n].data,self.donor_parts.parts[n].data)
  self.assertEqual(self.result[845],self.d1.read(793))
  old=parse_dialogue(self.donor_parts.parts[7].data).blocks;new=parse_dialogue(result.parts[7].data).blocks
  self.assertEqual([b.payload for b in old],[b.payload for b in new[:len(old)]])
  self.assertEqual(md._read_field_entry(self.street,0),p.ARRIVAL)
  source,new=AtelScript(self.donor_parts.parts[5].data),AtelScript(self.street)
  for actor,slot,pc,raw in((1,0,0x82,'bc00'),(3,0,0x490,'160180fe0d018000')):
   self.assertEqual(source.get_script_pointer(actor,slot),pc);self.assertEqual(new.get_script_pointer(actor,slot),pc)
   self.assertEqual(new.bytecode[pc:pc+len(bytes.fromhex(raw))],bytes.fromhex(raw))
  self.assertEqual(source.get_script_pointer(3,1),0x498)
  self.assertEqual(new.get_script_pointer(3,1),0x4A1)
  self.assertEqual(new.bytecode[0x4A1:0x4A3],bytes.fromhex('a700'))
  init=new.get_script_pointer(0,0);self.assertEqual(new.bytecode[init:init+20],source.bytecode[0x5C:0x70])
  self.assertEqual(new.bytecode[init+20:init+28],bytes.fromhex('753980FE4FFE9901'))
 def test_strict_phase_parameter_healing_gate_all_cases(self):
  for phase,param in itertools.product((*range(64),0xA500,0xA52F,0xFFFF),range(8)):
   vm=self.vm(self.story,phase,param);before=bytes(vm.state)
   reached=vm.execute(self.audit['story']['init_pc'],stop=(0x3A,0x3E))
   self.assertEqual(reached,0x3E if param==3 and phase&1 and not phase&16 else 0x3A)
   self.assertEqual(vm.state,before)
 def test_child_intro_pending_complete_debug_and_highbits(self):
  for phase,param in itertools.product((*range(64),0xA500,0xA52F,0xFFFF),(3,6)):
   vm=self.vm(self.story,phase,param);before=bytes(vm.state)
   reached=vm.execute(self.audit['story']['child_pc'],stop=(0x182E,0x18B9))
   if param!=3 or phase&16:self.assertEqual(reached,0x182E)
   elif not phase&1:self.assertEqual(vm.dialogue,[19,20,21]);self.assertEqual(vm.code[reached],0)
   elif phase&0xE==0xE:self.assertEqual(reached,0x18B9);self.assertEqual(vm.dialogue,[])
   else:self.assertEqual(vm.code[reached],0);self.assertEqual(vm.dialogue,[])
   self.assertEqual(vm.state,before)
 def test_relocated_prefix_has_no_internal_absolute_branch_or_call(self):
  old=AtelScript(self.source_parts.parts[5].data);audit=AuditScript(old.to_bytes());pc=0x182E;calls=set()
  while pc<0x18B9:
   i=decode_instruction(audit,pc,BASIC,EXTENDED)
   self.assertNotIn(i.opcode,(1,2,5,0x0A,0xA6))
   if i.opcode in(7,8,9):calls.add((i.raw[1],i.raw[2]&31))
   pc+=i.size
  self.assertEqual(pc,0x18B9)
  self.assertEqual(calls,{(2,4),(4,4),(5,4),(6,4),(7,4),(8,4),(10,5),(32,9)})
  for result,_ in self.prepared.values():
   after=AtelScript(parse_field(result[1840]).parts[5].data)
   for pair in calls:self.assertEqual(after.get_script_pointer(*pair),old.get_script_pointer(*pair))
  # Resolve callback closure directly from checked original source; no work/
  # proof or captured script is imported into the canonical tests/runtime.
  pending=list(calls);seen=set()
  while pending:
   pair=pending.pop()
   if pair in seen:continue
   seen.add(pair);entry=old.get_script_pointer(*pair)
   rooted=AuditScript(old.to_bytes());rooted.entry_points=lambda:[(*pair,entry)]
   decoded,warnings=reachable_instructions(rooted,BASIC,EXTENDED);self.assertEqual(warnings,[])
   self.assertFalse({v&~1 for i in decoded.values()for _,v in variable_operands(i)if v<0x400})
   self.assertFalse(any(i.opcode in(0x79,0x7A,0x87,0x8C,0x8D,0x98,0xBA,0xBB)or i.extended_opcode in(0x18,0x19,0x1A,0x3A,0x3B,0x41,0x42,0x84,0x9F,0xA1,0xA4,0xCF,0xDE)for i in decoded.values()))
   pending.extend((i.raw[1],i.raw[2]&31)for i in decoded.values()if i.opcode in(7,8,9))
  self.assertEqual(seen,calls)
 def test_post_child_caller_routes_and_per_bit_preservation(self):
  for phase,param in itertools.product((*range(64),0xA500,0xA52F,0xFFFF),(3,6)):
   vm=self.vm(self.story,phase,param);before=bytes(vm.state)
   reached=vm.execute(0x893,stop=(0x89E,))
   if param!=3 or phase&16:self.assertEqual(reached,0x89E);value=phase
   elif not phase&1:self.assertEqual(vm.field,(119,0));value=(phase&~0x2E)|1
   elif phase&0xE==0xE:self.assertEqual(reached,0x89E);value=phase|16
   else:self.assertEqual(vm.field,(119,0));value=phase
   self.assert_state(vm,before,value)
 def test_both_help_orders_actual_waypoint_bytes_and_premature_handoff(self):
  script=AtelScript(self.street)
  for order in((p.A,p.B),(p.B,p.A)):
   vm=self.vm(self.street,0xA501);before=bytes(vm.state)
   vm.execute(script.get_script_pointer(p.GUIDE,2));self.assertIsNone(vm.field)
   self.assertEqual(vm.dialogue,[self.audit['street']['blocks']['pending']])
   for actor in order:
    previous=len(vm.walks)
    vm.execute(script.get_script_pointer(actor,2))
    self.assertEqual(vm.walks[previous:],[tuple(x)for x in p.WALKS[actor]])
   vm.execute(script.get_script_pointer(p.GUIDE,2));self.assertEqual(vm.field,(617,3))
   self.assert_state(vm,before,0xA50F)
   self.assertEqual(vm.dialogue[-2:],[self.audit['street']['blocks'][k]for k in('guide','leave')])
 def test_single_walk_packet_then_progress_and_unlock_full_state(self):
  script=AtelScript(self.street)
  self.assertEqual(p.WALKS,{p.A:[(-174,1700)],p.B:[(174,1700)]})
  self.assertEqual(self.contract['resident_walks'],{'22':[[-174,1700]],'23':[[174,1700]]})
  for actor,bit in((p.A,p.RESIDENT_A),(p.B,p.RESIDENT_B)):
   rooted=AuditScript(self.street);entry=script.get_script_pointer(actor,2)
   rooted.entry_points=lambda:[(actor,2,entry)]
   decoded,warnings=reachable_instructions(rooted,BASIC,EXTENDED);self.assertEqual(warnings,[])
   walks=[i for i in decoded.values()if i.opcode==0x4A]
   self.assertEqual(len(walks),1,'No second blocking or zero-distance walk may remain')
   walk=walks[0];self.assertEqual(walk.raw,b'\x4A'+struct.pack('<hh',*p.WALKS[actor][0])+b'\xC0')
   tail=walk.pc+walk.size
   self.assertEqual(script.bytecode[tail:tail+10],b'\x3A'+struct.pack('<HH',p.STATE,bit)+b'\x40\xFE\x53\x2A\x00')
   self.assertEqual(script.bytecode[entry:entry+3],b'\x33\xFE\x54')
   for phase in(*range(64),0xA500,0xA521,0xFFFF):
    vm=self.vm(self.street,phase);before=bytes(vm.state)
    if phase&(1<<bit):
     vm.execute(entry);self.assertEqual(vm.state,before);self.assertEqual(vm.walks,[]);self.assertEqual(vm.dialogue,[])
    else:
     self.assertEqual(vm.execute(entry,stop=(walk.pc,)),walk.pc)
     self.assertEqual(vm.state,before,'Progress cannot precede the one actual walk acknowledgement')
     vm.execute(walk.pc);self.assertEqual(vm.walks,[p.WALKS[actor][0]])
     self.assert_state(vm,before,phase|(1<<bit))
 def test_director_arrives_once_then_never_relocks_or_STOPs(self):
  script=AtelScript(self.street);decoded,warnings=reachable_instructions(AuditScript(self.street),BASIC,EXTENDED)
  self.assertEqual(warnings,[]);start=script.get_script_pointer(1,1)
  unlock=next(pc for pc in sorted(decoded)if pc>=start and decoded[pc].extended_opcode==0x53);idle=unlock+2
  for phase in(0xA501,0xA521,0xA50F):
   vm=self.vm(self.street,phase);before=bytes(vm.state)
   self.assertEqual(vm.execute(start,stop=(idle,)),idle);self.assert_state(vm,before,phase|32)
   self.assertEqual(len(vm.dialogue),0 if phase&32 else 1)
  pc=idle
  for _ in range(4096):
   i=decoded[pc];self.assertIn(i.opcode,(1,0x26));self.assertNotEqual(pc,start)
   pc=int.from_bytes(i.raw[1:3],'little')if i.opcode==1 else pc+i.size
 def test_helped_residents_stay_visible_at_clear_road_endpoints_on_reentry(self):
  script=AtelScript(self.street)
  for actor,bit,key in((p.A,p.RESIDENT_A,'residentA'),(p.B,p.RESIDENT_B,'residentB')):
   for complete in(False,True):
    vm=self.vm(self.street,0xA501|((1<<bit)if complete else 0));before=bytes(vm.state)
    stop=vm.execute(script.get_script_pointer(actor,0));self.assertEqual(vm.state,before)
    self.assertEqual(vm.latest_position,p.WALKS[actor][-1]if complete else p.POINTS[key])
    self.assertEqual(vm.code[stop-1]==0x2A,complete)
   endpoint=p.WALKS[actor][-1]
   self.assertGreater(sum((x-y)**2 for x,y in zip(endpoint,p.POINTS['guide_approach'])),64**2)
  decoded,_=reachable_instructions(AuditScript(self.street),BASIC,EXTENDED)
  self.assertFalse(any(i.opcode==0x29 for i in decoded.values()),'No helped NPC should visibly pop out of view')
 def test_invalid_street_phase_returns_without_manufacturing_progress(self):
  script=AtelScript(self.street)
  for phase in(0,2,0xE,0xA500,0xA510,0xFFFF):
   vm=self.vm(self.street,phase);before=bytes(vm.state);vm.execute(script.get_script_pointer(1,1))
   self.assertEqual(vm.field,(617,3));self.assertEqual(vm.state,before)
 def test_new_map_has_only_Elly_and_no_combat_reward_heal_party_imports(self):
  decoded,warnings=reachable_instructions(AuditScript(self.street),BASIC,EXTENDED);self.assertEqual(warnings,[])
  self.assertEqual({v&~1 for i in decoded.values()for _,v in variable_operands(i)if v<0x400},{p.STATE})
  self.assertEqual([i.raw for i in decoded.values()if i.opcode==0x16],[bytes.fromhex('160180')])
  self.assertFalse(any(i.opcode in(0x79,0x7A,0x87,0x8C,0x8D)for i in decoded.values()))
  self.assertFalse(any(i.extended_opcode in(0x18,0x19,0x1A,0x3A,0x3B,0x41,0x42,0x7F,0x84,0x9F,0xA1,0xA4,0xCF,0xDE)for i in decoded.values()))
  self.assertEqual({tuple(v&0x7FFF for v in struct.unpack_from('<HH',i.raw,1))for i in decoded.values()if i.opcode==0x98},{(617,3)})
  self.assertEqual(self.audit['street']['ordinary_floor']['connected_ordinary_triangles'],124)
 def test_bad_sources_targets_donor_and_unknown_composition_fail_closed(self):
  for resource in(36,492,844,845,1840):
   with self.assertRaises(p.EvacuationError):p.prepare_nisan_evacuation(lambda n:b'foreign'if n==resource else self.d2.read(n),donor_disc=ROOT/'Xenogears (Disc 1).bin')
  for replacements in({844:b'overlap'},{1840:self.original+b'foreign'},self.result):
   with self.assertRaises(p.EvacuationError):p.prepare_nisan_evacuation(self.d2.read,donor_disc=ROOT/'Xenogears (Disc 1).bin',replacements=replacements)
  with self.assertRaises(p.EvacuationError):p.prepare_nisan_evacuation(self.d2.read,donor_disc=ROOT/'Xenogears (Disc 2).bin')
 def test_contract_cannot_redirect_reserved_resources_or_state(self):
  for change in('state','target','runtime','donor','story','walk'):
   altered=copy.deepcopy(self.contract)
   if change=='state':altered['state']['word']='03C8'
   elif change=='target':altered['target_resources'][0]['resource']=842
   elif change=='runtime':altered['runtime_resources'][0]['resource']=38
   elif change=='donor':altered['donor_bundle']['resource']=996
   elif change=='story':altered['story']['source']['resource']=1842
   elif change=='walk':altered['resident_walks']['23']=[[80,1900]]
   with self.subTest(change=change),patch.object(p.json,'loads',return_value=altered):
    with self.assertRaisesRegex(p.EvacuationError,'walking contract changed'if change=='walk'else'ownership changed'):
     p.prepare_nisan_evacuation(self.d2.read,donor_disc=ROOT/'Xenogears (Disc 1).bin')


 def test_unnamed_guide_clears_Elly_portrait_after_premature_reminders(self):
  from modules.definitive.tests.test_merkava_search import SearchVM
  vm=SearchVM(self.street);vm.actor=p.GUIDE;vm.portraits={p.GUIDE:255,p.ELLY:1}
  vm.word(p.STATE,0xA501)
  script=AtelScript(self.street);start=script.get_script_pointer(p.GUIDE,2)
  for _ in range(3):
   vm.execute(start);self.assertIsNone(vm.field)
   self.assertEqual(vm.portrait_dialogue[-1][1],1)
  vm.word(p.STATE,0xA507);vm.execute(start)
  line=[row for row in vm.portrait_dialogue if row[0]==self.audit['street']['blocks']['guide']]
  self.assertEqual(line[-1][1],255);self.assertEqual(vm.portrait_dialogue[-1][1],1)
  self.assertEqual(vm.field,(617,3));self.assertEqual(vm.word(p.STATE),0xA50F)
if __name__=='__main__':unittest.main(verbosity=2)
