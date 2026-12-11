"""A playable Seraph screen before the original coalition assault movies.

Native mobilization restoration and full account83 precede preparation. The
exact native Gear completion sequence runs once; movies and aftermath remain.
Source/CPU qualification is separate from fresh-media gameplay acceptance.
"""
from pathlib import Path
import hashlib,json,struct
from modules.definitive import nisan_campaign as room,nortune_campaign,mutation_campaign,mahanon_campaign
from modules.mass_driver import build as md
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript
from shared.tools.xgdialog import DialogueBlockSpec,parse_dialogue,encode_dialogue
from shared.tools.xgatel import AtelScript as AuditScript,load_native_metadata,reachable_instructions,variable_operands
from modules.soylent_system.build import _campaign_dialogue_layout_issues

CONTRACT=Path(__file__).with_name('content')/'assault_screening.json'
FIELD=126;LOCAL_GEAR=0x04F0;BART=4;CREW=15;DIRECTOR=13
OWNED=frozenset((858,859,1842))
TEXT={
 'bart':'Bart\n"Ready, Fei?\nLet\'s clear a path."<Close>',
 'launch':'Head out?\n    Yes\n    Not yet<Close>',
 'victory':'Fei\n"There\'s an opening!\nKeep the ships moving!"<Close>',
 'prepare':'Open menu\nGear maintenance\nKeep going<Close>',
 'not_ready':'Preparations are not\ncomplete.<Close>',
}
sha=lambda b:hashlib.sha256(b).hexdigest()
class ScreeningError(ValueError):pass

def checked(data,pin,label):
 if len(data)!=pin['size']or sha(data)!=pin['sha256']:raise ScreeningError(label+' changed')

def read_bart():
 # Full native FEC7: literal CHARACTER3 -> that character's recordA0 byte.
 return b'\xFE\xC7'+md._immediate(3)+struct.pack('<H',LOCAL_GEAR)

def decode(data):
 b,e=load_native_metadata()
 if e.get(0xC7)is None or e[0xC7].size!=5:
  raise ScreeningError('Shared native FEC7 metadata is required')
 x,w=reachable_instructions(AuditScript(data),b,e)
 if w:raise ScreeningError('Incomplete screening ATEL decode '+str(w))
 return x

def _story(original,current):
 op,cp=parse_field(original),parse_field(current);old=AtelScript(op.parts[5].data);e=AtelScript(cp.parts[5].data)
 if any(cp.parts[n].data!=op.parts[n].data for n in range(9)if n not in(5,7)):raise ScreeningError('Earlier618 assets changed')
 for a,b in((0x63,0x68),(0xC03,0xCF8),(0x2200,0x22F2)):
  if e.bytecode[a:b]!=old.bytecode[a:b]:raise ScreeningError('Original618 screening boundary changed')
 if any(v&~1==LOCAL_GEAR for i in decode(e.to_bytes()).values()for _,v in variable_operands(i)):
  raise ScreeningError('Private local scratch already owned')
 parts=[p.data for p in cp.parts]
 # Original other episodes retain their initialization. On this episode's
 # second load, retain BC and all setup but skip only its consumed heal.
 r=md._RoutineBuilder(e.bytecode_size);r.jump_if_not_equal(2,7,'original');r.emit(read_bart())
 r.jump_if_not_equal(LOCAL_GEAR,12,'original');r.emit(b'\xBC'+md._jump(0x68));r.label('original');r.emit(md._jump(0x63))
 init=e.append_and_repoint(0,0,r.finish())
 # The first complete original account83 is retained. Movie return does not
 # repeat that same account; all original staging still executes beforehand.
 r=md._RoutineBuilder(e.bytecode_size);r.emit(read_bart());r.jump_if_not_equal(LOCAL_GEAR,12,'account')
 r.emit(md._jump(0xC4B));r.label('account');r.emit(bytes.fromhex('091D2F')+md._jump(0xC4B))
 narration=e.append_raw_routine(r.finish());e=room._patch(e,0xC48,bytes.fromhex('091D2F'),md._jump(narration))
 # Original full conversion+availability+final roster/assignment sequence,
 # using its own original30/4 and30/5 child calls inside the owning field.
 conversion=old.bytecode[0xCAE:0xCF1]
 r=md._RoutineBuilder(e.bytecode_size);r.emit(md._wait(45)+read_bart())
 r.jump_if_not_equal(LOCAL_GEAR,12,'first');r.emit(md._jump(0xC59));r.label('first')
 r.jump_if_not_equal(LOCAL_GEAR,4,'native_fallback')
 r.emit(conversion+md._change_field(FIELD,0)+b'\x5B')
 r.label('native_fallback');r.emit(md._jump(0xC59))
 preflight=e.append_raw_routine(r.finish());e=room._patch(e,0xC56,md._wait(45),md._jump(preflight))
 # Keep the original postmovie cleanup, Elly removal and final roster. Skip
 # only E1x4+child30/5 when the earlier native conversion is already held.
 r=md._RoutineBuilder(e.bytecode_size);r.emit(read_bart());r.jump_if_not_equal(LOCAL_GEAR,12,'native')
 r.emit(md._jump(0xCCC));r.label('native');r.emit(old.bytecode[0xCB1:0xCB7]+md._jump(0xCB7))
 duplicate=e.append_raw_routine(r.finish());e=room._patch(e,0xCB1,old.bytecode[0xCB1:0xCB7],md._jump(duplicate)+b'\x0E'*3)
 parts[5]=e.to_bytes();decode(parts[5])
 return room._rebuild(current,parts,(5,)),dict(init_wrapper=init,narration_wrapper=narration,preflight=preflight,duplicate_wrapper=duplicate,
  conversion_exact_original_bytes=conversion.hex(),conversion_source=[0xCAE,0xCF1],new_persistent_word=None,
  existing_character_assignment_marker={'character':3,'preparation_before':4,'prepared_after':12},
  original_mobilization_heal_once=True,all_original_movies_and_aftermath_retained=True,
  changed_original_code_spans=[[0xC48,0xC4B],[0xC56,0xC59],[0xCB1,0xCB7]],changed_entry=[0,0])

def text_part(data):
 old=parse_dialogue(data).blocks;ids={k:len(old)+i for i,k in enumerate(TEXT)}
 result=encode_dialogue([DialogueBlockSpec(b.block_id,b.width,b.height,b.text)for b in old]+[DialogueBlockSpec(ids[k],58,5,t)for k,t in TEXT.items()])
 new=parse_dialogue(result).blocks
 if [b.payload for b in new[:len(old)]]!=[b.payload for b in old]:raise ScreeningError('Stored bridge text changed')
 if any(_campaign_dialogue_layout_issues(b)for b in new[len(old):]):raise ScreeningError('Dialogue layout')
 return result,ids

def launch(pc,blocks):
 r=md._RoutineBuilder(pc);r.emit(b'\x33\xFE\x54'+read_bart());r.jump_if_not_equal(LOCAL_GEAR,12,'invalid')
 # FC can overwrite current actor's portrait. Set the actual Bart NPC first
 # for repeated own talks and the physical doorway's FC4 speaker consumer.
 r.emit(bytes.fromhex('FE0D0380'));room._window(r,blocks['bart'],BART);mutation_campaign._choice(r,blocks['launch'])
 r.jump_if_not_equal(0x14,1,'finish')
 r.emit(bytes.fromhex('F10180FF80FF80FF803C80')+md._wait(60))
 r.emit(b''.join(b'\xFE\x41'+md._immediate(slot)for slot in range(3)))
 r.emit(b'\xFE\x84'+md._immediate(0)+md._immediate(0)+md._immediate(FIELD)+md._immediate(1)+b'\x5B')
 r.label('invalid');room._window(r,blocks['not_ready'])
 r.label('finish');r.emit(bytes.fromhex('FE0D0380FE5300'));return r.finish()

def prepare(pc,blocks):
 r=md._RoutineBuilder(pc);r.emit(b'\x33\xFE\x54');mahanon_campaign._choice(r,blocks['prepare'])
 r.jump_if_not_equal(0x14,0,'service');r.emit(bytes.fromhex('FE9901FE55FE87'));r.jump('finish')
 r.label('service');r.jump_if_not_equal(0x14,1,'finish')
 # Exact native Johnny642 Gear menu16; ordinary prices and repair costs.
 r.emit(bytes.fromhex('FE5A1080FE87'))
 r.label('finish');r.emit(bytes.fromhex('FE9901FE5300'));return r.finish()

def director(pc,blocks):
 r=md._RoutineBuilder(pc);r.emit(b'\xFE\x54'+bytes.fromhex('F101800080008000801E80')+md._wait(30))
 r.jump_if_not_equal(2,1,'idle_start');r.jump_if_not_equal(0x46,0,'idle_start');r.emit(read_bart());r.jump_if_not_equal(LOCAL_GEAR,12,'idle_start')
 room._window(r,blocks['victory'],1)
 r.emit(bytes.fromhex('F10180FF80FF80FF803C80')+md._wait(60)+md._change_field(618,7)+b'\x5B')
 r.label('idle_start');r.emit(b'\xFE\x53');idle=r.pc
 r.label('idle');r.emit(md._wait());r.jump('idle');return r.finish(),idle

def bridge(source,formation):
 p=parse_field(source);parts=[x.data for x in p.parts];old=AtelScript(parts[5]);e=AtelScript(parts[5])
 for entry in(0,1,2):
  before=md._read_field_entry(e.to_bytes(),entry)
  e=nortune_campaign._arrival(e,entry,before,md.FieldEntryAddition(0,640,0,4,4))
 room._ordinary_routes(parts[1],(0,640),[(-8,65),(227,280)])
 room._reset_scripts(e)
 # All inherited plots and Sigurd are retired. The scene is Yggdrasil's
 # bridge with Bart, Fei and an ordinary crewman; Sigurd commands Excalibur.
 init=bytes.fromhex('BC2AA0008016800082FE4FFE9901')+nortune_campaign.NO_ENCOUNTERS
 init+=b''.join(b'\xFE\x42'+md._immediate(slot)for slot in range(3))+b'\x00'
 e.append_and_repoint(0,0,init)
 e.append_and_repoint(1,0,bytes.fromhex('160080FE0D008000'));e.append_and_repoint(1,1,b'\xA7\x00')
 parts[7],blocks=text_part(parts[7])
 # Use the donor's own Bart character initializer, with explicit floor and
 # collider. Default native party0/3/9 is retained; no member-swap menu can
 # create a duplicate Bart lead in this short staging scene.
 e.append_and_repoint(BART,0,bytes.fromhex('160380FE0D038019F8FF0800C01A005F04181818640000'))
 e.append_and_repoint(BART,2,launch(e.bytecode_size,blocks))
 e.append_and_repoint(CREW,0,room._npc_init(5,227,320,4));e.append_and_repoint(CREW,2,prepare(e.bytecode_size,blocks))
 route,idle=director(e.bytecode_size,blocks);entry=e.append_and_repoint(DIRECTOR,1,route)
 room._retain(e,old,40,0);e.append_and_repoint(40,2,launch(e.bytecode_size,blocks))
 parts[5]=e.to_bytes();decoded=decode(parts[5]);globals_=sorted({v&~1 for i in decoded.values()for _,v in variable_operands(i)if v<0x400})
 if set(globals_)-{2,0x14,0x46}:raise ScreeningError('Unexpected global bridge operand '+str(globals_))
 # Only one explicitly launched ordinary encounter; random weights are zero.
 parts[6]=formation+bytes.fromhex('00'*0x1E0)+bytes(16)
 return room._rebuild(source,parts,(5,6,7)),dict(active_actors=[0,1,4,13,15,40],blocks=blocks,director=entry,idle=idle,
  normal_party=[0,3,9],new_persistent_word=None,native_return_entry=1,required_native_result_word={'operand':0x46,'value':0},
  ordinary_menu_Save=False,Cube=False,native_Gear_maintenance_menu=16,member_selection=False,
  native_acceptance='PENDING',retired_all_old_plot_and_Sigurd=True,changed_components=[5,6,7])

def prepare_assault_screening(read,*,replacements=None):
 c=json.loads(CONTRACT.read_text(encoding='utf8'));current=dict(replacements or{})
 if (c['format']!='xenogears-assault-screening-contract-v1' or c['field']!=126
     or set(c['owned_resources'])!=OWNED or c['new_persistent_word']is not None
     or c['allocation_receipt']!='shared/resources.json#independent_campaign_profiles.campaign.assault_screening'):
  raise ScreeningError('Screening ownership contract changed')
 if current.keys()&{858,859}:raise ScreeningError('Screening field resource overlap')
 if not {852,853,854,855,1944}<=current.keys():raise ScreeningError('Screening requires the earlier assault-preparation owner')
 for pin in c['retail_pins']:checked(read(pin['resource']),pin,'Retail '+str(pin['resource']))
 checked(current.get(1842,read(1842)),c['pre_green1842'],'Qualified complete campaign pre-green618 composition')
 checked(current[1944],c['required_assault1944'],'Earlier assault-preparation669 handoff')
 for pin in c['native_current_pins']:
  checked(current.get(pin['resource'],read(pin['resource'])),pin,'Selected campaign native '+str(pin['resource']))
 if current.get(1194,read(1194))!=read(1194):raise ScreeningError('Original294 continuation override')
 for cid in(2762,2763,2915,2916):
  if current.get(cid,read(cid))!=read(cid):raise ScreeningError('Screening native enemy/arena override '+str(cid))
 formation=bytes.fromhex(c['formation']);original=bytearray(parse_field(read(2020)).parts[6].data[14*32:15*32]);original[1]=0x40;original[2]=0x46
 if formation!=original:raise ScreeningError('Screening formation source changed')
 before=dict(current)
 current[1842],story=_story(read(1842),current[1842]);current[858],b=bridge(read(1186),formation);current[859]=read(1187)
 if any(current[k]!=v for k,v in before.items()if k not in OWNED):raise ScreeningError('Unowned campaign resource changed')
 return current,dict(format='xenogears-assault-screening-audit-v1',runtime_status='untested',source_status='qualified_native_pending',
  owned_resources=sorted(OWNED),allocated_resources=[],allocated_words=[],story=story,bridge=b,
  enemy_stats_AI_rewards_changed=False,protected_current_resources_untouched=[1194,1944,2062,2063],
  integration='After assault_preparation; before rewards/encounter preferences/global dialogue',
  build_dependencies=['modules.definitive.nisan_campaign','modules.definitive.nortune_campaign','modules.definitive.mutation_campaign','modules.definitive.mahanon_campaign','modules.mass_driver.build'])
