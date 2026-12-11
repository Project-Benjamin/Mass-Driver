"""A brief playable Nisan evacuation before the original Ramsus scene.

Checked native assets and the original Elly-only roster supply the street.
This authored episode preserves the native confrontation and cleanup. Source
and CPU qualification do not constitute native scene or save acceptance.
"""
from __future__ import annotations
from collections.abc import Callable, Mapping
import hashlib,json,math,struct
from pathlib import Path
from modules.definitive import mass_driver_campaign,nisan_campaign as room,mutation_campaign,nortune_campaign
from modules.definitive.build import RetailDisc
from modules.mass_driver import build as md
from modules.soylent_system.build import _campaign_dialogue_layout_issues
from shared.tools.atel_primitives import set_var_bit,clear_var_bit
from shared.tools.xgatel import AtelScript as AuditScript,load_native_metadata,reachable_instructions,variable_operands
from shared.tools.xgdialog import DialogueBlockSpec,encode_dialogue,parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript

CONTRACT=Path(__file__).with_name("content") / "nisan_evacuation.json"
STATE=0x03CA
INTRO,RESIDENT_A,RESIDENT_B,DEPARTED,CONFRONTED,ARRIVED=range(6)
STORY_RESOURCE=1840
OWNED_RESOURCES=frozenset({844,845,STORY_RESOURCE})
ARRIVAL=md.FieldEntryAddition(0,812,0,4,7)
ELLY,A,B,GUIDE=3,22,23,24
POINTS={'arrival':(0,812),'residentA':(-174,1577),'residentA_approach':(-114,1577),
        'residentB':(174,1439),'residentB_approach':(114,1439),
        'guide':(0,2002),'guide_approach':(0,1910)}
# Stop on the open road. The old second leg blocked in native collision and
# held FE54 forever; a zero-distance replacement would still be a blocking walk.
WALKS={A:[(-174,1700)],B:[(174,1700)]}
TEXT={
 'arrival':'Elly\n"Hurry! This way!"<Close>',
 'residentA':'The cathedral...\nWhich way?<Close>',
 'ellyA':'Elly\n"Follow this road.\nStay with the others."<Close>',
 'residentB':"I don't know where\nto go!<Close>",
 'ellyB':'Elly\n"Go to the cathedral.\nI\'ll follow you."<Close>',
 'pending':'Elly\n"There are still people\nout here."<Close>',
 'guide':'The others are inside.<Close>',
 'leave':'Elly\n"Go on. I\'ll be right\nbehind you."<Close>',
}

class EvacuationError(ValueError):pass
def _sha(data):return hashlib.sha256(data).hexdigest()
def _checked(data,record,label):
 if len(data)!=record['size']or _sha(data)!=record['sha256']:raise EvacuationError(label+' preimage changed')

def _prior_variants(original):
 return {'retail':original,'mass_driver':mass_driver_campaign._patch_story(original)[0]}

def _story(original,current,contract):
 variants=_prior_variants(original)
 if set(variants)!={v['kind']for v in contract['allowed_prior_variants']}:raise EvacuationError('Prior variants changed')
 for p in contract['allowed_prior_variants']:_checked(variants[p['kind']],p,'Prior '+p['kind'])
 kind=next((k for k,v in variants.items()if v==current),None)
 if kind is None:raise EvacuationError('Unknown earlier field617 composition')
 parts=[p.data for p in parse_field(current).parts];editor=AtelScript(parts[5]);code=editor.bytecode
 for pin in contract['slices']:
  _checked(code[pin['start']:pin['end']],pin,pin['name'])
 if editor.get_script_pointer(0,0)!=0x39 or editor.get_script_pointer(31,12)!=0x182E:raise EvacuationError('Native director entries changed')
 # BC still runs on every load. Only a strict active normal617/3 reentry
 # skips79/7A/FEA4. First and all unrelated native loads keep the full heal.
 r=md._RoutineBuilder(editor.bytecode_size);r.emit(b'\xBC')
 r.jump_if_not_equal(2,3,'native_heal')
 r.jump_if_bit_clear(STATE,1<<INTRO,'native_heal')
 r.jump_if_bit_clear(STATE,1<<CONFRONTED,'active')
 r.label('native_heal');r.emit(md._jump(0x3A))
 r.label('active');r.emit(md._jump(0x3E))
 init=editor.append_and_repoint(0,0,r.finish())
 # Native09 at0890 remains the owner of this child. A STOP completes its
 # call before caller0893 may load a new field. Other/debug contexts stay retail.
 r=md._RoutineBuilder(editor.bytecode_size)
 r.jump_if_not_equal(2,3,'retail')
 r.jump_if_bit_clear(STATE,1<<CONFRONTED,'unfinished')
 r.label('retail');r.emit(md._jump(0x182E))
 r.label('unfinished');r.jump_if_bit_clear(STATE,1<<INTRO,'first')
 for bit in (RESIDENT_A,RESIDENT_B,DEPARTED):r.jump_if_bit_clear(STATE,1<<bit,'pending')
 # Reconstruct the checked original presentation, omitting only the three
 # already-finished narration+WAIT pairs. All native callbacks/timing survive.
 presentation=code[0x182E:0x1842]+code[0x1847:0x187E]+code[0x1883:0x18B4]
 r.emit(presentation+md._jump(0x18B9))
 r.label('pending');r.emit(b'\x00')
 r.label('first');r.emit(code[0x182E:0x18B9]+b'\x00')
 child=editor.append_and_repoint(31,12,r.finish())
 r=md._RoutineBuilder(editor.bytecode_size)
 r.jump_if_not_equal(2,3,'cleanup')
 r.jump_if_bit_clear(STATE,1<<CONFRONTED,'unfinished')
 r.jump('cleanup')
 r.label('unfinished');r.jump_if_bit_clear(STATE,1<<INTRO,'first')
 for bit in (RESIDENT_A,RESIDENT_B,DEPARTED):r.jump_if_bit_clear(STATE,1<<bit,'street')
 # This branch is reachable after the native tail has genuinely STOPped;
 # no branch grants a battle victory or invents an original story outcome.
 r.emit(set_var_bit(STATE,CONFRONTED));r.jump('cleanup')
 r.label('first')
 for bit in (RESIDENT_A,RESIDENT_B,DEPARTED,ARRIVED):r.emit(clear_var_bit(STATE,bit))
 r.emit(set_var_bit(STATE,INTRO))
 r.label('street');r.emit(md._change_field(119,0)+b'\x5B')
 r.label('cleanup');r.emit(code[0x893:0x89E]+md._jump(0x89E))
 gate=editor.append_raw_routine(r.finish())
 editor=room._patch(editor,0x893,code[0x893:0x896],md._jump(gate))
 parts[5]=editor.to_bytes()
 return room._rebuild(current,parts,(5,)),{'prior_variant':kind,'init_pc':init,'child_pc':child,'caller_gate_pc':gate,
  'hook_pc':0x893,'blocking_call_retained':'091f2c','original_tail':[0x18B9,0x1B15],
  'original_cleanup':[0x893,0x8C6],'original_entries0_to7_unchanged':True,
  'initial_heal_retained_active_reentry_only_skips_heal':True,'native_final_roster':[0,9,1],
  'native_private_return':[273,12],'native_debug6176_original_child_retained':True}

def _append_text(data):
 old=parse_dialogue(data).blocks;ids={k:len(old)+i for i,k in enumerate(TEXT)}
 specs=[DialogueBlockSpec(b.block_id,b.width,b.height,b.text)for b in old]
 specs.extend(DialogueBlockSpec(ids[k],54,5,v)for k,v in TEXT.items());result=encode_dialogue(specs)
 blocks=parse_dialogue(result).blocks
 if [b.payload for b in blocks[:len(old)]]!=[b.payload for b in old]:raise EvacuationError('Original stored dialogue changed')
 if any(_campaign_dialogue_layout_issues(b)for b in blocks[len(old):]):raise EvacuationError('New dialogue exceeds native grid')
 return result,ids

def _routes(walkmesh):
 points=dict(POINTS)
 for actor,start in ((A,POINTS['residentA']),(B,POINTS['residentB'])):
  for segment,end in enumerate(WALKS[actor]):
   length=math.hypot(end[0]-start[0],end[1]-start[1]);steps=math.ceil(length/8)
   for n in range(steps+1):points[f'walk{actor}:{segment}:{n}']=(round(start[0]+(end[0]-start[0])*n/steps),round(start[1]+(end[1]-start[1])*n/steps))
   start=end
 return mutation_campaign._ordinary_routes(walkmesh,0,points)

def _director(pc,blocks):
 r=md._RoutineBuilder(pc);r.emit(b'\x33\xFE\x54')
 r.jump_if_bit_clear(STATE,1<<INTRO,'wrong_phase')
 r.jump_if_bit_clear(STATE,1<<CONFRONTED,'active');r.jump('wrong_phase')
 r.label('active');r.emit(bytes.fromhex('F101800080008000801E80')+md._wait(30))
 r.jump_if_bit_clear(STATE,1<<ARRIVED,'arrival');r.jump('release')
 r.label('arrival');room._window(r,blocks['arrival'],ELLY);r.emit(set_var_bit(STATE,ARRIVED))
 r.label('release');r.emit(b'\xFE\x53')
 # Slot1 restarts after STOP: remain waiting so its FE54 never relocks play.
 r.label('idle');r.emit(md._wait());r.jump('idle')
 r.label('wrong_phase');r.emit(md._change_field(617,3)+b'\x5B')
 return r.finish()

def _resident_init(pc,actor):
 bit=RESIDENT_A if actor==A else RESIDENT_B;bank=2 if actor==A else 3
 point=POINTS['residentA'if actor==A else'residentB']
 r=md._RoutineBuilder(pc);r.jump_if_bit_clear(STATE,1<<bit,'present')
 r.emit(room._npc_init(bank,*WALKS[actor][-1],0)[:-1]+b'\x2A\x00')
 r.label('present');r.emit(room._npc_init(bank,*point,0));return r.finish()

def _resident_action(pc,actor,blocks):
 bit=RESIDENT_A if actor==A else RESIDENT_B;key='A'if actor==A else'B'
 r=md._RoutineBuilder(pc);r.emit(b'\x33\xFE\x54')
 r.jump_if_bit_clear(STATE,1<<bit,'help');r.emit(b'\xFE\x53\x00')
 r.label('help');room._window(r,blocks['resident'+key],actor);room._window(r,blocks['elly'+key],ELLY)
 for x,z in WALKS[actor]:r.emit(b'\x4A'+struct.pack('<hh',x,z)+b'\xC0')
 r.emit(set_var_bit(STATE,bit)+b'\xFE\x53\x2A\x00')
 return r.finish()

def _departure(pc,blocks):
 r=md._RoutineBuilder(pc);r.emit(b'\x33\xFE\x54')
 r.jump_if_bit_clear(STATE,1<<INTRO,'invalid')
 for bit in (RESIDENT_A,RESIDENT_B):r.jump_if_bit_clear(STATE,1<<bit,'pending')
 # The guide remains present while reporting and receiving Elly's last line.
 r.emit(bytes.fromhex('FE0DFC80'))
 room._window(r,blocks['guide'],GUIDE);room._window(r,blocks['leave'],ELLY)
 r.emit(set_var_bit(STATE,DEPARTED)+bytes.fromhex('F10180FF80FF80FF801E80')+md._wait(30)+md._change_field(617,3)+b'\x5B')
 r.label('pending');room._window(r,blocks['pending'],ELLY);r.emit(b'\xFE\x53\x00')
 r.label('invalid');r.emit(md._change_field(617,3)+b'\x5B')
 return r.finish()

def _clone(source):
 parts=[p.data for p in parse_field(source).parts];original=AtelScript(parts[5]);editor=AtelScript(parts[5])
 old=md._read_field_entry(parts[5],0)
 if old!=md.FieldEntryAddition(574,-2173,1,0xFF,0):raise EvacuationError('Native93arrival0 changed')
 editor=room._patch(editor,1,md._pack_field_entry(old),md._pack_field_entry(ARRIVAL))
 routes=_routes(parts[1]);room._reset_scripts(editor)
 # Native screen/clear-color setup only: all old plot cameras/exits are inert.
 # Original617/3 selects cue39 at00DC. Carry that checked episode cue
 # explicitly through the authored street; no new musical choice is made.
 editor.append_and_repoint(0,0,original.bytecode[0x5C:0x70]+bytes.fromhex('753980FE4FFE9901')+nortune_campaign.NO_ENCOUNTERS+b'\x00')
 # Keep actual donor93 actor3 PC16/portrait and A7 update roots verbatim.
 # Original617 has already selected Elly alone and set her slot on foot.
 # No new FE18/FE42 or saved-record representation write is added here.
 room._retain(editor,original,ELLY,0)
 # Native update root0498 includes an obsolete Disc1 packed-plot guard.
 # Point directly to its ordinary A7/STOP arm04A1, preserving its two bytes.
 if original.bytecode[0x4A1:0x4A3]!=b'\xA7\x00':raise EvacuationError('Native Elly update arm changed')
 editor.set_script_pointer(ELLY,1,0x4A1)
 # Native93 actor1 is already a BC-only script actor with an update slot.
 # Retain BC00 at0082 instead of assuming a reset/hidden actor can direct.
 room._retain(editor,original,1,0)
 parts[7],blocks=_append_text(parts[7]);editor.append_and_repoint(1,1,_director(editor.bytecode_size,blocks))
 for actor in (A,B):
  editor.append_and_repoint(actor,0,_resident_init(editor.bytecode_size,actor))
  editor.append_and_repoint(actor,2,_resident_action(editor.bytecode_size,actor,blocks))
 editor.append_and_repoint(GUIDE,0,room._npc_init(3,*POINTS['guide'],4))
 editor.append_and_repoint(GUIDE,2,_departure(editor.bytecode_size,blocks))
 parts[5]=editor.to_bytes();basic,extended=load_native_metadata()
 decoded,warnings=reachable_instructions(AuditScript(parts[5]),basic,extended)
 if warnings:raise EvacuationError('Unknown reachable clone code '+str(warnings))
 globals_={v&~1 for i in decoded.values()for _,v in variable_operands(i)if v<0x400}
 if globals_-{STATE}:raise EvacuationError('Unexpected new globals '+str(globals_))
 return room._rebuild(source,parts,(5,7)),{'source_field':93,'field':119,'changed_components':[5,7],
  'active_script_actors':[0,1,ELLY,A,B,GUIDE],'blocks':blocks,'ordinary_floor':routes,
  'reachable_global_operands':sorted(globals_),'live_roster':[1],'save_disabled':True,
  'menu':'native Status/Items, no added Save or member selector','camera4_native_acceptance':'PENDING',
  'resident_independent_walks':WALKS,'native_talk_opcodes_no_record_imports':True}

def prepare_nisan_evacuation(read:Callable[[int],bytes],*,donor_disc:Path,replacements:Mapping[int,bytes]|None=None):
 contract=json.loads(CONTRACT.read_text());current=dict(replacements or {})
 if contract['format']!='xenogears-nisan-evacuation-contract-v1'or set(contract['owned_resources'])!=OWNED_RESOURCES:raise EvacuationError('Contract format changed')
 if contract.get('resident_walks')!={str(actor):[list(point)for point in route]for actor,route in WALKS.items()}:
  raise EvacuationError('Resident walking contract changed')
 if (contract.get('state',{}).get('word')!='03CA'
     or contract['state'].get('odd_alias')!='03CB'
     or {q['resource']for q in contract['target_resources']}!={844,845}
     or {q['resource']for q in contract['runtime_resources']}!={36,492}
     or contract['donor_bundle']['resource']!=792
     or contract['donor_graphics']['resource']!=793
     or contract['story']['source']['resource']!=STORY_RESOURCE):
  raise EvacuationError('Evacuation resource/state ownership changed')
 if current.keys()&(OWNED_RESOURCES-{STORY_RESOURCE}):raise EvacuationError('Target overlap')
 with Path(donor_disc).open('rb')as f:
  if hashlib.file_digest(f,'sha256').hexdigest()!=contract['donor_disc_sha256']:raise EvacuationError('Clean USA Disc1 required')
 donor=RetailDisc(Path(donor_disc),1)
 for record in contract['runtime_resources']:_checked(read(record['resource']),record,'Native field/portrait runtime')
 source,graphics=donor.read(792),donor.read(793)
 _checked(source,contract['donor_bundle'],'Donor93');_checked(graphics,contract['donor_graphics'],'Donor graphics93')
 for record in contract['target_resources']:_checked(read(record['resource']),record,'D2dummy')
 original=read(STORY_RESOURCE);_checked(original,contract['story']['source'],'Original617')
 current[844],clone=_clone(source);current[845]=graphics
 current[STORY_RESOURCE],story=_story(original,current.get(STORY_RESOURCE,original),contract['story'])
 return current,{'format':'xenogears-nisan-evacuation-audit-v1','owned_resources':sorted(OWNED_RESOURCES),
  'allocated_resources':[],'runtime_status':'untested','source_status':'qualified_native_pending','story':story,'street':clone,
  'record_stat_inventory_rewards_healing_outcomes_authored_writes':False,'normal_combat':'unchanged'}
