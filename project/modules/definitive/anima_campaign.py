"""Two bounded playable Anima record visits before the original dungeons.

This is authored connective content, not recovered developer material. Native
preparation, services, puzzles, battles and alignment outcomes remain retail.
"""
from __future__ import annotations
from collections.abc import Callable, Mapping
import hashlib,json
from pathlib import Path

from modules.definitive import nisan_campaign as room, mutation_campaign
from modules.definitive.build import RetailDisc
from modules.mass_driver import build as md
from modules.soylent_system.build import _campaign_dialogue_layout_issues
from shared.tools.atel_primitives import set_var_bit
from shared.tools.xgatel import (AtelScript as AuditScript,load_native_metadata,
                                reachable_instructions,variable_operands)
from shared.tools.xgdialog import DialogueBlockSpec,encode_dialogue,parse_dialogue
from shared.tools.xgfield import parse_field
from shared.tools.xgscript import AtelScript

CONTRACT=Path(__file__).with_name('content')/'anima_campaign.json'
STATE=0x03C8
SOURCE_FIELD,FIELD,STORY_RESOURCE=465,118,1842
OWNED_RESOURCES=frozenset({842,843,STORY_RESOURCE})
ACCOUNT,SITE,BRIEFED,DEPARTED=range(4)
SCHOLARS=(12,13,14)
DOOR=15
NATIVE_HANDOFFS={2:bytes.fromhex('fecf74820080'),3:bytes.fromhex('fecf81820080')}
SOURCE_ENTRY=md.FieldEntryAddition(-205,0,0,0xFF,2)
AUTHORED_ENTRY=md.FieldEntryAddition(-205,0,0,2,2)
NO_ENCOUNTERS=bytes.fromhex('f700800080')

class AnimaCampaignError(ValueError):
    """A checked retail asset or exact earlier story composition changed."""

def _checked(data:bytes,record:dict,label:str)->None:
    if len(data)!=record['size'] or hashlib.sha256(data).hexdigest()!=record['sha256']:
        raise AnimaCampaignError(f'{label} differs from its checked preimage')

def _prior_variants(original:bytes)->dict[str,bytes]:
    variants=mutation_campaign._prior_variants(original)
    contract=json.loads(mutation_campaign.CONTRACT.read_text(encoding='utf-8'))['story']
    for kind,data in tuple(variants.items()):
        variants[kind+'_mutation'],_=mutation_campaign._story(original,data,contract)
    return variants

def _story(original:bytes,current:bytes,contract:dict,*,prior_variants:dict[str,bytes]|None=None)->tuple[bytes,dict]:
    # A later chapter may derive this same finite set once. Every supplied
    # complete preimage still passes the existing set, size and hash guards.
    variants=_prior_variants(original) if prior_variants is None else prior_variants
    pins={p['kind']:p for p in contract['allowed_prior_variants']}
    if set(pins)!=set(variants):raise AnimaCampaignError('Anima prior whitelist changed')
    for kind,data in variants.items():_checked(data,pins[kind],f'Earlier {kind} story')
    selected=next((kind for kind,data in variants.items() if current==data),None)
    if selected is None:raise AnimaCampaignError('Unknown complete prior Anima story composition')
    parts=[p.data for p in parse_field(current).parts];e=AtelScript(parts[5]);edits=[]
    for slot,block,oldpc,hook,parameter in ((7,15,0x1C8A,0x08A7,2),(9,18,0x1C9B,0x09BC,3)):
        if (e.get_script_pointer(29,slot)!=oldpc
                or e.bytecode[oldpc:oldpc+5]!=b'\xF5'+md._u16(block)+b'\x53\x9C'):
            raise AnimaCampaignError('Original Anima narration entry changed')
        newpc=e.append_raw_routine(b'\xF5'+md._u16(block)+b'\x53\x9C\x00')
        e.set_script_pointer(29,slot,newpc)
        e=room._patch(e,hook,NATIVE_HANDOFFS[parameter],md._change_field(FIELD,parameter)+b'\x5B')
        edits.extend([{'kind':'actor_entry','actor':29,'slot':slot,'old_pc':oldpc,'new_pc':newpc},
                      {'kind':'handoff','pc':hook,'archive':[FIELD,parameter]}])
    parts[5]=e.to_bytes()
    return room._rebuild(current,parts,(5,)),{'prior_variant':selected,'existing_edits':edits,
        'native_09_calls_preserved':True,'all_original_narration_payloads_preserved':True,
        'native_preparation_returns':[[628,0],[641,0]],'archive_entries':[2,3]}

def _append_text(data:bytes,text:dict[str,str])->tuple[bytes,dict[str,int]]:
    old=parse_dialogue(data).blocks;ids={key:len(old)+i for i,key in enumerate(text)}
    specs=[DialogueBlockSpec(b.block_id,b.width,b.height,b.text) for b in old]
    specs.extend(DialogueBlockSpec(ids[key],58,5,value) for key,value in text.items())
    result=encode_dialogue(specs);blocks=parse_dialogue(result).blocks
    if [b.payload for b in blocks[:len(old)]]!=[b.payload for b in old]:
        raise AnimaCampaignError('Stored scholar-room text changed')
    if any(_campaign_dialogue_layout_issues(b) for b in blocks[len(old):]):
        raise AnimaCampaignError('Anima dialogue exceeds native grid')
    return result,ids

def _begin(r:md._RoutineBuilder)->None:r.emit(b'\x33\xFE\x54')

def _visit(r:md._RoutineBuilder,first,second)->None:
    r.jump_if_not_equal(2,2,'second')
    first();r.jump('finish')
    r.label('second');r.jump_if_not_equal(2,3,'finish');second()

def _director(pc:int,blocks:dict)->tuple[bytes,int]:
    r=md._RoutineBuilder(pc);_begin(r)
    r.emit(bytes.fromhex('f101800080008000801e80')+md._wait(30))
    def visit(parameter):
        offset=(parameter-2)*4
        r.jump_if_bit_clear(STATE,1<<(offset+BRIEFED),f'brief{parameter}')
        r.jump('finish');r.label(f'brief{parameter}')
        room._window(r,blocks[f'{parameter}_arrival'],1)
        room._window(r,blocks[f'{parameter}_welcome'])
        r.emit(set_var_bit(STATE,offset+BRIEFED))
    _visit(r,lambda:visit(2),lambda:visit(3))
    r.label('finish');r.emit(b'\xFE\x53');idle=r.pc
    r.label('idle');r.emit(md._wait());r.jump('idle')
    return r.finish(),idle

def _record(pc:int,blocks:dict,which:int)->bytes:
    r=md._RoutineBuilder(pc);_begin(r);r.emit(b'\x6F\xFF')
    def visit(parameter):
        bit=(parameter-2)*4+which;prefix=str(parameter)
        r.jump_if_bit_clear(STATE,1<<bit,f'read{parameter}')
        room._window(r,blocks[f'{prefix}_{"account" if which==ACCOUNT else "site"}_repeat'])
        r.jump('finish');r.label(f'read{parameter}')
        keys=('account','account_question','account_answer') if which==ACCOUNT else ('site','site_answer')
        for key in keys:room._window(r,blocks[f'{prefix}_{key}'],1 if key.endswith(('question','site_answer')) else None)
        r.emit(set_var_bit(STATE,bit))
    _visit(r,lambda:visit(2),lambda:visit(3))
    r.label('finish');r.emit(b'\xFE\x53\x00');return r.finish()

def _choice(r:md._RoutineBuilder,block:int)->None:
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS,r.pc)+md._wait())
    # Native A9 high/low nibbles delimit physical text rows, inclusively.
    # Row0 is blank; rows1..3 must expose all three existing branch results.
    r.emit(bytes.fromhex('fe0dfc80d2')+md._u16(block)+bytes.fromhex('00a9139c'))
    r.emit(md._wait_for_pad_release(md.PAD_MASK_CROSS,r.pc)+md._wait())

def _departure(pc:int,blocks:dict)->bytes:
    r=md._RoutineBuilder(pc);_begin(r)
    def visit(parameter):
        offset=(parameter-2)*4
        room._window(r,blocks['departure']);_choice(r,blocks['choice'])
        r.jump_if_not_equal(0x14,2,f'leave{parameter}')
        # This exact native mode1 returns to the same authored visit. It is
        # member selection, not normal File/Save or a fabricated checkpoint.
        r.emit(b'\x5A\xFE\xCF'+md._immediate(FIELD)+md._immediate(parameter)+bytes.fromhex('fe875b'))
        r.label(f'leave{parameter}');r.jump_if_not_equal(0x14,1,'finish')
        for bit in (ACCOUNT,SITE):r.jump_if_bit_clear(STATE,1<<(offset+bit),'pending')
        room._window(r,blocks['leave'],1);r.emit(set_var_bit(STATE,offset+DEPARTED))
        r.emit(b'\x5A'+NATIVE_HANDOFFS[parameter]+bytes.fromhex('fe875b'))
    _visit(r,lambda:visit(2),lambda:visit(3))
    r.jump('finish');r.label('pending');room._window(r,blocks['not_ready'])
    r.label('finish');r.emit(b'\xFE\x53\x00');return r.finish()

def _clone(source:bytes,contract:dict)->tuple[bytes,dict]:
    parts=[p.data for p in parse_field(source).parts];original=AtelScript(parts[5])
    if md._read_field_entry(parts[5],0)!=SOURCE_ENTRY:
        raise AnimaCampaignError('Original scholar-room arrival changed')
    # Entry2/3 preserve original618's prior kernel1932/2320 through mode1.
    # Relocate complete affected native party prefixes; no shifted old PCs.
    expanded=AtelScript(md._install_field_entry_additions(parts[5],
        [SOURCE_ENTRY,AUTHORED_ENTRY,AUTHORED_ENTRY],resume_pc=0x1F))
    editor=AtelScript(expanded.to_bytes());room._reset_scripts(editor)
    init=original.bytecode[8:0x11]+bytes.fromhex('754580fe4ffe9901')+NO_ENCOUNTERS+b'\x00'
    editor.append_and_repoint(0,0,init)
    for actor in range(1,12):room._retain(editor,expanded,actor,0,1)
    for actor in (*SCHOLARS,DOOR):room._retain(editor,original,actor,0)
    parts[7],blocks=_append_text(parts[7],contract['text'])
    routine,idle=_director(editor.bytecode_size,blocks)
    director=editor.append_and_repoint(0,1,routine)
    for actor,which in ((12,ACCOUNT),(13,SITE)):
        editor.append_and_repoint(actor,2,_record(editor.bytecode_size,blocks,which))
    for actor in (14,DOOR):editor.append_and_repoint(actor,2,_departure(editor.bytecode_size,blocks))
    parts[5]=editor.to_bytes()
    decoded,warnings=reachable_instructions(AuditScript(parts[5]),*load_native_metadata())
    if warnings:raise AnimaCampaignError(f'Incomplete archive script decode: {warnings}')
    globals_={v&~1 for ins in decoded.values() for _,v in variable_operands(ins) if v<0x400}
    if globals_-{STATE,2,0x14}:raise AnimaCampaignError(f'Unexpected archive global operands: {globals_}')
    return room._rebuild(source,parts,(5,7)),{'field':FIELD,'source_field':SOURCE_FIELD,
        'changed_components':[5,7],'blocks':blocks,'director_pc':director,'director_idle_pc':idle,
        'reachable_global_operands':sorted(globals_),'native_status_items_menu':True,
        'save_disabled_by_native_FE9901':True,'new_save_actor':False,'writes_word54':False,
        'source_camera_direction':0xFF,'camera_direction':2,
        'unsupported_entries_camera_direction':0xFF,
        'camera_acceptance':'manual r14 view qualified; revised automatic arrival pending',
        'entry_parameters':[2,3],'source_music':{'field':451,'pc':0x8E,'id':0x45}}

def prepare_anima_campaign(read:Callable[[int],bytes],*,donor_disc:Path,
        replacements:Mapping[int,bytes]|None=None)->tuple[dict[int,bytes],dict]:
    contract=json.loads(CONTRACT.read_text(encoding='utf-8'))
    if (contract.get('format')!='xenogears-anima-campaign-contract-v1'
            or contract.get('state',{}).get('word')!='03C8'
            or set(contract.get('owned_resources',()))!=OWNED_RESOURCES):
        raise AnimaCampaignError('Unsupported Anima contract')
    current=dict(replacements or {})
    if current.keys()&(OWNED_RESOURCES-{STORY_RESOURCE}):raise AnimaCampaignError('Anima targets overlap')
    with Path(donor_disc).open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=contract['donor_disc_sha256']:
            raise AnimaCampaignError('Anima requires checked USA Disc1 donor')
    donor=RetailDisc(donor_disc,1);field=contract['field']
    if (field.get('source_field')!=SOURCE_FIELD or field.get('target_field')!=FIELD
            or field.get('supported_entries')!=[2,3]
            or field.get('source_arrival')!={'x':-205,'z':0,'walkmesh':0,'camera':255,'actor_direction':2}
            or field.get('authored_arrival')!={'x':-205,'z':0,'walkmesh':0,'camera':2,'actor_direction':2}
            or [field[k]['resource']for k in('source_bundle','source_graphics','target_bundle','target_graphics')]
               !=[1536,1537,842,843]
            or contract['story'].get('native_handoffs')!={str(k):v.hex()for k,v in NATIVE_HANDOFFS.items()}):
        raise AnimaCampaignError('Anima source/target/handoff mapping changed')
    for record in contract['runtime_resources']:_checked(read(record['resource']),record,'Native Anima runtime')
    for key in ('source_bundle','source_graphics'):_checked(donor.read(field[key]['resource']),field[key],key)
    for key in ('target_bundle','target_graphics'):_checked(read(field[key]['resource']),field[key],key)
    _checked(donor.read(contract['music_source']['resource']),contract['music_source'],'Native Shevat music source')
    music=AtelScript(parse_field(donor.read(1508)).parts[5].data)
    if music.bytecode[0x8E:0x91]!=bytes.fromhex('754580'):
        raise AnimaCampaignError('Native Shevat music boundary changed')
    original=read(STORY_RESOURCE);_checked(original,contract['story']['source'],'Original Anima story')
    result,report=_clone(donor.read(1536),contract)
    story,story_report=_story(original,current.get(STORY_RESOURCE,original),contract['story'])
    current.update({842:result,843:donor.read(1537),STORY_RESOURCE:story})
    return current,{'format':'xenogears-anima-campaign-audit-v1','authorship':'Authored source-conscious record visits; not recovered developer content',
        'story':story_report,'room':report,'owned_resources':sorted(OWNED_RESOURCES),
        'allocated_resources':[],'private_state_words':[STATE],'normal_combat':True,
        'native_dungeons_services_and_alignments_preserved':True,
        'standalone_title_or_player_state_installed':False,'runtime_status':'untested'}
