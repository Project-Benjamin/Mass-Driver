"""Playable rocket recovery before the original coalition briefing.

Only native669's final handoff changes;294/618 retain the original plan,
movies and Gear upgrades. Source qualification is separate from native QA.
"""
from pathlib import Path
import hashlib,json,struct
from modules.definitive import nisan_campaign as room,mutation_campaign,nortune_campaign,mass_driver_campaign
from modules.mass_driver import build as md
from modules.mass_driver.tools.xgmissiles import _one_missile,_model_spans,PLATFORM_FLOOR_Y
from modules.mass_driver.tools.xgcloning_warheads import _build_f3_model,_rebuild_model_archive,build_archive_terminal_model,Triangle,_archive_terminal_geometry,ARCHIVE_TERMINAL_EDGE,ARCHIVE_TERMINAL_SCREEN_COLOUR,ARCHIVE_TERMINAL_SCREEN_DARK,ARCHIVE_TERMINAL_STATUS
from modules.soylent_system.build import _campaign_dialogue_layout_issues
from shared.tools.atel_primitives import set_var_bit
from shared.tools.xgfield import parse_field,build_field_preserving,FieldFormatError
from shared.tools.xgscript import AtelScript,ScriptFormatError
from shared.tools.xgdialog import DialogueBlockSpec,encode_dialogue,parse_dialogue
from shared.tools.xgencounter import EncounterTable

CONTRACT=Path(__file__).with_name('content')/'assault_preparation.json'
FIELDS=(123,124);STATE=0x03C6
BRIEFED,PREPARED,CHECKED,SENT=range(4)
BART,CITAN,DIRECTOR=1,2,6
SOUTH,NORTH,CARGO,RECORD=10,13,26,7
OWNED=frozenset((852,853,854,855,1944))
# Original618/7 true path and every source-qualified child instruction.
# Other narrated episodes already compose1842 and must remain permitted.
ASSAULT_618_SPANS=((736,740),(3075,3320),(3831,3870),(8704,8710),(8726,8946),(9658,10681))
ASSAULT_618_ENTRIES=((0,0),(0,1),(1,0),(1,1),(30,4),(1,15),(9,5),(29,15),(30,5))
TEXT={
 'arrival_citan':'Citan\n"The large solid rockets\nstored here may be useful."<Close>',
 'arrival_bart':'Bart\n"Then let\'s bring them back."<Close>',
 'prepare':'Prepare the loading passage?\n    Yes\n    Not yet<Close>',
 'prepared':'LOADING PASSAGE\nReady.<Close>',
 'closed':'The loading passage\nis closed.<Close>',
 'controls':'Citan\n"The loading controls are\nbeside the rockets."<Close>',
 'stock':'RESERVE STOCK\nLarge solid rockets.<Close>',
 'stock_citan':'Citan\n"The rockets are in\nthe loading bay."<Close>',
 'stock_repeat':'Reserve stock checked.<Close>',
 'pending':'Bart\n"We still need to\ncheck the stock."<Close>',
 'ready':'Citan\n"Everything is ready."<Close>',
 'leave':'Send the rockets back?\n    Yes\n    Not yet<Close>',
 'depart_bart':'Bart\n"All right. Let\'s go."<Close>',
}
sha=lambda b:hashlib.sha256(b).hexdigest()
class AssaultError(ValueError):pass

def checked(data,pin,label):
 if len(data)!=pin['size']or sha(data)!=pin['sha256']:raise AssaultError(label+' preimage changed')

def guard_continuation(read,current):
 if 1194 in current and current[1194]!=read(1194):
  raise AssaultError('Original294 continuation override')
 if 1842 not in current:return
 try:
  original=AtelScript(parse_field(read(1842)).parts[5].data)
  composed=AtelScript(parse_field(current[1842]).parts[5].data)
 except (FieldFormatError,ScriptFormatError,IndexError)as exc:
  raise AssaultError('Original618 assault continuation format')from exc
 if composed.entity_count!=original.entity_count:
  raise AssaultError('Original618 assault entity table changed')
 if any(composed.get_script_pointer(e,s)!=original.get_script_pointer(e,s)for e,s in ASSAULT_618_ENTRIES):
  raise AssaultError('Original618 assault entry changed')
 if any(composed.bytecode[a:b]!=original.bytecode[a:b]for a,b in ASSAULT_618_SPANS):
  raise AssaultError('Original618 assault continuation changed')

def story(source):
 e=AtelScript(parse_field(source).parts[5].data)
 if(e.get_script_pointer(1,1)!=0x25 or e.bytecode[0x35:0x38]!=bytes.fromhex('090325')
    or e.bytecode[0x43:0x46]!=bytes.fromhex('090E25')or e.bytecode[0x55:0x5A]!=bytes.fromhex('9826810180')):
  raise AssaultError('Original669 completed-child boundary changed')
 r=md._RoutineBuilder(e.bytecode_size)
 r.jump_if_bit_clear(STATE,1<<SENT,'recover')
 r.emit(md._change_field(294,1)+b'\x5B')
 r.label('recover')
 r.emit(bytes.fromhex('C6FE19FFFE19FEFE19FDFE1803FE1AFE1809FE1AFE420080FE420180FE420280'))
 r.emit(md._change_field(123,0)+b'\x5B')
 wrapper=e.append_raw_routine(r.finish())
 e=room._patch(e,0x55,bytes.fromhex('9826810180'),md._jump(wrapper)+b'\x5B\x5B')
 parts=[p.data for p in parse_field(source).parts];parts[5]=e.to_bytes()
 return room._rebuild(source,parts,(5,)),dict(hook=0x55,wrapper=wrapper,temporary_party=[3,9],
  original_blocking_calls_preserved=True,return_field=[294,1],original294_owns_final_roster=True)

def text_part(data):
 old=parse_dialogue(data).blocks;ids={key:len(old)+i for i,key in enumerate(TEXT)}
 data=encode_dialogue([DialogueBlockSpec(b.block_id,b.width,b.height,b.text)for b in old]
   +[DialogueBlockSpec(ids[k],58,5,v)for k,v in TEXT.items()])
 after=parse_dialogue(data).blocks
 if [b.payload for b in after[:len(old)]]!=[b.payload for b in old]:raise AssaultError('Stored text changed')
 if any(_campaign_dialogue_layout_issues(b)for b in after[len(old):]):raise AssaultError('Dialogue layout')
 return data,ids

def begin(r):r.emit(b'\x33\xFE\x54')
def finish(r):r.emit(b'\xFE\x53\x00')

def director(pc,blocks,first):
 r=md._RoutineBuilder(pc);begin(r)
 r.emit(bytes.fromhex('F101800080008000801E80')+md._wait(30))
 if first:
  r.jump_if_bit_clear(STATE,1<<BRIEFED,'brief');r.jump('finish');r.label('brief')
  room._window(r,blocks['arrival_citan'],CITAN);room._window(r,blocks['arrival_bart'],BART)
  r.emit(set_var_bit(STATE,BRIEFED))
 r.label('finish');r.emit(b'\xFE\x53');idle=r.pc
 r.label('idle');r.emit(md._wait());r.jump('idle')
 return r.finish(),idle

def cargo(pc,blocks):
 r=md._RoutineBuilder(pc);begin(r)
 r.jump_if_bit_clear(STATE,1<<PREPARED,'prepare');r.jump('ready');r.label('prepare')
 mutation_campaign._choice(r,blocks['prepare']);r.jump_if_not_equal(0x14,1,'finish')
 r.emit(set_var_bit(STATE,PREPARED)+bytes.fromhex('746780'))
 r.label('ready');room._window(r,blocks['prepared'])
 r.label('finish');finish(r);return r.finish()

def record(pc,blocks):
 r=md._RoutineBuilder(pc);begin(r)
 r.jump_if_bit_clear(STATE,1<<CHECKED,'read')
 room._window(r,blocks['stock_repeat']);r.jump('finish');r.label('read')
 room._window(r,blocks['stock']);room._window(r,blocks['stock_citan'],CITAN)
 r.emit(set_var_bit(STATE,CHECKED))
 r.label('finish');finish(r);return r.finish()

def north(pc,blocks):
 r=md._RoutineBuilder(pc);begin(r)
 r.jump_if_bit_clear(STATE,1<<PREPARED,'closed')
 # Original260/384 north-door children are motion-only exact seven-byte
 # routines. No old mission controller, Guardian, Gear or MD state is called.
 r.emit(bytes.fromhex('746780070E24070F24')+md._wait(84)+md._change_field(124,0)+b'\x5B')
 r.label('closed');room._window(r,blocks['closed']);room._window(r,blocks['controls'],CITAN)
 finish(r);return r.finish()

def south(pc,blocks):
 r=md._RoutineBuilder(pc);begin(r)
 for bit in(PREPARED,CHECKED):r.jump_if_bit_clear(STATE,1<<bit,'pending')
 room._window(r,blocks['ready'],CITAN);mutation_campaign._choice(r,blocks['leave'])
 r.jump_if_not_equal(0x14,1,'finish')
 room._window(r,blocks['depart_bart'],BART);r.emit(set_var_bit(STATE,SENT))
 r.emit(bytes.fromhex('F10180FF80FF80FF803C80')+md._wait(60)+md._change_field(294,1)+b'\x5B')
 r.label('pending');room._window(r,blocks['pending'],BART)
 r.label('finish');finish(r);return r.finish()

def back(pc):
 r=md._RoutineBuilder(pc);begin(r)
 r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS,r.pc)+md._wait()+md._change_field(123,1)+b'\x5B')
 return r.finish()

def hotspot(x,z,radius=70):
 return bytes.fromhex('BCF8000020F8030400')+b'\x18'+bytes((radius,radius,100,0))+b'\x19'+struct.pack('<hh',x,z)+b'\xC0\x00'

def _console_front_colour(y,z,body):
 colour=body
 if -188<y<-118 and -43<z<43:colour=ARCHIVE_TERMINAL_EDGE
 if -177<y<-129 and -34<z<34:colour=ARCHIVE_TERMINAL_SCREEN_COLOUR
 if -128<y<-121 and -34<z<20:colour=ARCHIVE_TERMINAL_SCREEN_DARK
 if((-147<y<-139)or(-159<y<-151))and 38<z<43:colour=ARCHIVE_TERMINAL_STATUS
 return colour

def _loading_console_geometry():
 # The deterministic old helper remains the complete source guard and is
 # untouched. Only this chapter's final model entry receives the repair.
 build_archive_terminal_model()
 vertices,original=_archive_terminal_geometry();vertices=list(vertices)
 assert len(vertices)==68 and len(original)==82
 assert original[50].colour==ARCHIVE_TERMINAL_SCREEN_COLOUR
 removed={36,37,*range(40,58)}
 triangles=[t for i,t in enumerate(original)if i not in removed]
 body=original[36].colour
 ys=(-202,-188,-177,-159,-151,-147,-139,-129,-128,-121,-118,-102)
 zs=(-52,-43,-34,20,34,38,43,52)
 def x_at(y):return round(-34+(y+102)*24/100)
 grid={}
 for y in ys:
  for z in zs:
   grid[y,z]=len(vertices);vertices.append((x_at(y),y,z,0))
 grid.update({(ys[0],zs[0]):24,(ys[-1],zs[0]):26,(ys[0],zs[-1]):28,(ys[-1],zs[-1]):30})
 rectangles=[]
 for y0,y1 in zip(ys,ys[1:]):
  for z0,z1 in zip(zs,zs[1:]):
   colour=_console_front_colour((y0+y1)/2,(z0+z1)/2,body)
   rectangles.append((y0,y1,z0,z1,colour))
   a,b,c,d=(grid[y0,z0],grid[y1,z0],grid[y0,z1],grid[y1,z1])
   # Shared grid indices avoid rounded-slope T-junctions. Match the real
   # hood-front36/37 winding; native F3 accepts positive NCLIP.
   triangles.extend((Triangle((a,b,c,0),colour),Triangle((c,b,d,0),colour)))
 # Stitch each rounded outer edge to an existing back corner. No extra
 # points are inserted into the unchanged back face. All hood edges share
 # exact vertex indices; the integer front profile has no T-junction seam.
 for z,anchor,last,colour,reverse in((zs[0],25,27,original[44].colour,True),
                                    (zs[-1],29,31,original[46].colour,False)):
  boundary=[grid[y,z]for y in ys]+[last]
  for a,b in zip(boundary,boundary[1:]):
   indices=(anchor,b,a,0)if reverse else(anchor,a,b,0)
   triangles.append(Triangle(indices,colour))
 for y,anchor,last,colour,reverse in((ys[0],25,29,original[40].colour,False),
                                    (ys[-1],27,31,original[42].colour,True)):
  boundary=[grid[y,z]for z in zs]+[last]
  for a,b in zip(boundary,boundary[1:]):
   indices=(anchor,b,a,0)if reverse else(anchor,a,b,0)
   triangles.append(Triangle(indices,colour))
 assert sum((b-a)*(d-c)for a,b,c,d,_ in rectangles)==100*104
 return tuple(vertices),tuple(triangles),tuple(tuple(v)for v in rectangles)

def _loading_console_model():
 vertices,triangles,_=_loading_console_geometry()
 model=_build_f3_model(vertices,triangles)
 if len(model)!=4460 or sha(model)!='30b4665b6143f5a94117c2be9f00456c3d043a3db4ea05b5e02877802fb924ff':
  raise AssaultError('Loading console surface changed')
 return model


def rockets(source,parts):
 p=parse_field(source);head=bytearray(p.header)
 count=struct.unpack_from('<H',head,0x18C)[0]
 if len(head)!=0x190+count*16:raise AssaultError('Static node inventory changed')
 spans=_model_spans(parts[2]);entries=[parts[2][a:b]for a,b in spans]
 old_count=len(entries);g=_one_missile(0,0)
 # Existing chapter rocket geometry is visibly separate from the magazine's
 # unchanged warhead props. Rotate the complete finned body into a loading
 # position; no new textures, modern rendering or technical specifications.
 vertices=tuple((x*2,z*2,(PLATFORM_FLOOR_Y-y)*2,0)for x,y,z,_ in g.vertices)
 model=_build_f3_model(vertices,g.triangles)
 entries.append(model);parts[2]=_rebuild_model_archive(parts[2],entries)
 terminal=_loading_console_model();entries.append(terminal)
 parts[2]=_rebuild_model_archive(parts[2],entries)
 for x in(-470,470):head.extend(struct.pack('<HhhhhhhH',0x10,0,0,0,x,-164,-1600,old_count))
 head.extend(struct.pack('<HhhhhhhH',0x10,0,-1024,0,0,0,-900,old_count+1))
 struct.pack_into('<H',head,0x18C,count+3)
 if [parts[2][a:b]for a,b in _model_spans(parts[2])][:-2]!=entries[:-2]:raise AssaultError('Original hall model changed')
 return bytes(head),dict(new_model=old_count,rocket_nodes=[count,count+1],
  model_sha256=sha(model),centres=[[-470,-164,-1600],[470,-164,-1600]],
  loading_console_model=old_count+1,loading_console_node=count+2,
  loading_console_position=[0,0,-900],loading_console_yaw=-1024,loading_console_sha256=sha(terminal),
  native_render_collision_camera='PENDING')

def clone(source,field,formation):
 p=parse_field(source);parts=[v.data for v in p.parts];old=AtelScript(parts[5]);e=AtelScript(parts[5])
 room._reset_scripts(e);first=field==123
 parts[7],blocks=text_part(parts[7])
 # No new party load or FE42 on room/battle/menu re-entry; native positions,
 # HP/fuel, equipment and ordinary battle return context stay with the engine.
 timer=bytes.fromhex('F784830180')if first else nortune_campaign.NO_ENCOUNTERS
 e.append_and_repoint(0,0,bytes.fromhex('BC2AFE4FFE9901753880')+timer+b'\x00')
 for actor,char in((BART,3),(CITAN,9)):
  e.append_and_repoint(actor,0,b'\x16'+md._immediate(char)+b'\xFE\x0D'+md._immediate(char)+b'\x00')
  e.append_and_repoint(actor,1,b'\xA7\x00')
 e.append_and_repoint(DIRECTOR,0,b'\xBC\x00')
 director_bytes,idle=director(e.bytecode_size,blocks,first)
 e.append_and_repoint(DIRECTOR,1,director_bytes)
 header=p.header;prop=None
 if first:
  # Exact lower-floor arrival0 retained; north reciprocal arrival1 authored.
  before=md._read_field_entry(e.to_bytes(),1)
  e=nortune_campaign._arrival(e,1,before,md.FieldEntryAddition(20,2600,0,0,4))
  e.append_and_repoint(CARGO,0,hotspot(0,-900,70))
  e.append_and_repoint(CARGO,2,cargo(e.bytecode_size,blocks))
  for actor in(SOUTH,NORTH,11,12,14,15):room._retain(e,old,actor,0)
  for actor,raw in((11,'4E90000000C000'),(12,'4E70FF0000C000'),(14,'4EBAFF0000C000'),(15,'4E90000000C000')):
   pc=old.get_script_pointer(actor,4)
   if old.bytecode[pc:pc+7]!=bytes.fromhex(raw):raise AssaultError('Native door child changed')
   e.append_and_repoint(actor,4,bytes.fromhex(raw))
  e.append_and_repoint(SOUTH,2,south(e.bytecode_size,blocks))
  e.append_and_repoint(NORTH,2,north(e.bytecode_size,blocks))
  parts[6]=EncounterTable(formation+bytes(480)+bytes((1,))+bytes(15)).to_bytes()
  header,prop=rockets(source,parts)
 else:
  # Existing visible Zeboim station at(500,0), controller7, remains the record
  # fixture. Its image/model/warhead nodes stay exact; only its action changes.
  room._retain(e,old,RECORD,0)
  e.append_and_repoint(RECORD,2,record(e.bytecode_size,blocks))
  e.append_and_repoint(SOUTH,0,hotspot(330,800,100))
  e.append_and_repoint(SOUTH,2,back(e.bytecode_size))
  for parameter in range(4):
   before=md._read_field_entry(e.to_bytes(),parameter)
   e=nortune_campaign._arrival(e,parameter,before,md.FieldEntryAddition(330,600,0,4,2))
  parts[6]=bytes(528)
 parts[5]=e.to_bytes()
 changed=(2,5,6,7)if first else(5,6,7)
 result=build_field_preserving(source,parts,changed,compact_changed=True,replacement_header=header)
 if [q.data for q in parse_field(result).parts]!=parts:raise AssaultError('Room roundtrip failed')
 return result,dict(field=field,blocks=blocks,director_idle=idle,changed_components=list(changed),
  retained_old_actors=([10,11,12,13,14,15]if first else[7]),props=prop,
  Save=False,native_status='PENDING',random_battle=first)

def prepare_assault_preparation(read,*,input_root,dialogue_root,replacements=None):
 contract=json.loads(CONTRACT.read_text());current=dict(replacements or{})
 if(contract['format']!='xenogears-assault-preparation-contract-v1'or contract['fields']!=[123,124]
   or contract['persistent_word']!={'operand':'0x03C6','odd_alias':'0x03C7','mask':'0x000F'}
   or set(contract['owned_resources'])!=OWNED
   or contract['allocation_receipt']!='shared/resources.json#independent_campaign_profiles.campaign.assault_preparation'
   or {p['field']for p in contract['canonical_pair']}!={384,377}
   or {p['resource']for p in contract['retail_pins']}!={36,492,852,853,854,855,1194,1412,1842,1944,2062,2063,2630,2631,2821,2822}):
  raise AssaultError('Assault ownership contract changed')
 if input_root is None or dialogue_root is None or not Path(input_root).is_dir()or not Path(dialogue_root).is_dir():raise AssaultError('Explicit Mass Driver input/dialogue roots required')
 if current.keys()&OWNED:raise AssaultError('Owned resource overlap')
 for pin in contract['retail_pins']:checked(read(pin['resource']),pin,'Retail '+str(pin['resource']))
 guard_continuation(read,current)
 for cid in(2630,2631,2821,2822):
  if cid in current and current[cid]!=read(cid):raise AssaultError('Native enemy or arena override')
 records={p['field']:p for p in json.loads(mass_driver_campaign.CONTRACT.read_text())['fields']}
 sources={};graphics={}
 for pin in contract['canonical_pair']:
  f=pin['field'];spec=next(s for s in md.CLONES if s.target_field==f)
  prepared=md._prepare_clone(spec,Path(input_root),Path(dialogue_root))
  bundle,_=mass_driver_campaign._patch_clone(prepared,records[f])
  if sha(bundle)!=pin['bundle_sha256']or sha(prepared.graphics)!=pin['graphics_sha256']:raise AssaultError('Canonical Mass Driver donor changed')
  sources[f]=bundle;graphics[f]=prepared.graphics
 formation=bytes.fromhex(contract['formation']['raw'])
 if len(formation)!=32 or formation[0:4]!=bytes.fromhex('06401700'):raise AssaultError('Bounded formation changed')
 original=EncounterTable(parse_field(read(1412)).parts[6].data).formation(4)
 expected=bytearray(original);expected[1]=0x40;expected[2]=0x17;expected[0x1A]=0
 if original!=bytes.fromhex(contract['formation']['original_raw'])or formation!=bytes(expected):
  raise AssaultError('Original late formation enemy/layout data changed')
 current[1944],event=story(read(1944));rooms=[]
 for f,donor in((123,384),(124,377)):
  current[606+2*f],audit=clone(sources[donor],f,formation);current[607+2*f]=graphics[donor];rooms.append(audit)
 return current,dict(format='xenogears-assault-preparation-audit-v1',owned_resources=sorted(OWNED),allocated_resources=[],allocated_words=[STATE],
  source_status='qualified_native_pending',runtime_status='untested',story=event,rooms=rooms,
  unchanged_protected_resources=[1194,1842,2062,2063],enemy_stats_AI_rewards_changed=False)
