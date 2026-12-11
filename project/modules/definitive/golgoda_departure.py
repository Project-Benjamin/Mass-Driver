"""A brief playable Shevat departure after Elly's original farewell.

Checked native dock assets and the original Elly-only roster supply the room.
The original flight, rescue battle and capture remain untouched. Source and
bounded CPU qualification do not constitute native scene acceptance.
"""
from __future__ import annotations
from collections.abc import Callable, Mapping
from pathlib import Path
import hashlib,json
from modules.definitive import nisan_evacuation,nisan_campaign as room,mutation_campaign,nortune_campaign
from modules.definitive.build import RetailDisc
from modules.mass_driver import build as md
from modules.soylent_system.build import _campaign_dialogue_layout_issues
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript
from shared.tools.xgdialog import DialogueBlockSpec,encode_dialogue,parse_dialogue
from shared.tools.xgatel import AtelScript as AuditScript,load_native_metadata,reachable_instructions,variable_operands
CONTRACT=Path(__file__).with_name("content") / "golgoda_departure.json"
FIELD=120;OWNED_RESOURCES=frozenset((846,847,1840));ELLY,PLATFORM=3,19
ARRIVAL=md.FieldEntryAddition(0,507,0,4,4)
TEXT={'leave':'Leave for Golgoda?\n    Yes\n    Not yet<Close>',
 'elly':'Elly\n"I\'m coming, Fei."<Close>'}
class DepartureError(ValueError):pass
def _sha(b):return hashlib.sha256(b).hexdigest()
def _checked(b,p,label):
 if len(b)!=p['size']or _sha(b)!=p['sha256']:raise DepartureError(label+' preimage changed')
def _prior_variants(original):
 result=nisan_evacuation._prior_variants(original)
 contract=json.loads(nisan_evacuation.CONTRACT.read_text())['story']
 for kind,data in tuple(result.items()):result[kind+'_evacuation']=nisan_evacuation._story(original,data,contract)[0]
 return result
def _story(original,current,contract):
 variants=_prior_variants(original)
 if set(variants)!={p['kind']for p in contract['allowed_prior_variants']}:raise DepartureError('Finite prior variants changed')
 for p in contract['allowed_prior_variants']:_checked(variants[p['kind']],p,'Prior '+p['kind'])
 kind=next((k for k,v in variants.items()if v==current),None)
 if kind is None:raise DepartureError('Unknown earlier field617 composition')
 parts=[p.data for p in parse_field(current).parts];editor=AtelScript(parts[5])
 if editor.get_script_pointer(31,15)!=0x1BA4:raise DepartureError('Original farewell entry changed')
 if editor.bytecode[0x9BE:0x9C1]!=bytes.fromhex('091F2F')or editor.bytecode[0x1DC0]!=0:raise DepartureError('Original returned-child boundary changed')
 editor=room._patch(editor,0x9D0,bytes.fromhex('9891820080'),md._change_field(FIELD,0))
 parts[5]=editor.to_bytes()
 return room._rebuild(current,parts,(5,)),{'prior_variant':kind,'hook':0x9D0,'original_blocking_call':0x9BE,
  'original_farewell':[0x1BA4,0x1DC1],'original_caller_fade_wait_reset':[0x9C1,0x9D0],
  'target':[FIELD,0],'final_original_return':[657,0],'persistent_state':None,'changed_original_bytes':5}
def _append_text(data):
 old=parse_dialogue(data).blocks;ids={k:len(old)+i for i,k in enumerate(TEXT)}
 specs=[DialogueBlockSpec(b.block_id,b.width,b.height,b.text)for b in old]
 specs.extend(DialogueBlockSpec(ids[k],54,5,v)for k,v in TEXT.items())
 result=encode_dialogue(specs);parsed=parse_dialogue(result).blocks
 if [b.payload for b in old]!=[b.payload for b in parsed[:len(old)]]:raise DepartureError('Original stored text changed')
 if any(_campaign_dialogue_layout_issues(b)for b in parsed[len(old):]):raise DepartureError('New text exceeds native grid')
 return result,ids
def _director(pc):
 r=md._RoutineBuilder(pc);r.emit(b'\xFE\x54'+bytes.fromhex('F101800080008000801E80')+md._wait(30)+b'\xFE\x53')
 r.label('idle');r.emit(md._wait());r.jump('idle');return r.finish()
def _departure(pc,blocks):
 r=md._RoutineBuilder(pc);r.emit(b'\x33\xFE\x54');mutation_campaign._choice(r,blocks['leave'])
 r.jump_if_not_equal(0x14,1,'notyet')
 room._window(r,blocks['elly'],ELLY)
 r.emit(bytes.fromhex('F10280FF80FF80FF803C80')+md._wait(90)+md._change_field(657,0)+b'\x5B')
 r.label('notyet');r.emit(b'\xFE\x53\x00');return r.finish()
def _clone(source):
 parts=[p.data for p in parse_field(source).parts];original=AtelScript(parts[5]);editor=AtelScript(parts[5])
 c=original.bytecode
 if md._read_field_entry(parts[5],0)!=md.FieldEntryAddition(0,0,0,0,4):raise DepartureError('Native437 entry0 changed')
 editor=room._patch(editor,1,md._pack_field_entry(md._read_field_entry(parts[5],0)),md._pack_field_entry(ARRIVAL))
 room._reset_scripts(editor)
 # Source437 BC/2A/screen setup only. Source617/5 cue1E continues across
 # this authored departure interval. Native439 distance0x0C18 is an explicit
 # authored framing candidate; actual new-room camera acceptance is pending.
 editor.append_and_repoint(0,0,c[0x24:0x2D]+bytes.fromhex('751E809D188C00FE4FFE9901')+nortune_campaign.NO_ENCOUNTERS+b'\x00')
 editor.append_and_repoint(0,1,_director(editor.bytecode_size))
 # Original617 selected Elly alone, on foot, and assigned her native Gear2.
 # Native437 Elly prefix is16/portrait1. Discard only its old previous-map
 # common-position branch; no FE18, FE42, record import or new Gear grant.
 editor.append_and_repoint(ELLY,0,c[0x375:0x37C]+b'\x00');editor.set_script_pointer(ELLY,1,0x380)
 # Native central platform trigger (BC/position/bounds) is retained exactly.
 room._retain(editor,original,PLATFORM,0)
 # Hold the source dock platform at its normal upper position. The native
 # init's previous-field438 lower-arrival branch and all moving callbacks
 # are retired; no mecha is loaded or claimed visible here.
 editor.append_and_repoint(20,0,c[0x9DA:0x9DE]+bytes.fromhex('FE1C000000000000E02A00'))
 room._retain(editor,original,21,0)
 parts[7],blocks=_append_text(parts[7]);editor.append_and_repoint(PLATFORM,2,_departure(editor.bytecode_size,blocks))
 parts[5]=editor.to_bytes();basic,extended=load_native_metadata();decoded,warnings=reachable_instructions(AuditScript(parts[5]),basic,extended)
 if warnings:raise DepartureError('Unknown reachable clone code '+str(warnings))
 globals_={v&~1 for i in decoded.values()for _,v in variable_operands(i)if v<0x400}
 if globals_-{0x14}:raise DepartureError('Unexpected persistent/story operand '+str(globals_))
 route=mutation_campaign._ordinary_routes(parts[1],0,{'arrival':(0,507),'platform':(0,0),'platform_approach':(0,65)})
 return room._rebuild(source,parts,(5,7)),{'source_field':437,'field':FIELD,'changed_components':[5,7],
  'active_actors':[0,ELLY,PLATFORM,20,21],'blocks':blocks,'ordinary_floor':route,
  'reachable_global_operands':sorted(globals_),'live_roster':[1],'persistent_state':None,
  'save_disabled':True,'normal_menu':True,'camera':{'orbit':4,'native439_distance':0xC18,'native_acceptance':'PENDING'},
  'new_record_party_inventory_reward_heal_fight_writes':False}
def prepare_golgoda_departure(read:Callable[[int],bytes],*,donor_disc:Path,replacements:Mapping[int,bytes]|None=None):
 contract=json.loads(CONTRACT.read_text());current=dict(replacements or{})
 if contract['format']!='xenogears-golgoda-departure-contract-v1'or set(contract['owned_resources'])!=OWNED_RESOURCES:raise DepartureError('Contract ownership changed')
 if (contract.get('target_field')!=FIELD or contract.get('persistent_state')is not None
     or {q['resource']for q in contract['target_resources']}!={846,847}
     or {q['resource']for q in contract['runtime_resources']}!={36,492}
     or contract['donor_bundle']['resource']!=1480 or contract['donor_graphics']['resource']!=1481
     or contract['story']['source']['resource']!=1840):raise DepartureError('Contract resource/state identity changed')
 if current.keys()&(OWNED_RESOURCES-{1840}):raise DepartureError('Target overlap')
 with Path(donor_disc).open('rb')as f:
  if hashlib.file_digest(f,'sha256').hexdigest()!=contract['donor_disc_sha256']:raise DepartureError('Checked clean USA Disc1 required')
 donor=RetailDisc(Path(donor_disc),1)
 for p in contract['runtime_resources']:_checked(read(p['resource']),p,'Native runtime')
 for p in contract['target_resources']:_checked(read(p['resource']),p,'D2dummy')
 source,graphics=donor.read(1480),donor.read(1481)
 _checked(source,contract['donor_bundle'],'Shevat dock437');_checked(graphics,contract['donor_graphics'],'Shevat dock graphics437')
 original=read(1840);_checked(original,contract['story']['source'],'Original617')
 current[846],hangar=_clone(source);current[847]=graphics
 current[1840],story=_story(original,current.get(1840,original),contract['story'])
 return current,{'format':'xenogears-golgoda-departure-audit-v1','runtime_status':'untested','source_status':'qualified_native_pending',
  'owned_resources':sorted(OWNED_RESOURCES),'allocated_resources':[],'story':story,'hangar':hangar}
