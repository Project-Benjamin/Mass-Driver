"""A quiet Citan refuge interlude after the original post-Merkava council.

Fei is already in carbonite. Native civilian assets and ordinary party loading
supply the viewpoint; the original account, history and698 scene remain intact.
Source/CPU qualification does not constitute native loading or scene acceptance.
"""
from __future__ import annotations
from collections.abc import Callable, Mapping
from pathlib import Path
from functools import lru_cache
import hashlib,json
from modules.definitive import merkava_search,nisan_campaign as room,mutation_campaign,nortune_campaign
from modules.mass_driver import build as md
from modules.soylent_system.build import _campaign_dialogue_layout_issues
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript
from shared.tools.xgdialog import DialogueBlockSpec,encode_dialogue,parse_dialogue
from shared.tools.xgatel import AtelScript as AuditScript,load_native_metadata,reachable_instructions,variable_operands
CONTRACT=Path(__file__).with_name("content") / "refuge_response.json";FIELD=122
OWNED=frozenset((850,851,1842));PROTECTED=frozenset((2002,2003))
CITAN,SISTER,CHILD_A,CHILD_B,DIRECTOR,DOOR=10,24,25,26,34,38
ARRIVAL=md.FieldEntryAddition(-460,0,0,4,2)
STORY_HOOKS=(0xB82,0xE7F)
NATIVE_COLD=bytes.fromhex('091D2DF10180FF80FF80FF802D80264B80C6091E24091E26FE1800FE1A5A98BA820080')
COLD_SAVED_PATH={'parameter':13,'caller_update_pc':0x64D,'predicate_pc':0xDF5,
 'predicate_raw':'0202000d0040850e','call_pc':0xE61,'return_pc':0xE64,
 'protected_cleanup':[0xE64,0xE7F],'hook':{'pc':0xE7F,'raw':'98ba820080'},
 'original_Fei0_load':[0xE79,0xE7C],'shared_wrapper':True}
TEXT={'sister':'The children with me\nare all here.<Close>',
 'citan_sister':'Citan\n"Please keep them here."<Close>',
 'child':'Can we stay here?<Close>',
 'citan_child':'Citan\n"Yes. Stay with the sister."<Close>',
 'leave':'Return to the others?\n    Yes\n    Not yet<Close>'}
class RefugeError(ValueError):pass
_sha=lambda b:hashlib.sha256(b).hexdigest()
def _checked(data,pin,label):
 if len(data)!=pin['size']or _sha(data)!=pin['sha256']:raise RefugeError(label+' preimage changed')
@lru_cache(maxsize=1)
def _prior_variants(original):
 # Derive finite native/composed bytes through their canonical owning helper.
 # Cache only this immutable retail source's expensive64 whole-bundle results.
 base=merkava_search._prior_variants(original);result=dict(base)
 contract=json.loads(merkava_search.CONTRACT.read_text())['story']
 for name,data in base.items():result[name+'_search']=merkava_search._story(original,data,contract)[0]
 return result
def _story(original,current,contract):
 if contract.get('cold_saved_path')!=COLD_SAVED_PATH:raise RefugeError('Cold13 story contract changed')
 variants=_prior_variants(original)
 if (len(contract['allowed_prior_variants'])!=64 or set(variants)!={p['kind']for p in contract['allowed_prior_variants']}or len(variants)!=64):raise RefugeError('Finite prior composition set changed')
 for p in contract['allowed_prior_variants']:_checked(variants[p['kind']],p,'Earlier '+p['kind'])
 kind=next((k for k,v in variants.items()if v==current),None)
 if kind is None:raise RefugeError('Unknown full earlier618 composition')
 parts=[p.data for p in parse_field(current).parts];e=AtelScript(parts[5]);c=e.bytecode
 if e.get_script_pointer(29,13)!=0x1EE1 or c[0x21EE]!=0 or c[0xB64:0xB67]!=bytes.fromhex('091D2D'):raise RefugeError('Original council child/caller changed')
 if c[0xB76:0xB82]!=bytes.fromhex('091E24091E26FE1800FE1A5A'):raise RefugeError('Original Fei-alone cleanup changed')
 if (e.get_script_pointer(8,1)!=0x64D or c[0xDF5:0xDFD]!=bytes.fromhex('0202000D0040850E')
     or c[0xE61:0xE84]!=NATIVE_COLD or e.get_script_pointer(30,4)!=0x2216
     or e.get_script_pointer(30,6)!=0x22F2):raise RefugeError('Original cold13 council boundary or cleanup changed')
 # Both first-story5 and earned Continue13 finish all49..80, their own native
 # cleanup and Fei loading first. Original30/6 BA09 and nativeFei loading set
 # bits9/0 on BOTH paths; the saved Citan-only roster is not the handoff roster.
 r=md._RoutineBuilder(e.bytecode_size);r.emit(bytes.fromhex('FE54C6FE1900FE1809FE1A')+md._change_field(FIELD,0)+b'\x5B')
 entry=e.append_raw_routine(r.finish())
 for hook in STORY_HOOKS:e=room._patch(e,hook,bytes.fromhex('98BA820080'),md._jump(entry)+b'\x5B\x5B')
 parts[5]=e.to_bytes()
 return room._rebuild(current,parts,(5,)),{'prior_variant':kind,'hook':0xB82,'wrapper':entry,'native_child':[0x1EE1,0x21EF],
  'native_return':0xB67,'native_cleanup':[0xB67,0xB82],'temporary_party':[9],'restore_party':[0],
  'direct_original_return':[698,0],'new_state_word':None,'original49_through80_and_carbonite_retained':True,
  'hooks':list(STORY_HOOKS),'cold_saved_entry':13,'cold_original_child_call':0xE61,
  'cold_native_return':0xE64,'cold_native_cleanup':[0xE64,0xE7F],
  'cold_source_status':'qualified_native_pending','shared_single_wrapper':True}
def _append_text(data):
 old=parse_dialogue(data).blocks;ids={k:len(old)+i for i,k in enumerate(TEXT)}
 result=encode_dialogue([DialogueBlockSpec(b.block_id,b.width,b.height,b.text)for b in old]+[DialogueBlockSpec(ids[k],56,5,v)for k,v in TEXT.items()])
 after=parse_dialogue(result).blocks
 if [b.payload for b in old]!=[b.payload for b in after[:len(old)]]:raise RefugeError('Stored original text changed')
 if any(_campaign_dialogue_layout_issues(b)for b in after[len(old):]):raise RefugeError('New text exceeds native grid')
 return result,ids
def _talk(pc,actor,blocks):
 r=md._RoutineBuilder(pc);r.emit(b'\x33\xFE\x54\x6F\xFF')
 r.emit(bytes.fromhex('FE0DFC80'))
 room._window(r,blocks['sister'if actor==SISTER else'child'],actor)
 room._window(r,blocks['citan_sister'if actor==SISTER else'citan_child'],CITAN)
 r.emit(b'\xFE\x53\x00');return r.finish()
def _departure(pc,blocks):
 r=md._RoutineBuilder(pc);r.emit(b'\x33\xFE\x54');mutation_campaign._choice(r,blocks['leave'])
 r.jump_if_not_equal(0x14,1,'wait')
 r.emit(bytes.fromhex('F10180FF80FF80FF803C80')+md._wait(60))
 # NoPC0root remains in the refuge: native FE1A's initializer scan therefore
 # cannot display awakeFei. Original698 alone owns his carbonite staging.
 r.emit(bytes.fromhex('C6FE1909FE1800FE1A')+md._change_field(698,0)+b'\x5B')
 r.label('wait');r.emit(b'\xFE\x53\x00');return r.finish()
def _director(pc):
 r=md._RoutineBuilder(pc);r.emit(b'\xFE\x54'+bytes.fromhex('F101800080008000801E80')+md._wait(30)+b'\xFE\x53')
 r.label('idle');r.emit(md._wait());r.jump('idle');return r.finish()
def _clone(source):
 parts=[p.data for p in parse_field(source).parts];original=AtelScript(parts[5]);e=AtelScript(parts[5]);c=original.bytecode
 old=md.FieldEntryAddition(-460,0,0,255,2)
 e=nortune_campaign._arrival(e,0,old,ARRIVAL);room._reset_scripts(e)
 # Original686 screen/tint/setup only; no oldplot, beds, Save or healing.
 e.append_and_repoint(0,0,c[8:0x1C]+bytes.fromhex('753980FE4FFE9901')+nortune_campaign.NO_ENCOUNTERS+b'\x00')
 room._retain(e,original,CITAN,0,1)
 room._retain(e,original,DIRECTOR,0);e.append_and_repoint(DIRECTOR,1,_director(e.bytecode_size))
 parts[7],blocks=_append_text(parts[7])
 for actor in(SISTER,CHILD_A,CHILD_B):
  room._retain(e,original,actor,0);e.append_and_repoint(actor,2,_talk(e.bytecode_size,actor,blocks))
 room._retain(e,original,DOOR,0);e.append_and_repoint(DOOR,2,_departure(e.bytecode_size,blocks))
 parts[5]=e.to_bytes();decoded,warnings=reachable_instructions(AuditScript(parts[5]),*load_native_metadata())
 if warnings:raise RefugeError('Undecoded reachable clone '+str(warnings))
 globals_={v&~1 for i in decoded.values()for _,v in variable_operands(i)if v<0x400}
 if globals_-{0x14}:raise RefugeError('Unexpected saved-bank operand '+str(globals_))
 route=mutation_campaign._ordinary_routes(parts[1],0,{'arrival':(-460,0),'sister_approach':(-70,-330),'child_approach':(325,-51),'door_approach':(-486,-20)})
 return room._rebuild(source,parts,(5,7)),{'source_field':686,'field':FIELD,'active_actors':[0,CITAN,SISTER,CHILD_A,CHILD_B,DIRECTOR,DOOR],
  'changed_components':[5,7],'blocks':blocks,'ordinary_floor':route,'reachable_globals':sorted(globals_),
  'new_state_word':None,'live_Citan_character':9,'no_Feiplayer_or_body_actor':True,'restore_original_party_before698':True,
  'Save':False,'native_acceptance':'PENDING','camera4':'AUTHORED_PENDING','sprite_source_poses_retained':True}
def prepare_refuge_response(read:Callable[[int],bytes],*,replacements:Mapping[int,bytes]|None=None):
 contract=json.loads(CONTRACT.read_text());current=dict(replacements or{})
 if (contract['format']!='xenogears-refuge-response-contract-v1'or contract['field']!=FIELD or set(contract['owned_resources'])!=OWNED
     or set(contract['protected_resources'])!=PROTECTED or contract['new_state_word']is not None
     or {p['resource']for p in contract['checked_inputs']}!={36,492,850,851,1842,1978,1979,2002,2003}):raise RefugeError('Contract ownership changed')
 if current.keys()&((OWNED-{1842})|PROTECTED):raise RefugeError('Target or protected original overlap')
 for p in contract['checked_inputs']:_checked(read(p['resource']),p,'Source '+str(p['resource']))
 original=read(1842);current[1842],event=_story(original,current.get(1842,original),contract['story'])
 current[850],refuge=_clone(read(1978));current[851]=read(1979)
 return current,{'format':'xenogears-refuge-response-audit-v1','runtime_status':'untested','source_status':'qualified_native_pending',
  'owned_resources':sorted(OWNED),'allocated_resources':[],'story':event,'refuge':refuge,'original698_protected':True}
