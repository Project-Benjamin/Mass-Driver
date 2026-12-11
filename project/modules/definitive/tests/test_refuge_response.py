"""Canonical refuge source/control tests, distinct from native scene acceptance."""
from pathlib import Path
from importlib.util import find_spec
import copy,itertools,json,re,struct,unittest
from unittest.mock import patch
ROOT=next(parent for parent in Path(__file__).resolve().parents
          if (parent/"project.json").is_file() and (parent/"shared").is_dir())
def retail_source(disc):
 config=ROOT/"project.local.json"
 if config.is_file():
  value=json.loads(config.read_text(encoding="utf-8-sig")).get("sources",{}).get(f"retail_disc{disc}",{}).get("path")
  if value:
   source=Path(value)
   if not source.is_absolute():source=ROOT/source
   if source.is_file():return source
 source=ROOT/f"Xenogears (Disc {disc}).bin"
 return source if source.is_file() else None
DISC2=retail_source(2)
from modules.definitive import refuge_response as p
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_nisan_campaign import NisanVM
from modules.definitive.dialogue import mark_dialogue
from modules.mass_driver import build as md
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgatel import AtelScript as AuditScript,load_native_metadata,reachable_instructions,decode_instruction
B,E=load_native_metadata()
class RefugeControlVM(NisanVM):
 """Only live party swap/FE1A-ready bookkeeping modeled, never loading/pose."""
 def __init__(self,script,party):super().__init__(script);self.party=list(party);self.pending_character=None;self.party_ops=[]
 def execute(self,pc,*,stop=(),limit=2500):
  for _ in range(limit):
   try:return super().execute(pc,stop=stop,limit=limit)
   except AssertionError as error:
    match=re.fullmatch(r'Unexpected Nisan scene opcode([0-9A-F]{2}) at([0-9A-F]{4})',str(error))
    if not match:raise
    op,pc=(int(v,16)for v in match.groups());i=decode_instruction(AuditScript(self.script.to_bytes()),pc,B,E)
    if op==0xC6:pass
    elif op==0xFE and i.extended_opcode in(0x18,0x19,0x1A):
     self.party_ops.append(i.raw.hex())
     if i.extended_opcode==0x19:
      character=i.raw[2]
      if character in self.party:self.party.remove(character);self.party.append(255)
     elif i.extended_opcode==0x18:
      character=i.raw[2];assert character not in self.party
      self.party[self.party.index(255)]=character;self.pending_character=character
     else:
      assert self.pending_character is not None
      value=struct.unpack_from('<H',self.state,0x1D30)[0]|(1<<self.pending_character)
      struct.pack_into('<H',self.state,0x1D30,value);self.pending_character=None
    else:raise
    pc+=i.size
  raise AssertionError('Control model did not reach a finite exit')
@unittest.skipUnless(DISC2 is not None,"Checked USA retail Disc2 required")
class RefugeTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.d=RetailDisc(DISC2,2);cls.original=cls.d.read(1842);cls.contract=json.loads(p.CONTRACT.read_text())
  cls.variants=p._prior_variants(cls.original);cls.outputs={}
  for kind,prior in cls.variants.items():
   cls.outputs[kind]=p._story(cls.original,prior,cls.contract['story'])
  cls.result,cls.audit=p.prepare_refuge_response(cls.d.read,replacements={38:b'earlier battle repair'})
  cls.refuge=parse_field(cls.result[850]);cls.script=AtelScript(cls.refuge.parts[5].data)
 def vm(self,script=None,party=(9,255,255)):
  vm=RefugeControlVM(script or self.script.to_bytes(),party);vm.state[:]=bytes((i*37+13)&255 for i in range(len(vm.state)))
  struct.pack_into('<H',vm.state,0x1D30,struct.unpack_from('<H',vm.state,0x1D30)[0]|0x201)
  vm.state[0x22B1:0x22B4]=bytes(3);return vm
 def test_exact64compositions_change_only_two_fivebyte_hooks_and_one_append(self):
  self.assertEqual(len(self.variants),64)
  for kind,(result,audit)in self.outputs.items():
   before,after=[parse_field(x)for x in(self.variants[kind],result)]
   for n in range(9):
    if n!=5:self.assertEqual(before.parts[n].data,after.parts[n].data)
   old,new=[AtelScript(x.parts[5].data)for x in(before,after)]
   expected=bytearray(old.bytecode)
   for hook in(0xB82,0xE7F):expected[hook:hook+5]=md._jump(audit['wrapper'])+b'\x5B\x5B'
   self.assertEqual(new.bytecode[:len(expected)],expected)
   self.assertEqual(new.to_bytes()[:new.bytecode_offset],old.to_bytes()[:old.bytecode_offset])
 def test_original49through80_fullcouncil_film_and_cleanup_exact(self):
  for kind,(result,_)in self.outputs.items():
   old,new=[AtelScript(parse_field(x).parts[5].data)for x in(self.variants[kind],result)]
   for lo,hi in((0x63,0x68),(0xAE4,0xB82),(0xDF5,0xE7F),(0x1EE1,0x21EF),(0x2216,0x2343)):
    self.assertEqual(new.bytecode[lo:hi],old.bytecode[lo:hi])
   self.assertEqual(new.get_script_pointer(29,13),0x1EE1)
   self.assertEqual(new.bytecode[0x1EE1:0x1EE5],bytes.fromhex('F5310053'))
   self.assertEqual(new.bytecode[0x21EE],0)
 def test_all64postreturned_wrappers_select_only_Citan_without_record_changes(self):
  for kind,(result,audit)in self.outputs.items():
   for hook in(0xB82,0xE7F):
    vm=self.vm(parse_field(result).parts[5].data,(0,255,255));before=bytes(vm.state)
    vm.execute(hook);self.assertEqual(vm.field,(122,0));self.assertEqual(vm.party,[9,255,255])
    self.assertEqual(vm.state,before);self.assertEqual(vm.party_ops,['fe1900','fe1809','fe1a'])
   self.assertEqual(audit['hooks'],[0xB82,0xE7F]);self.assertTrue(audit['shared_single_wrapper'])
 def test_resource_ownership_and_protected698(self):
  self.assertEqual(set(self.result),{38,850,851,1842});self.assertEqual(self.result[38],b'earlier battle repair')
  self.assertEqual(self.audit['allocated_resources'],[]);self.assertEqual(self.audit['runtime_status'],'untested')
  self.assertIsNone(self.audit['story']['new_state_word']);self.assertNotIn(2002,self.result);self.assertNotIn(2003,self.result)
 def test_original_geometry_models_sprites_uploads_graphics_header_and_text_exact(self):
  old=parse_field(self.d.read(1978));self.assertEqual(self.result[851],self.d.read(1979))
  self.assertEqual(old.header[:0x100],self.refuge.header[:0x100]);self.assertEqual(old.header[0x154:],self.refuge.header[0x154:])
  for n in(0,1,2,3,4,6,8):self.assertEqual(old.parts[n].data,self.refuge.parts[n].data)
  before=parse_dialogue(old.parts[7].data).blocks;after=parse_dialogue(self.refuge.parts[7].data).blocks
  self.assertEqual([b.payload for b in before],[b.payload for b in after[:len(before)]])
 def test_actualnative_Citan_and_resident_pose_initializers_retained(self):
  old=AtelScript(parse_field(self.d.read(1978)).parts[5].data)
  for actor in(10,24,25,26,34,38):self.assertEqual(old.get_script_pointer(actor,0),self.script.get_script_pointer(actor,0))
  self.assertEqual(self.script.bytecode[0x83:0x8D],bytes.fromhex('160980FE0D098000A700'))
  self.assertEqual(self.script.get_script_pointer(10,1),0x8B)
  self.assertEqual(self.script.bytecode[self.script.get_script_pointer(34,0):self.script.get_script_pointer(34,0)+3],b'\xBC\x2A\x00')
 def test_only_Citan_PC_and_no_awake_Fei_initializer_or_new_savedword(self):
  decoded,warnings=reachable_instructions(AuditScript(self.script.to_bytes()),B,E);self.assertEqual(warnings,[])
  self.assertEqual([i.raw for i in decoded.values()if i.opcode==0x16],[bytes.fromhex('160980')])
  for actor in range(self.script.entity_count):
   root=self.script.get_script_pointer(actor,0);self.assertNotEqual(self.script.bytecode[root:root+2],bytes.fromhex('1600'))
  self.assertFalse(any(i.opcode in(0x3A,0x3B,0x79,0x7A,0x87,0x8C,0x8D,0xBA,0xBB)for i in decoded.values()))
  self.assertFalse(any(i.extended_opcode in(0x3A,0x3B,0x41,0x42,0x84,0x9F,0xA1,0xA4,0xCF,0xDE)for i in decoded.values()))
 def test_optional_care_conversations_all_orders_and_repeats_preserve_records(self):
  for order in itertools.permutations((24,25,26)):
   vm=self.vm();before=bytes(vm.state)
   for actor in(*order,*order):vm.execute(self.script.get_script_pointer(actor,2))
   self.assertEqual(vm.state,before);self.assertEqual(vm.party,[9,255,255]);self.assertFalse(vm.party_ops)
   self.assertEqual(len(vm.dialogue),12)
 def test_repeated_NotYet_stays_Citan_without_loading_or_extra_flags(self):
  vm=self.vm();before=bytearray(vm.state);vm.choice=2;struct.pack_into('<H',before,0x1930+0x14,2)
  for _ in range(5):vm.execute(self.script.get_script_pointer(38,2));self.assertIsNone(vm.field)
  self.assertEqual(vm.state,before);self.assertEqual(vm.party,[9,255,255]);self.assertFalse(vm.party_ops)
 def test_confirm_restores_original_Feialone_before_exact6980(self):
  vm=self.vm();before=bytearray(vm.state);vm.choice=1;struct.pack_into('<H',before,0x1930+0x14,1)
  vm.execute(self.script.get_script_pointer(38,2))
  self.assertEqual(vm.state,before);self.assertEqual(vm.party,[0,255,255]);self.assertEqual(vm.field,(698,0))
  self.assertEqual(vm.party_ops,['fe1909','fe1800','fe1a'])
 def test_director_persists_after_release_without_STOP_relock(self):
  c=self.script.bytecode;start=self.script.get_script_pointer(34,1);idle=c.index(bytes.fromhex('FE53'),start)+2
  vm=self.vm();self.assertEqual(vm.execute(start,stop=(idle,)),idle)
  self.assertEqual(c[idle:idle+6],md._wait()+md._jump(idle))
 def test_authored_camera_menu_Saveoff_no_heal_init_and_ordinary_approaches(self):
  self.assertEqual(md._read_field_entry(self.refuge.parts[5].data,0),p.ARRIVAL)
  self.assertEqual(self.audit['refuge']['ordinary_floor']['connected_ordinary_triangles'],180)
  start=self.script.get_script_pointer(0,0);c=self.script.bytecode[start:start+40]
  self.assertIn(bytes.fromhex('753980FE4FFE9901'),c);self.assertIn(nortune_no_encounters(),c)
  old=AtelScript(parse_field(self.d.read(1978)).parts[5].data);self.assertEqual(c[:20],old.bytecode[8:0x1C])
 def test_green_Citan_labels_and_plain_unnamed_people_and_choice(self):
  _,audit=mark_dialogue(self.refuge.parts[7].data,name_color='green');ids=self.audit['refuge']['blocks']
  self.assertTrue({ids['citan_sister'],ids['citan_child']}<=set(audit['marked_block_ids']))
  self.assertFalse({ids['sister'],ids['child'],ids['leave']}&set(audit['marked_block_ids']))
 def test_bad_sources_targets_protected_carbonite_unknown_compositions_failclosed(self):
  for resource in(36,492,850,851,1842,1978,1979,2002,2003):
   with self.subTest(resource=resource),self.assertRaises(p.RefugeError):p.prepare_refuge_response(lambda i:b'foreign'if i==resource else self.d.read(i))
  for current in({850:b'occupied'},{2002:self.d.read(2002)},{1842:self.original+b'foreign'},self.result):
   with self.assertRaises(p.RefugeError):p.prepare_refuge_response(self.d.read,replacements=current)
 def test_contract_cannot_reserve_state_redirect_target_or_expand_variants(self):
  for change in('field','state','resource','protected','source'):
   altered=copy.deepcopy(self.contract)
   if change=='field':altered['field']=121
   elif change=='state':altered['new_state_word']='03C0'
   elif change=='resource':altered['owned_resources'][0]=848
   elif change=='protected':altered['protected_resources'][0]=1978
   else:altered['checked_inputs'][0]['resource']=38
   with self.subTest(change=change),patch.object(p.json,'loads',return_value=altered):
    with self.assertRaises(p.RefugeError):p.prepare_refuge_response(self.d.read)
  bad=copy.deepcopy(self.contract['story']);bad['allowed_prior_variants'].append(bad['allowed_prior_variants'][0])
  with self.assertRaisesRegex(p.RefugeError,'Finite prior'):p._story(self.original,self.original,bad)
 def test_earned_cold13_contract_and_separate_original_path_are_guarded(self):
  old=AtelScript(parse_field(self.original).parts[5].data)
  self.assertEqual(old.get_script_pointer(8,1),0x64D)
  self.assertEqual(old.bytecode[0xDF5:0xDFD],bytes.fromhex('0202000D0040850E'))
  self.assertEqual(old.bytecode[0xB64:0xB87],old.bytecode[0xE61:0xE84])
  self.assertEqual(old.bytecode[0xE61:0xE84],p.NATIVE_COLD)
  self.assertEqual(self.contract['story']['cold_saved_path'],p.COLD_SAVED_PATH)
  for key,value in(('parameter',5),('call_pc',0xB64),('return_pc',0xB67),('protected_cleanup',[0xE64,0xE7E]),('hook',{'pc':0xE7E,'raw':'98ba820080'}),('shared_wrapper',False)):
   bad=copy.deepcopy(self.contract['story']);bad['cold_saved_path'][key]=value
   with self.subTest(key=key),self.assertRaisesRegex(p.RefugeError,'Cold13 story contract'):p._story(self.original,self.original,bad)
 @unittest.skipUnless(find_spec('unicorn'),'Bounded native consumer audit needs Unicorn')
 def test_native_both_original_blocked_callers_release_only_after_full_child_STOP(self):
  from modules.definitive.cpu_audit import Machine
  from shared.tools.xgfield import decompress_lzss
  packed=self.d.read(36);code=decompress_lzss(packed+bytes(64),int.from_bytes(packed[:4],'little')).data
  self.assertEqual(struct.unpack_from('<I',code,0x3E7B0+9*4)[0],0x8009F0A0)
  self.assertEqual(struct.unpack_from('<I',code,0x3E7B0)[0],0x800A1B70)
  original=AtelScript(parse_field(self.original).parts[5].data)
  for call,returned in((0xB64,0xB67),(0xE61,0xE64)):
   machine=Machine(code,0x8006FAF0);kernel,caller,child,array,script,halt=0x80110000,0x80100000,0x80102000,0x80101000,0x80130000,0x801FF100
   put=lambda a,v,n=4:machine.write(a,int(v).to_bytes(n,'little'))
   get=lambda a,n=4:int.from_bytes(machine.read(a,n),'little')
   saved=bytes((i*37+13)&255 for i in range(0x2358));variables=bytes((i*17+3)&255 for i in range(0x800))
   machine.write(kernel,saved);machine.write(0x800C3A68,variables);machine.write(script,original.bytecode)
   for address,value in((0x8005A39C,kernel),(0x800AFB10,array),(array+29*0x5C+0x4C,child),(0x800ADC00,script)):put(address,value)
   put(caller+0xCC,call,2);put(caller+0xCE,0,1);put(caller+0xCF,1,1);put(caller+0x90,0x50000);put(child+0xCE,0,1);put(child+0x98,0x440000)
   def boundary(handler,actor,pc,bits):
    put(0x800B0078,actor);put(0x800B00C0,0);machine.reg('sp',0x801FF000);machine.reg('ra',halt);machine.end,machine.reached=halt,False
    machine.cpu.emu_start(handler,0,timeout=1_000_000,count=3000);self.assertTrue(machine.reached)
    self.assertEqual(get(caller+0xCC,2),pc);self.assertEqual(get(caller+0x90)&0x30000,bits)
    self.assertEqual(machine.read(kernel,len(saved)),saved);self.assertEqual(machine.read(0x800C3A68,len(variables)),variables)
   boundary(0x8009F0A0,caller,call,0x10000);put(child+0xCE,1,1)
   boundary(0x8009F0A0,caller,call,0x20000);boundary(0x8009F0A0,caller,call,0x20000)
   put(child+0xCC,0x21EE,2);boundary(0x800A1B70,child,call,0x20000)
   boundary(0x8009F0A0,caller,returned,0)
 @unittest.skipUnless(find_spec('unicorn'),'Bounded native consumer audit needs Unicorn')
 def test_native_original_cleanup_establishes_Fei_and_member_bits_on_both_paths(self):
  """Actual saved-data consumers; renderer/CD edges are deliberately unexecuted."""
  from modules.definitive.cpu_audit import Machine
  from shared.tools.xgfield import decompress_lzss
  packed=self.d.read(36);code=decompress_lzss(packed+bytes(64),int.from_bytes(packed[:4],'little')).data
  original=AtelScript(parse_field(self.original).parts[5].data);c=original.bytecode
  self.assertEqual(original.get_script_pointer(30,4),0x2216);self.assertEqual(original.get_script_pointer(30,6),0x22F2)
  handlers={(False,op):struct.unpack_from('<I',code,0x3E7B0+op*4)[0]for op in(0xBA,0xBB)}
  handlers.update({(True,op):struct.unpack_from('<I',code,0x3EBB0+op*4)[0]for op in(0x3A,0x9F,0xA1)})
  self.assertEqual(handlers,{(False,0xBA):0x800965A8,(False,0xBB):0x800965F4,(True,0x3A):0x8008CED0,(True,0x9F):0x800883D4,(True,0xA1):0x80088360})
  ops=[]
  for start in(0x2216,0x22F2):
   pc=start
   while c[pc]!=0:
    i=decode_instruction(AuditScript(original.to_bytes()),pc,B,E);ops.append(i);pc+=i.size
  for exit_pc,mode,mask,flags in itertools.product((0xB82,0xE7F),(0,1),(0,0xFFFF),((1,0,1),(0,1,0))):
   with self.subTest(exit=hex(exit_pc),mode=mode,mask=mask,flags=flags):
    m=Machine(code,0x8006FAF0);K,A,S,ARRAY,HALT=0x80110000,0x80100000,0x80103000,0x80101000,0x801FF100
    put=lambda a,v,n=4:m.write(a,int(v).to_bytes(n,'little'));get=lambda a,n=4:int.from_bytes(m.read(a,n),'little')
    saved=bytearray((i*37+13)&255 for i in range(0x2358));saved[0x22B1:0x22B4]=bytes(flags);struct.pack_into('<H',saved,0x1D30,mask)
    for ch,gear in enumerate((1,2,16,4,5,6,9,7,8,16,18)):
     at=0x26C+ch*0xA4;saved[at+0xA0]=gear;struct.pack_into('<HHHH',saved,at+0x4C,30+ch,420+17*ch,2+ch,80+ch)
    for gear in range(20):
     at=0x978+gear*0xA4;struct.pack_into('<HH',saved,at+0x38,100+gear,4000+120*gear);struct.pack_into('<II',saved,at+0x60,200+gear,7000+900*gear)
    variables=bytes((i*17+3)&255 for i in range(0x800));m.write(K,saved);m.write(0x800C3A68,variables)
    for address,value in((0x8005A39C,K),(0x800B0078,A),(0x800ADC00,S),(0x800ADB1C,mode),(0x800AFB10,ARRAY),(0x800AFD1C,1),(0x800B2268,0)):put(address,value)
    for slot,ch in enumerate((2,0,255)):
     put(0x80062590+slot*4,ch);put(0x8006FABC+slot*4,ch);put(0x8005A444+slot*4,255);put(0x8005A414+slot*4,0x80150000+slot*0x14000)
    for actor in range(39):put(ARRAY+actor*0x5C+0x4C,A if actor==1 else 0x80106000+actor*0x200)
    def run(start,end=HALT):
     m.reg('sp',0x801FF000);m.reg('ra',HALT);m.end,m.reached=end,False
     m.cpu.emu_start(start,0,timeout=1_000_000,count=200000);self.assertTrue(m.reached)
    def remove(ch):
     m.write(S+0x10,bytes((0xFE,0x19,ch)));put(A+0xCC,0x11,2);m.reg('s0',255);run(0x8008C380,0x8008C7C4) # afterDrawSync
    def add(ch):
     m.write(S+0x10,bytes((0xFE,0x18,ch)));put(A+0xCC,0x11,2);run(0x8008BE1C,0x8008BE94) # beforeCDstart
     put(0x800ADB1C,0);put(0x800ADBC8,ch);m.reg('a0',ch);run(0x8008B978);put(0x800ADB1C,mode) # isolated native member-bit branch
    # This helper resolves literal character identifiers unchanged. The
    # frame/lock masks index characters, independently of their assigned Gear.
    for ch in range(11):
     m.reg('a0',ch);run(0x8008CF3C);self.assertEqual(m.reg('v0'),ch)
    expected=bytearray(saved)
    for i in ops:
     if i.opcode==0xC6:continue # Scheduler budget only, no simulated renderer/CD.
     if i.opcode==0xFE:
      ext=i.extended_opcode
      if ext==0x19:remove(i.raw[2]);continue
      self.assertIn(ext,(0x3A,0x9F,0xA1));char=int.from_bytes(i.raw[3:5]if ext==0x9F else i.raw[2:4],'little')&0x7FFF
      if ext in(0x3A,0x9F):
       at=0x1D32 if ext==0x3A else 0x2318;old=struct.unpack_from('<H',expected,at)[0]
       value=old|(1<<char)if ext==0x3A else old&~(1<<char);struct.pack_into('<H',expected,at,value&0xFFFF)
      else:expected[0x30C+char*0xA4]=int.from_bytes(i.raw[4:6],'little')&0x7FFF
      handler=handlers[True,ext]
     else:
      self.assertIn(i.opcode,(0xBA,0xBB));old=struct.unpack_from('<H',expected,0x1D30)[0];bit=1<<i.raw[1]
      struct.pack_into('<H',expected,0x1D30,old|bit if i.opcode==0xBA else old&~bit);handler=handlers[False,i.opcode]
     m.write(S+0x10,i.raw);put(A+0xCC,0x11 if i.opcode==0xFE else 0x10,2);run(handler)
     self.assertEqual(get(A+0xCC,2),0x10+len(i.raw))
    add(0);expected[0x22B1:0x22B4]=m.read(K+0x22B1,3);struct.pack_into('<H',expected,0x1D30,struct.unpack_from('<H',expected,0x1D30)[0]|1)
    self.assertEqual(m.read(K,len(expected)),expected);self.assertEqual(m.read(0x800C3A68,0x800),variables)
    self.assertEqual([get(0x80062590+s*4)for s in range(3)],[0,255,255]);self.assertEqual(get(K+0x1D30,2)&0x201,0x201)
    self.assertEqual(expected[0x30C+9*0xA4],16);self.assertEqual(get(K+0x22B1,1),0)
    baseline=m.read(K,len(expected));remove(0);add(9)
    self.assertEqual([get(0x80062590+s*4)for s in range(3)],[9,255,255]);self.assertEqual(m.read(K,len(expected)),baseline)
    remove(9);add(0);self.assertEqual([get(0x80062590+s*4)for s in range(3)],[0,255,255])
    self.assertEqual(m.read(K,len(expected)),baseline);self.assertEqual(m.read(0x800C3A68,0x800),variables)
 @unittest.skipUnless(find_spec('unicorn'),'Bounded native consumer audit needs Unicorn')
 def test_native_party_bookkeeping_and_no_Fei_callback_preserve_all_saved_records(self):
  """Actual CPU consumers; CD/rendered-PC cleanup are explicit unexecuted edges."""
  from modules.definitive.cpu_audit import Machine
  from shared.tools.xgfield import decompress_lzss
  packed=self.d.read(36);overlay=decompress_lzss(packed+bytes(64),int.from_bytes(packed[:4],'little')).data
  self.assertEqual(struct.unpack_from('<I',overlay,0x3EBB0+4*0x1A)[0],0x8008B894)
  kernel_address,actor,command,array,full,halt=0x80110000,0x80100000,0x80103000,0x80101000,0x80130000,0x801FF100
  for mode in(0,1):
   with self.subTest(bookkeeping_mode=mode):
    machine=Machine(overlay,0x8006FAF0)
    put=lambda address,value,width=4:machine.write(address,int(value).to_bytes(width,'little'))
    get=lambda address,width=4:int.from_bytes(machine.read(address,width),'little')
    kernel=bytearray((i*37+13)&255 for i in range(0x2358));kernel[0x22B1:0x22B4]=bytes(3)
    struct.pack_into('<H',kernel,0x1D30,struct.unpack_from('<H',kernel,0x1D30)[0]|0x201)
    for character in range(11):
     at=0x26C+character*0xA4;struct.pack_into('<HHHH',kernel,at+0x4C,30+character,420+17*character,2+character,80+character)
    for gear in range(20):
     at=0x978+gear*0xA4;struct.pack_into('<HH',kernel,at+0x38,100+gear,4000+120*gear);struct.pack_into('<II',kernel,at+0x60,200+gear,7000+900*gear)
    variables=bytes((i*17+3)&255 for i in range(0x800));machine.write(kernel_address,kernel);machine.write(0x800C3A68,variables)
    for address,value in((0x8005A39C,kernel_address),(0x800B0078,actor),(0x800ADC00,command),(0x800ADB1C,mode),(0x800AFB10,array),(0x800AFD1C,1),(0x800B2268,0)):
     put(address,value)
    for slot,character in enumerate((0,255,255)):
     put(0x80062590+4*slot,character);put(0x8006FABC+4*slot,character);put(0x8005A444+4*slot,255);put(0x8005A414+4*slot,0x80150000+slot*0x14000)
    def run(start,end=halt):
     machine.reg('sp',0x801FF000);machine.reg('ra',halt);machine.end,machine.reached=end,False
     machine.cpu.emu_start(start,0,timeout=1_000_000,count=200000)
     self.assertTrue(machine.reached,f'Native boundary{end:08X} not reached')
    def remove(character):
     put(0x800ADC00,command);put(0x800B0078,actor);machine.write(command+0x10,bytes((0xFE,0x19,character)));put(actor+0xCC,0x11,2);machine.reg('s0',255)
     run(0x8008C380,0x8008C7C4) # afterDrawSync; no constructedPC mapping
    def add(character):
     put(0x800ADC00,command);machine.write(command+0x10,bytes((0xFE,0x18,character)));put(actor+0xCC,0x11,2)
     run(0x8008BE1C,0x8008BE94) # free-slot bookkeeping beforeCDstart
     put(0x800ADB1C,0);put(0x800ADBC8,character);machine.reg('a0',character)
     run(0x8008B978) # actual isolated implicit1D30 OR branch, no constructor
     put(0x800ADB1C,mode)
    remove(0);add(9)
    self.assertEqual([get(0x80062590+4*i)for i in range(3)],[9,255,255])
    self.assertEqual(machine.read(kernel_address,len(kernel)),kernel);self.assertEqual(machine.read(0x800C3A68,0x800),variables)
    remove(9);add(0)
    # Exact emitted root table contains Citan9 alone. Native FE1A's real
    # post-load Fei0 scan completes without invoking any16/00 initializer.
    machine.write(full,self.script.to_bytes())
    for address,value in((0x800ADBF8,full),(0x800ADC00,full+self.script.bytecode_offset),(0x800ADBFC,self.script.entity_count),(0x800ADB1C,1),(0x800ADBC8,0),(0x800B06B8,array),(0x800AFC7C,64),(0x800AFD1C,38)):
     put(address,value)
    machine.reg('a0',0);run(0x8008B978)
    self.assertEqual([get(0x80062590+4*i)for i in range(3)],[0,255,255])
    self.assertEqual(machine.read(kernel_address,len(kernel)),kernel);self.assertEqual(machine.read(0x800C3A68,0x800),variables)

 def test_unnamed_resident_lines_clear_previous_Citan_portrait_all_orders(self):
  from modules.definitive.tests.test_merkava_search import SearchVM
  for order in itertools.permutations((p.SISTER,p.CHILD_A,p.CHILD_B)):
   vm=SearchVM(self.script.to_bytes());vm.portraits={p.CITAN:9,p.SISTER:255,p.CHILD_A:255,p.CHILD_B:255}
   before=bytes(vm.state)
   for actor in order+order:
    vm.actor=actor;vm.execute(self.script.get_script_pointer(actor,2))
    self.assertEqual([row[1]for row in vm.portrait_dialogue[-2:]],[255,9])
    self.assertIsNone(vm.field);self.assertEqual(bytes(vm.state),before)
def nortune_no_encounters():return bytes.fromhex('F700800080')
if __name__=='__main__':unittest.main(verbosity=2)
