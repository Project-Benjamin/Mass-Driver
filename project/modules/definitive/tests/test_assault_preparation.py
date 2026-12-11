"""Source, state and asset checks; separate from native emulator acceptance."""
from pathlib import Path
import hashlib,json,struct,sys,unittest
from itertools import product
ROOT=Path(__file__).resolve().parents[3]
from modules.definitive import assault_preparation as a
INPUT=ROOT/'work';DIALOGUE=ROOT/'modules/mass_driver/content'
from modules.definitive.build import RetailDisc
from modules.definitive.tests.test_nisan_campaign import NisanVM
from modules.mass_driver import build as md
from modules.mass_driver.tools.xgmissiles import _model_spans
from shared.tools.xgfield import parse_field,decompress_lzss
from shared.tools.xgscript import AtelScript
from shared.tools.xgatel import AtelScript as AuditScript,load_native_metadata,reachable_instructions,variable_operands,OpcodeInfo
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgencounter import EncounterTable
STATES=tuple(low|upper for upper in(0,0xA500,0x5A00,0xFF00)for low in range(0x100))

class VM(NisanVM):
 def __init__(self,script,state=None):
  super().__init__(script)
  if state is not None:self.state=bytearray(state)
  self.controls=True;self.calls=[]
 def execute(self,pc,*,stop=(),limit=2500):
  for _ in range(limit):
   if pc in stop:return pc
   c=self.code;op=c[pc]
   if op in(0,0x5B):return pc
   if op==1:pc=struct.unpack_from('<H',c,pc+1)[0]
   elif op==2:
    left,right,target=(struct.unpack_from('<H',c,pc+n)[0]for n in(1,3,6));mode=c[pc+5]
    self.assert_mode(mode);yes=self.word(left)==right if mode==0x40 else bool(self.word(left)&right)
    pc=pc+8 if yes else target
   elif op==0x3A:
    word,bit=struct.unpack_from('<HH',c,pc+1);self.word(word,self.word(word)|(1<<bit));pc+=6
   elif op==0x31:pc=struct.unpack_from('<H',c,pc+3)[0]
   elif op in(0x26,0x74):pc+=3
   elif op in(0xF5,0xD2):self.dialogue.append(struct.unpack_from('<H',c,pc+1)[0]);pc+=4
   elif op==0xFC:self.dialogue.append(struct.unpack_from('<H',c,pc+2)[0]);pc+=5
   elif op==0xA9:
    first,last=c[pc+1]>>4,c[pc+1]&15
    if self.choice and not 1<=self.choice<=last-first+1:raise AssertionError('Unreachable choice')
    self.word(0x14,self.choice);pc+=2
   elif op==0xF1:pc+=11
   elif op==7:self.calls.append((c[pc+1],c[pc+2]));pc+=3
   elif op==0x98:self.field=tuple(v&0x7FFF for v in struct.unpack_from('<HH',c,pc+1));return pc
   elif op==0xFE:
    ext=c[pc+1]
    if ext in(0x53,0x54):self.controls=ext==0x53;pc+=2
    elif ext==0x0D:pc+=4
    else:raise AssertionError(f'Unmodeled native requestFE{ext:02X} at{pc:04X}')
   elif op in(0x33,0x9C,0x5A):pc+=1
   else:raise AssertionError(f'Unmodeled instruction{op:02X} at{pc:04X}')
  raise AssertionError('Routine did not yield')

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.d=RetailDisc(ROOT/'Xenogears (Disc 2).bin',2)
  cls.output,cls.audit=a.prepare_assault_preparation(cls.d.read,input_root=INPUT,dialogue_root=DIALOGUE)
  cls.rooms={f:parse_field(cls.output[606+2*f])for f in a.FIELDS}
  cls.scripts={f:AtelScript(cls.rooms[f].parts[5].data)for f in a.FIELDS}
  cls.records={r['field']:r for r in cls.audit['rooms']}
  records={p['field']:p for p in json.loads(a.mass_driver_campaign.CONTRACT.read_text())['fields']}
  cls.originals={}
  for f,s in((123,384),(124,377)):
   spec=next(v for v in md.CLONES if v.target_field==s)
   prepared=md._prepare_clone(spec,INPUT,DIALOGUE)
   cls.originals[f]=parse_field(a.mass_driver_campaign._patch_clone(prepared,records[s])[0])
 def vm(self,field=123,state=0):
  v=VM(self.rooms[field].parts[5].data);v.word(a.STATE,state);v.word(0,0x14A);v.word(0x54,0x4567)
  v.word(0x248,0x1234);v.writes.clear();return v
 def actor(self,v,field,actor,slot=2):return v.execute(self.scripts[field].get_script_pointer(actor,slot))
 def preserved(self,v,before):
  allowed={0x1930+a.STATE,0x1931+a.STATE,0x1930+0x14,0x1931+0x14}
  self.assertTrue(all(x==y for i,(x,y)in enumerate(zip(before,v.state))if i not in allowed))
  self.assertEqual(v.word(0),0x14A);self.assertEqual(v.word(0x54),0x4567);self.assertEqual(v.word(0x248),0x1234)
 def test_exact_five_resources_and_explicit_campaign_state_ownership(self):
  self.assertEqual(set(self.output),{852,853,854,855,1944});self.assertEqual(self.audit['allocated_resources'],[])
  self.assertEqual(self.audit['allocated_words'],[0x03C6]);self.assertEqual(self.audit['runtime_status'],'untested')
  self.assertEqual(self.audit['owned_resources'],[852,853,854,855,1944])
  for cid in(852,853,854,855):self.assertEqual(self.d.read(cid),b"It's CDMAKE Dummy !\r\n\r\n ")
 def test_sole_original669_edit_and_complete_payload_preserved(self):
  old=AtelScript(parse_field(self.d.read(1944)).parts[5].data);new=AtelScript(parse_field(self.output[1944]).parts[5].data)
  expected=bytearray(old.bytecode);expected[0x55:0x5A]=md._jump(self.audit['story']['wrapper'])+b'\x5B\x5B'
  self.assertEqual(new.bytecode[:old.bytecode_size],expected)
  for actor in range(old.entity_count):
   for slot in range(32):self.assertEqual(new.get_script_pointer(actor,slot),old.get_script_pointer(actor,slot))
  for i in range(9):
   if i!=5:self.assertEqual(parse_field(self.output[1944]).parts[i].data,parse_field(self.d.read(1944)).parts[i].data)
  self.assertIn(bytes.fromhex('C6FE19FFFE19FEFE19FDFE1803FE1AFE1809FE1AFE420080FE420180FE420280'),new.bytecode[old.bytecode_size:])
 def test_no_changes_to_294_618_old33room_or_protected728(self):
  protected={cid:self.d.read(cid)for cid in(1194,1842,1374,1375,1360,1361,2062,2063)}
  after,_=a.prepare_assault_preparation(self.d.read,input_root=INPUT,dialogue_root=DIALOGUE,replacements=protected)
  for cid,data in protected.items():self.assertEqual(after[cid],data)
 def test_exact_magazine_geometry_and_old_models_and_graphics(self):
  for field,gid in((123,1375),(124,1361)):
   before=self.originals[field];after=self.rooms[field]
   pins=json.loads(a.CONTRACT.read_text())['canonical_pair'];pin=next(p for p in pins if p['field']==(384 if field==123 else 377))
   self.assertEqual(hashlib.sha256(self.output[607+2*field]).hexdigest(),pin['graphics_sha256'])
   for i in range(9):
    if i not in self.records[field]['changed_components']:self.assertEqual(before.parts[i].data,after.parts[i].data)
   if field==124:
    self.assertEqual(before.header[:0x10C],after.header[:0x10C])
    self.assertEqual(before.header[0x154:],after.header[0x154:])
   else:
    m0=before.parts[2].data;m1=after.parts[2].data
    self.assertEqual([m0[x:y]for x,y in _model_spans(m0)],[m1[x:y]for x,y in _model_spans(m1)][:-2])
    self.assertEqual(before.header[0x190:],after.header[0x190:len(before.header)])
    self.assertEqual(struct.unpack_from('<H',after.header,0x18C)[0],79)
    self.assertEqual(self.records[field]['props']['rocket_nodes'],[76,77])
   old=parse_dialogue(before.parts[7].data).blocks;new=parse_dialogue(after.parts[7].data).blocks
   self.assertEqual([b.payload for b in old],[b.payload for b in new[:len(old)]])
 def test_native_enemy_layout_exact_except_header_and_reachable_third_position(self):
  old=EncounterTable(parse_field(self.d.read(1412)).parts[6].data).formation(4)
  new=EncounterTable(self.rooms[123].parts[6].data)
  expected=bytearray(old);expected[1]=0x40;expected[2]=0x17;expected[0x1A]=0
  self.assertEqual(new.formation(0),bytes(expected))
  self.assertEqual(new.weights,(1,)+(0,)*15)
  self.assertFalse(any(EncounterTable(self.rooms[124].parts[6].data).weights))
 def test_native_4E_decoder_pin_and_reachable_state_bank_bounds(self):
  raw=self.d.read(36);native=decompress_lzss(raw+bytes(64),int.from_bytes(raw[:4],'little')).data
  self.assertEqual(struct.unpack_from('<I',native,0x3E7B0+4*0x4E)[0],0x80098370)
  self.assertEqual(native[0x80098418-0x8006FAF0:0x8009841C-0x8006FAF0],bytes.fromhex('06004224'))
  basic,extended=load_native_metadata();basic[0x4E]=OpcodeInfo(0x4E,'Native motion-only4E',6,(),False)
  for field in a.FIELDS:
   decoded,warnings=reachable_instructions(AuditScript(self.rooms[field].parts[5].data),basic,extended)
   self.assertFalse(warnings,warnings)
   self.assertTrue({v&~1 for i in decoded.values()for _,v in variable_operands(i)if v<0x400}<={0x14,a.STATE})
   self.assertFalse(any(i.raw[:2]in(bytes.fromhex('FE19'),bytes.fromhex('FE18'),bytes.fromhex('FE42'),bytes.fromhex('FECF'))for i in decoded.values()))
   self.assertTrue(any(i.raw==bytes.fromhex('FE9901')for i in decoded.values()))
 def test_intro_all_progress_bits_upper_patterns_repeat_controls(self):
  for state in STATES:
   v=self.vm(state=state);before=bytes(v.state);pc=self.scripts[123].get_script_pointer(a.DIRECTOR,1)
   v.execute(pc,stop=(self.records[123]['director_idle'],))
   self.assertTrue(v.controls);self.assertEqual(v.word(a.STATE),state|1)
   self.assertEqual(bool(v.dialogue),not bool(state&1));v.dialogue.clear()
   v.execute(pc,stop=(self.records[123]['director_idle'],));self.assertFalse(v.dialogue)
   self.preserved(v,before)
 def test_cargo_all_progress_bits_upper_patterns_decline_cancel_repeat(self):
  for state,choice in product(STATES,(0,1,2)):
   v=self.vm(state=state);v.choice=choice;before=bytes(v.state)
   self.actor(v,123,a.CARGO);expected=state|(2 if state&2 or choice==1 else 0)
   self.assertEqual(v.word(a.STATE),expected);self.assertTrue(v.controls);self.preserved(v,before)
 def test_stock_read_once_and_order_independent_preserves_upper_bits(self):
  for state in STATES:
   v=self.vm(124,state);before=bytes(v.state)
   self.actor(v,124,a.RECORD);self.assertEqual(v.word(a.STATE),state|4)
   self.assertTrue(v.controls);self.preserved(v,before);v.dialogue.clear()
   self.actor(v,124,a.RECORD);self.assertEqual(v.dialogue,[self.records[124]['blocks']['stock_repeat']])
 def test_reciprocal_door_gate_and_exact_native_motion_calls(self):
  for state in STATES:
   v=self.vm(state=state);before=bytes(v.state);self.actor(v,123,a.NORTH)
   self.assertEqual(v.field,(124,0)if state&2 else None)
   self.assertEqual(v.calls,[(14,0x24),(15,0x24)]if state&2 else[])
   if not state&2:self.assertTrue(v.controls)
   self.preserved(v,before)
   w=self.vm(124,state);self.actor(w,124,a.SOUTH);self.assertEqual(w.field,(123,1))
 def test_departure_requires_both_objectives_and_all_native_choices(self):
  for state,choice in product(STATES,(0,1,2)):
   v=self.vm(state=state);v.choice=choice;before=bytes(v.state);self.actor(v,123,a.SOUTH)
   leave=state&6==6 and choice==1
   self.assertEqual(v.field,(294,1)if leave else None)
   self.assertEqual(v.word(a.STATE),state|(8 if leave else 0))
   if not leave:self.assertTrue(v.controls)
   self.preserved(v,before)
 def test_normal_reload_preserves_progress_and_records_without_replaying_intro(self):
  v=self.vm();self.actor(v,123,a.CARGO);w=VM(self.rooms[124].parts[5].data,v.state)
  self.actor(w,124,a.RECORD);self.actor(w,124,a.SOUTH)
  x=VM(self.rooms[123].parts[5].data,w.state);self.actor(x,123,a.SOUTH)
  self.assertEqual(x.field,(294,1));self.assertEqual(x.word(a.STATE)&14,14)
  self.assertEqual(x.state[:0x1930],v.state[:0x1930]);self.assertEqual(x.state[0x1D30:],v.state[0x1D30:])
 def test_completed669_handoff_skips_recovery_without_rerunning_party_loader(self):
  s=AtelScript(parse_field(self.output[1944]).parts[5].data);entry=self.audit['story']['wrapper']
  recover=struct.unpack_from('<H',s.bytecode,entry+6)[0]
  for state in STATES:
   v=VM(parse_field(self.output[1944]).parts[5].data);v.word(a.STATE,state);before=bytes(v.state)
   reached=v.execute(entry,stop=(recover,))
   self.assertEqual(v.field,(294,1)if state&8 else None)
   if not state&8:self.assertEqual(reached,recover)
   self.assertEqual(bytes(v.state),before)
 def test_unknown_sources_conflicts_enemy_overrides_rejected(self):
  for cid in(1944,852,1412,2630):
   def read(n):
    value=self.d.read(n)
    return bytes((value[0]^1,))+value[1:]if n==cid else value
   with self.assertRaises(a.AssaultError):a.prepare_assault_preparation(read,input_root=INPUT,dialogue_root=DIALOGUE)
  with self.assertRaises(a.AssaultError):a.prepare_assault_preparation(self.d.read,input_root=INPUT,dialogue_root=DIALOGUE,replacements={852:b'unknown'})
  with self.assertRaises(a.AssaultError):a.prepare_assault_preparation(self.d.read,input_root=INPUT,dialogue_root=DIALOGUE,replacements={2630:b'unknown'})
 def test_original294_incoming_roster_override_rejected(self):
  source=self.d.read(1194);p=parse_field(source);e=AtelScript(p.parts[5].data)
  e=a.room._patch(e,0x36,bytes.fromhex('FE1800'),bytes.fromhex('FE1802'))
  parts=[q.data for q in p.parts];parts[5]=e.to_bytes()
  changed=a.room._rebuild(source,parts,(5,))
  with self.assertRaisesRegex(a.AssaultError,'Original294'):
   a.prepare_assault_preparation(self.d.read,input_root=INPUT,dialogue_root=DIALOGUE,replacements={1194:changed})
 def test_legitimate_composed618_is_retained(self):
  from modules.definitive.refuge_response import prepare_refuge_response
  composed,_=prepare_refuge_response(self.d.read)
  source=composed[1842];self.assertNotEqual(source,self.d.read(1842))
  after,_=a.prepare_assault_preparation(self.d.read,input_root=INPUT,dialogue_root=DIALOGUE,replacements={1194:self.d.read(1194),1842:source})
  self.assertEqual(after[1842],source)
  for cid,value in self.output.items():self.assertEqual(after[cid],value)
 def test_each_original618_assault_span_override_rejected(self):
  source=self.d.read(1842);p=parse_field(source);old=AtelScript(p.parts[5].data)
  for start,end in a.ASSAULT_618_SPANS:
   with self.subTest(span=(start,end)):
    e=a.room._patch(old,start,old.bytecode[start:start+1],bytes((old.bytecode[start]^1,)))
    parts=[q.data for q in p.parts];parts[5]=e.to_bytes()
    changed=a.room._rebuild(source,parts,(5,))
    with self.assertRaisesRegex(a.AssaultError,'Original618'):
     a.prepare_assault_preparation(self.d.read,input_root=INPUT,dialogue_root=DIALOGUE,replacements={1842:changed})
 def test_each_original618_assault_entry_override_and_bad_format_rejected(self):
  source=self.d.read(1842);p=parse_field(source)
  for actor,slot in a.ASSAULT_618_ENTRIES:
   with self.subTest(actor=actor,slot=slot):
    e=AtelScript(p.parts[5].data);e.set_script_pointer(actor,slot,e.get_script_pointer(actor,slot)+1)
    parts=[q.data for q in p.parts];parts[5]=e.to_bytes()
    changed=a.room._rebuild(source,parts,(5,))
    with self.assertRaisesRegex(a.AssaultError,'Original618'):
     a.prepare_assault_preparation(self.d.read,input_root=INPUT,dialogue_root=DIALOGUE,replacements={1842:changed})
  with self.assertRaisesRegex(a.AssaultError,'Original618'):
   a.prepare_assault_preparation(self.d.read,input_root=INPUT,dialogue_root=DIALOGUE,replacements={1842:b'unknown'})


 def test_authored_console_pose_and_hotspot_are_the_only_prop_operands_changed(self):
  h=self.rooms[123].header
  self.assertEqual(struct.unpack_from('<HhhhhhhH',h,0x190+78*16),(0x10,0,-1024,0,0,0,-900,53))
  c=self.scripts[123];pc=c.get_script_pointer(a.CARGO,0)
  self.assertEqual(c.bytecode[pc:pc+len(a.hotspot(0,-900,70))],a.hotspot(0,-900,70))
  self.assertEqual(self.records[123]['props']['loading_console_position'],[0,0,-900])
  self.assertEqual(self.records[123]['props']['loading_console_yaw'],-1024)
 def test_magazine_camera4_changes_no_other_entry_or_menu_director_operand(self):
  for parameter in range(4):
   self.assertEqual(md._read_field_entry(self.rooms[124].parts[5].data,parameter),md.FieldEntryAddition(330,600,0,4,2))
  self.assertEqual(a.director(0,self.records[124]['blocks'],False),
   (bytes.fromhex('33fe54f101800080008000801e80261e80fe53260180011300'),19))
 def test_actual_native_target_predicate_and_enemy_group_ordinal_capacity(self):
  from modules.definitive.cpu_audit import Machine
  from shared.tools.xgdisc import directory_file_fat_index
  for disc in(1,2):
   d=RetailDisc(ROOT/f'Xenogears (Disc {disc}).bin',disc)
   raw=d.read(38);battle=decompress_lzss(raw+bytes(64),int.from_bytes(raw[:4],'little')).data
   dirs=d.image.read_directories();bias=5 if disc==2 else 0
   loader=d.read(directory_file_fat_index(dirs[12].first_file,4)+bias)
   arena=d.read(2822);data=0x80150000;visual=0x800C3EB4
   self.assertEqual(battle[0x8008408C-0x8006FAF0:0x80084098-0x8006FAF0],bytes.fromhex('40014290000000001A004014'))
   def machine(positions):
    m=Machine(battle,0x8006FAF0);m.write(0x801E4000,loader);m.write(data,arena[4:])
    m.write(0x800D3364,struct.pack('<I',data));m.write(0x800D301C,bytes(128))
    for slot in range(11):
     m.write(visual+slot*28,bytes((slot if slot<2 else 0,0,127,0,0)))
    for slot,pos in zip((3,4,5),positions):
     m.write(visual+slot*28,bytes((pos,0,2,0,0)))
     m.write(0x800D2DCC+slot,b'\x01')
    return m
   m=machine((0,1,0));m.run(0x801E44F8,0x801E4630,max_instructions=3000)
   self.assertEqual([m.read(visual+s*28+1,1)[0]for s in(3,4,5)],[0,0,1])
   m.run(0x801E4728,0x801E484C,max_instructions=3000)
   self.assertEqual([struct.unpack('<2h',m.read(visual+s*28+10,4))for s in(3,4,5)],[(700,860),(1220,420),(540,700)])
   for positions in((0,1,0),(0,1,2),(0,1,3)):
    for actor in(0,1):
     for target in(3,4,5):
      m=machine(positions);m.reg('a0',actor);m.reg('a1',target);m.reg('ra',0x801FF100)
      before=m.read(0x80000000,0x200000);m.run(0x80083FF4,0x801FF100,max_instructions=200)
      self.assertEqual(m.reg('v0'),int(positions[target-3]<2))
      self.assertEqual(m.read(0x80000000,0x200000),before)


 def test_local_console_surface_is_guarded_and_shared_historical_helper_stays_exact(self):
  from modules.mass_driver.tools.xgcloning_warheads import build_archive_terminal_model,ARCHIVE_TERMINAL_MODEL_SHA256
  old=build_archive_terminal_model();new=a._loading_console_model()
  self.assertEqual(hashlib.sha256(old).hexdigest(),ARCHIVE_TERMINAL_MODEL_SHA256)
  self.assertEqual(len(old),1604);self.assertEqual(len(new),4460)
  self.assertEqual(hashlib.sha256(new).hexdigest(),'30b4665b6143f5a94117c2be9f00456c3d043a3db4ea05b5e02877802fb924ff')
  models=[self.rooms[123].parts[2].data[x:y]for x,y in _model_spans(self.rooms[123].parts[2].data)]
  self.assertEqual(models[53],new);self.assertNotEqual(models[53],old)
 def test_console_hood_shared_edges_coverage_bounds_and_unaffected_parts(self):
  from collections import Counter
  from modules.mass_driver.tools.xgcloning_warheads import _archive_terminal_geometry
  vertices,triangles,rectangles=a._loading_console_geometry();ov,ot=_archive_terminal_geometry()
  self.assertEqual(vertices[:68],ov);self.assertEqual((len(vertices),len(triangles)),(164,256))
  retained=[t for i,t in enumerate(ot)if i not in {36,37,*range(40,58)}]
  self.assertEqual(list(triangles[:62]),retained)
  hood=triangles[36:38]+triangles[62:]
  edges=Counter(tuple(sorted((v,w)))for t in hood for v,w in zip(t.indices[:3],t.indices[1:3]+t.indices[:1]))
  self.assertEqual(set(edges.values()),{2});self.assertEqual(len(edges),294)
  self.assertEqual(sum((b-a0)*(d-c)for a0,b,c,d,_ in rectangles),10400)
  for i,rect in enumerate(rectangles):
   for other in rectangles[i+1:]:
    self.assertTrue(min(rect[1],other[1])<=max(rect[0],other[0])or min(rect[3],other[3])<=max(rect[2],other[2]))
  self.assertEqual([min(v[i]for v in vertices)for i in range(3)],[min(v[i]for v in ov)for i in range(3)])
  self.assertEqual([max(v[i]for v in vertices)for i in range(3)],[max(v[i]for v in ov)for i in range(3)])
 def test_actual_native_console_256_packet_constructor_and_full16bit_indices(self):
  from modules.definitive.cpu_audit import Machine
  for disc in(1,2):
   d=RetailDisc(ROOT/f'Xenogears (Disc {disc}).bin',disc);exe=d.read(22);model=bytearray(a._loading_console_model())
   base,buffer=0x80120000,0x80140000
   for off in(8,12,16,20):struct.pack_into('<I',model,0x10+off,struct.unpack_from('<I',model,0x10+off)[0]+base)
   m=Machine(exe[0x800:],0x80010000);m.write(base,model);m.write(buffer-16,bytes([0xA5])*(10240+32))
   m.reg('a0',base+0x10);m.reg('a1',buffer);m.reg('a2',0);m.reg('sp',0x801FF000);m.reg('ra',0x801FF100)
   m.run(0x8002C8CC,0x801FF100,max_instructions=30000)
   self.assertEqual(struct.unpack('<I',m.read(0x80059424,4))[0],buffer+5120)
   vertices,triangles,_=a._loading_console_geometry()
   for i,t in enumerate(triangles):
    self.assertEqual(m.read(buffer+i*20,20),bytes([0xA5])*3+b'\x04'+bytes((*t.colour,0x20))+bytes([0xA5])*12)
   self.assertEqual(m.read(buffer-16,16),bytes([0xA5])*16);self.assertEqual(m.read(buffer+5120,16),bytes([0xA5])*16)
   m.reg('a0',buffer+5120);m.reg('a1',buffer);m.reg('a2',5120);m.reg('ra',0x801FF100)
   m.run(0x8003F968,0x801FF100,max_instructions=100000)
   self.assertEqual(m.read(buffer,5120),m.read(buffer+5120,5120));self.assertEqual(m.read(buffer+10240,16),bytes([0xA5])*16)
   m.reg('s0',base+0x10);m.run(0x8002CB7C,0x80031BDC,max_instructions=8);self.assertEqual(m.reg('a0'),10240)
   for index in(0,67,68,127,128,162,163):
    m.write(0x80110000,struct.pack('<4H',index,index,index,0));m.reg('a0',0x80110000);m.reg('s0',base+0x48);m.reg('t7',2)
    for start,end in((0x8002E4E8,0x8002E500),(0x8002E508,0x8002E514),(0x8002E51C,0x8002E524)):
     m.run(start,end);self.assertEqual(m.reg('t0'),base+0x48+index*8)

if __name__=='__main__':unittest.main(verbosity=2)
