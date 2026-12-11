"""A final search report and departure between Wiseman and Merkava.

Original story accounts, private revelations and native outcomes are retained.
"""
from pathlib import Path
import hashlib,json
from modules.definitive import anima_campaign,nisan_campaign as room,mutation_campaign,nortune_campaign
from modules.mass_driver import build as md
from shared.tools.atel_primitives import set_variable_s16
from shared.tools.xgscript import AtelScript
from shared.tools.xgfield import parse_field
from shared.tools.xgdialog import DialogueBlockSpec,encode_dialogue,parse_dialogue
from shared.tools.xgatel import AtelScript as AuditScript,load_native_metadata,reachable_instructions,variable_operands
from modules.soylent_system.build import _campaign_dialogue_layout_issues
CONTRACT=Path(__file__).with_name('content')/'merkava_search.json'
FIELD=121;RESOURCES=frozenset((848,849,1842));LOCAL_REPORT=0x0400
TEXT={
 'report':"We've confirmed it.\nElly is aboard Merkava.<Close>",
 'sigurd':'Sigurd\n"Merkava is almost complete.\nWe must leave at once."<Close>',
 'leave':'Head for Merkava?\n    Yes\n    Not yet<Close>',
 'fei':'Fei\n"Elly... We\'re coming."<Close>',
}
sha=lambda b:hashlib.sha256(b).hexdigest()
class SearchError(ValueError):pass
def _checked(data,pin,label):
 if len(data)!=pin['size']or sha(data)!=pin['sha256']:raise SearchError(label+' changed')
def _prior_variants(original):
 base=anima_campaign._prior_variants(original);result=dict(base)
 contract=json.loads(anima_campaign.CONTRACT.read_text())['story']
 for kind,data in base.items():
  result[kind+'_anima']=anima_campaign._story(original,data,contract,prior_variants=base)[0]
 return result
def _story(original,current,contract):
 pins=contract['allowed_prior_variants']
 if len({p['kind']for p in pins})!=len(pins):raise SearchError('Duplicate prior variant')
 kind=next((p['kind']for p in pins if len(current)==p['size']and sha(current)==p['sha256']),None)
 if kind is None:raise SearchError('Unknown full earlier618 composition')
 parts=[p.data for p in parse_field(current).parts];e=AtelScript(parts[5])
 if e.get_script_pointer(29,11)!=0x1CBB or e.bytecode[0xABE:0xAC1]!=bytes.fromhex('091D2B'):raise SearchError('Wiseman caller changed')
 if e.bytecode[0x1DFF:0x1E05]!=bytes.fromhex('F52900539C00'):raise SearchError('Original account41 changed')
 if e.bytecode[0xACF:0xAD6]!=bytes.fromhex('3A48020200405A'):raise SearchError('Original phase setter changed')
 e=room._patch(e,0xAD6,bytes.fromhex('986A820480'),md._change_field(FIELD,0))
 parts[5]=e.to_bytes()
 return room._rebuild(current,parts,(5,)),{'prior_variant':kind,'hook':0xAD6,'original_child':[0x1CBB,0x1E05],'original_parent_return':0xAC1,'native_phase_setter':0xACF,'return':[618,4],'new_persistent_state':None}
def _report(pc,blocks):
 r=md._RoutineBuilder(pc);r.emit(b'\x33\xFE\x54\x6F\xFF')
 room._window(r,blocks['report'],15);r.emit(set_variable_s16(LOCAL_REPORT,1)+b'\xFE\x53\x00');return r.finish()
def _depart(pc,blocks):
 r=md._RoutineBuilder(pc);r.emit(b'\x33\xFE\x54')
 r.jump_if_not_equal(LOCAL_REPORT,1,'report')
 r.jump('ready')
 r.label('report')
 room._window(r,blocks['report'],15);r.emit(set_variable_s16(LOCAL_REPORT,1))
 r.label('ready');r.emit(bytes.fromhex('FE0D1B80'))
 room._window(r,blocks['sigurd'],12);mutation_campaign._choice(r,blocks['leave'])
 r.jump_if_not_equal(0x14,1,'wait')
 room._window(r,blocks['fei'],1)
 r.emit(bytes.fromhex('F10180FF80FF80FF803C80')+md._wait(60)+md._change_field(618,4)+b'\x5B')
 # FC15/report and the portrait-free choice overwrite the current actor.
 # Restore Sigurd both before his line and when postponing departure, so
 # later FC12 calls from the physical doorway keep his native portrait.
 r.label('wait');r.emit(bytes.fromhex('FE0D1B80')+b'\xFE\x53\x00');return r.finish()
def _director(pc):
 r=md._RoutineBuilder(pc);r.emit(b'\xFE\x54'+bytes.fromhex('F101800080008000801E80')+md._wait(30)+b'\xFE\x53')
 r.label('idle');r.emit(md._wait());r.jump('idle');return r.finish()
def _clone(source):
 parts=[p.data for p in parse_field(source).parts];old=AtelScript(parts[5]);e=AtelScript(parts[5])
 e=nortune_campaign._arrival(e,0,md.FieldEntryAddition(0,640,0,255,255),md.FieldEntryAddition(0,640,0,4,4))
 room._ordinary_routes(parts[1],(0,640),[(-8,65),(227,280)])
 room._reset_scripts(e)
 e.append_and_repoint(0,0,bytes.fromhex('BC2AA0008016800082FE4FFE9901')+nortune_campaign.NO_ENCOUNTERS+set_variable_s16(LOCAL_REPORT,0)+b'\x00')
 e.append_and_repoint(1,0,bytes.fromhex('160080FE0D008000'));e.append_and_repoint(1,1,b'\xA7\x00')
 e.append_and_repoint(13,1,_director(e.bytecode_size))
 oldtext=parse_dialogue(parts[7]).blocks;ids={key:len(oldtext)+i for i,key in enumerate(TEXT)}
 specs=[DialogueBlockSpec(b.block_id,b.width,b.height,b.text)for b in oldtext]
 specs.extend(DialogueBlockSpec(ids[k],58,5,v)for k,v in TEXT.items());parts[7]=encode_dialogue(specs)
 assert [b.payload for b in parse_dialogue(parts[7]).blocks[:len(oldtext)]]==[b.payload for b in oldtext]
 issues=[issue for b in parse_dialogue(parts[7]).blocks[len(oldtext):]for issue in _campaign_dialogue_layout_issues(b)]
 if issues:raise SearchError('Layout '+str(issues))
 e.append_and_repoint(12,0,room._npc_init(10,-8,8,4)[:-1]+bytes.fromhex('FE0D1B8000'));e.append_and_repoint(12,2,_depart(e.bytecode_size,ids))
 e.append_and_repoint(15,0,room._npc_init(5,227,320,4));e.append_and_repoint(15,2,_report(e.bytecode_size,ids))
 # Keep the real bridge doorway's physical initializer, but its only action
 # is the same preparation/departure conversation. Retire its old plot logic.
 room._retain(e,old,40,0);e.append_and_repoint(40,2,_depart(e.bytecode_size,ids))
 parts[5]=e.to_bytes();decoded,warnings=reachable_instructions(AuditScript(parts[5]),*load_native_metadata())
 if warnings:raise SearchError('Undecoded reachable script '+str(warnings))
 globals_={v&~1 for i in decoded.values()for _,v in variable_operands(i)if v<0x400}
 if globals_-{0x14}:raise SearchError('Unexpected global '+str(globals_))
 return room._rebuild(source,parts,(5,7)),{'active_actors':[0,1,12,13,15,40],'changed_components':[5,7],'original_stored_text_exact':True,'local_report_word':LOCAL_REPORT,'new_persistent_state':None,'reachable_globals':sorted(globals_),'Save':False,'native_acceptance':'PENDING','blocks':ids}
def prepare_merkava_search(read,*,replacements=None):
 contract=json.loads(CONTRACT.read_text());current=dict(replacements or{})
 if (contract['format']!='xenogears-merkava-search-contract-v1'or contract['field']!=FIELD
     or set(contract['owned_resources'])!=RESOURCES or contract['new_persistent_state']is not None
     or {q['resource']for q in contract['checked_inputs']}!={36,492,848,849,1186,1187,1842}):raise SearchError('Contract ownership changed')
 if current.keys()&(RESOURCES-{1842}):raise SearchError('Resource overlap')
 for pin in contract['checked_inputs']:_checked(read(pin['resource']),pin,'Source '+str(pin['resource']))
 original=read(1842);current[1842],event=_story(original,current.get(1842,original),contract['story'])
 current[848],bridge=_clone(read(1186));current[849]=read(1187)
 return current,{'format':'xenogears-merkava-search-audit-v1','runtime_status':'untested','source_status':'qualified_native_pending','allocated_resources':[],'story':event,'bridge':bridge}
