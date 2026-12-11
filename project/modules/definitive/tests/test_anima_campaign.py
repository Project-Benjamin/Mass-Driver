"""Anima source/control/state contracts; VM checks are not rendering or I/O QA."""
from pathlib import Path
import hashlib,json,struct,unittest
from unittest.mock import patch
from modules.definitive import anima_campaign as campaign
from modules.definitive.build import RetailDisc
from modules.definitive.dialogue import retail_blocks
from modules.definitive.tests.test_nisan_campaign import NisanVM
from modules.mass_driver import build as md
from shared.tools.xgatel import (AtelScript as AuditScript,load_native_metadata,
                                reachable_instructions,variable_operands)
from shared.tools.xgdialog import parse_dialogue
from shared.tools.xgfield import parse_field,decompress_lzss
from shared.tools.xgscript import AtelScript

ROOT=Path(__file__).resolve().parents[3]
DISCS=[ROOT/f'Xenogears (Disc {n}).bin'for n in(1,2)]

class AnimaVM(NisanVM):
    """Independent emitted-control model. Native menus are requests, not mocks."""
    def __init__(self,script,state=None):
        super().__init__(script)
        if state is not None:self.state=bytearray(state)
        self.controls=True;self.menu=None
    def execute(self,pc,*,stop=(),limit=2500):
        for _ in range(limit):
            if pc in stop:return pc
            c=self.code;op=c[pc]
            if op in (0,0x5B):return pc
            if op==1:pc=struct.unpack_from('<H',c,pc+1)[0]
            elif op==2:
                left,right,target=(struct.unpack_from('<H',c,pc+a)[0]for a in(1,3,6));mode=c[pc+5]
                self.assert_mode(mode);yes=self.word(left)==right if mode==0x40 else bool(self.word(left)&right)
                pc=pc+8 if yes else target
            elif op==0x3A:
                word,bit=struct.unpack_from('<HH',c,pc+1);self.word(word,self.word(word)|(1<<bit));pc+=6
            elif op==0x31:pc=struct.unpack_from('<H',c,pc+3)[0]
            elif op in (0x26,0x75):pc+=3
            elif op in (0xF5,0xD2):self.dialogue.append(struct.unpack_from('<H',c,pc+1)[0]);pc+=4
            elif op==0xFC:self.dialogue.append(struct.unpack_from('<H',c,pc+2)[0]);pc+=5
            elif op==0xA9:
                first,last=c[pc+1]>>4,c[pc+1]&15
                # Native A9 constrains the number of reachable results. Zero
                # models cancellation; positive values must be actual rows.
                if self.choice and not 1<=self.choice<=last-first+1:
                    raise AssertionError('Choice is unreachable in native menu rows')
                self.word(0x14,self.choice);pc+=2
            elif op==0xF1:pc+=11
            elif op==0x6F:pc+=2
            elif op==0xFE:
                ext=c[pc+1]
                if ext in (0x53,0x54):self.controls=ext==0x53;pc+=2
                elif ext==0x0D:pc+=4
                elif ext==0xCF:
                    self.menu=(1,*(v&0x7FFF for v in struct.unpack_from('<HH',c,pc+2)));return pc
                else:raise AssertionError(f'Unexpected archive extension{ext:02X}')
            elif op in (0x33,0x9C,0x5A):pc+=1
            else:raise AssertionError(f'Unexpected archive instruction{op:02X}')
        raise AssertionError('Archive routine did not yield/finish')

class AnimaCampaignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not all(p.is_file()for p in DISCS):raise unittest.SkipTest('Checked retail discs required')
        cls.d1,cls.d2=RetailDisc(DISCS[0],1),RetailDisc(DISCS[1],2)
        cls.contract=json.loads(campaign.CONTRACT.read_text())
        cls.output,cls.audit=campaign.prepare_anima_campaign(cls.d2.read,donor_disc=DISCS[0])
        cls.room=parse_field(cls.output[842]);cls.script=AtelScript(cls.room.parts[5].data)
        cls.blocks=cls.audit['room']['blocks'];cls.idle=cls.audit['room']['director_idle_pc']
    def vm(self,entry=2,state=0):
        v=AnimaVM(self.room.parts[5].data);v.word(2,entry);v.word(campaign.STATE,state)
        v.word(0,0x107 if entry==2 else 0x119);v.word(0x248,4);v.word(0x54,0x4567)
        v.writes.clear();return v
    def run_actor(self,v,actor,slot=2):return v.execute(self.script.get_script_pointer(actor,slot))
    def assert_records_preserved(self,v,before):
        self.assertEqual(v.state[:0x1930],before[:0x1930])
        self.assertEqual(v.state[0x1D30:],before[0x1D30:])
        self.assertEqual(v.word(0x54),0x4567);self.assertEqual(v.word(0x248),4)

    def test_exact_assets_graphics_and_no_additional_services_or_allocations(self):
        self.assertEqual(set(self.output),{842,843,1842})
        self.assertEqual(self.output[843],self.d1.read(1537))
        old=parse_field(self.d1.read(1536));new=self.room
        for n in range(9):
            if n not in (5,7):self.assertEqual(old.parts[n].data,new.parts[n].data)
        a,b=parse_dialogue(old.parts[7].data).blocks,parse_dialogue(new.parts[7].data).blocks
        self.assertEqual([p.payload for p in b[:len(a)]],[p.payload for p in a])
        for p in range(4):
            expected=campaign.SOURCE_ENTRY if p in(0,1)else campaign.AUTHORED_ENTRY
            self.assertEqual(md._read_field_entry(self.script.to_bytes(),p),expected)
        self.assertEqual(len({self.d2.entries[cid-5].sector for cid in(842,843)}),2)
        self.assertEqual(self.d2.read(842),b"It's CDMAKE Dummy !\r\n\r\n ")
        self.assertEqual(self.audit['runtime_status'],'untested')
        self.assertEqual(self.audit['allocated_resources'],[])
        # No aliases to any new Save, shop, repair or battle handler.
        decoded,w=reachable_instructions(AuditScript(self.script.to_bytes()),*load_native_metadata())
        self.assertFalse(w)
        self.assertFalse([i for i in decoded.values()if i.extended_opcode in(0x50,0x55,0x57,0x59,0x5A,0xA4)])
        self.assertEqual({v&~1 for i in decoded.values()for _,v in variable_operands(i)if v<0x400},{2,0x14,0x3C8})
        init=self.script.bytecode[self.script.get_script_pointer(0,0):]
        self.assertIn(bytes.fromhex('fe4ffe9901'),init)

    def test_source_arrival_and_supported_cameras_preserve_all_other_entry_operands(self):
        old=parse_field(self.d1.read(1536)).parts[5].data
        native=md._read_field_entry(old,0)
        self.assertEqual(native,campaign.SOURCE_ENTRY)
        self.assertEqual(native.camera_direction,255)
        for parameter in range(4):
            arrival=md._read_field_entry(self.script.to_bytes(),parameter)
            self.assertEqual((arrival.x,arrival.z,arrival.walkmesh,arrival.actor_direction),
                (native.x,native.z,native.walkmesh,native.actor_direction))
            self.assertEqual(arrival.camera_direction,255 if parameter<2 else 2)
        self.assertEqual(self.audit['room']['camera_direction'],2)
        self.assertEqual(self.audit['room']['source_camera_direction'],255)
        self.assertEqual(self.audit['room']['unsupported_entries_camera_direction'],255)
        for key in('source_arrival','authored_arrival'):
            bad=json.loads(json.dumps(self.contract));bad['field'][key]['camera']^=1
            with patch.object(campaign,'CONTRACT') as contract:
                contract.read_text.return_value=json.dumps(bad)
                with self.assertRaises(campaign.AnimaCampaignError):
                    campaign.prepare_anima_campaign(self.d2.read,donor_disc=DISCS[0])

    def test_native_choice_rows_match_visible_labels_and_three_distinct_results(self):
        # The guarded original consumer stores first=operand>>4 and
        # count=(operand&15)-first+1. This caught r14's A912/3-line mismatch,
        # which unrestricted injected VM choices had incorrectly hidden.
        for disc in(self.d1,self.d2):
            packed=disc.read(36)
            overlay=decompress_lzss(packed+bytes(64),int.from_bytes(packed[:4],'little')).data
            self.assertEqual(hashlib.sha256(overlay).hexdigest(),
                '38a1ce829a6f094c505f67143d6ace2d328418c65425a7383991179467e1fdfc')
            self.assertEqual(struct.unpack_from('<I',overlay,0x3E7B0+0xA9*4)[0],0x8009BC98)
            at=0x8009BC98-0x8006FAF0
            self.assertEqual(hashlib.sha256(overlay[at:at+0x1C0]).hexdigest(),
                'd71df3d6e2e5ee447c8f822003a8a3601ca84806ec03bc108d96215096e46e51')
        block=parse_dialogue(self.room.parts[7].data).blocks[self.blocks['choice']]
        rows=block.text.removesuffix('<Close>').split('\n')
        self.assertEqual(rows,['','Depart','Change members','Not yet'])
        decoded,w=reachable_instructions(AuditScript(self.script.to_bytes()),*load_native_metadata())
        self.assertFalse(w)
        menus=[i for i in decoded.values()if i.opcode==0xA9]
        self.assertEqual(len(menus),4) # Two visits, scholar and door.
        for ins in menus:
            first,last=ins.raw[1]>>4,ins.raw[1]&15
            self.assertEqual(rows[first:last+1],['Depart','Change members','Not yet'])
            self.assertEqual(last-first+1,3)
        for entry in(2,3):
            for actor in(14,15):
                for choice,expected in((1,(1,628 if entry==2 else 641,0)),
                                      (2,(1,118,entry)),(3,None)):
                    v=self.vm(entry,0xA5FF);v.choice=choice
                    self.run_actor(v,actor)
                    self.assertEqual(v.menu,expected)
                    if choice==3:self.assertTrue(v.controls)
        # Preserve the actual failed row range as a negative control rather
        # than granting an impossible third choice to the r14 implementation.
        broken=AtelScript(self.script.to_bytes())
        for ins in menus:broken=campaign.room._patch(broken,ins.pc+1,b'\x13',b'\x12')
        v=AnimaVM(broken.to_bytes());v.word(2,2);v.word(campaign.STATE,3);v.choice=3
        with self.assertRaisesRegex(AssertionError,'unreachable'):
            v.execute(broken.get_script_pointer(14,2))

    def test_original_party_and_scholars_retain_native_initialization(self):
        old=AtelScript(parse_field(self.d1.read(1536)).parts[5].data)
        for actor in range(1,12):
            for slot in(0,1):
                a,b=old.get_script_pointer(actor,slot),self.script.get_script_pointer(actor,slot)
                length=8 if slot==0 else 2
                self.assertEqual(self.script.bytecode[b:b+length],old.bytecode[a:a+length])
        for actor in(12,13,14,15):
            self.assertEqual(self.script.get_script_pointer(actor,0),old.get_script_pointer(actor,0))

    def test_all_256_states_arrival_releases_control_and_stays_idle_on_reentry(self):
        for entry in(2,3):
            bit=1<<((entry-2)*4+campaign.BRIEFED)
            for low in range(256):
                v=self.vm(entry,0xA500|low);before=bytes(v.state)
                v.execute(self.script.get_script_pointer(0,1),stop=(self.idle,))
                self.assertTrue(v.controls);self.assertIsNone(v.menu)
                self.assertEqual(v.word(campaign.STATE),(0xA500|low)|bit)
                self.assertEqual(len(v.dialogue),0 if low&bit else 2)
                self.assert_records_preserved(v,before)
                # A new native field init must not reset persistent progress.
                again=AnimaVM(self.room.parts[5].data,v.state);again.execute(self.script.get_script_pointer(0,1),stop=(self.idle,))
                self.assertTrue(again.controls);self.assertFalse(again.dialogue)
        self.assertEqual(self.script.bytecode[self.idle],0x26)
        self.assertEqual(self.script.bytecode[self.idle+3:self.idle+6],md._jump(self.idle))

    def test_all_states_both_read_orders_and_repeat_dialogue_preserve_other_bits(self):
        for entry in(2,3):
            mask=3<<((entry-2)*4)
            for low in range(256):
                for order in((12,13),(13,12)):
                    v=self.vm(entry,0xA500|low);before=bytes(v.state)
                    for actor in order:self.run_actor(v,actor);self.assertTrue(v.controls)
                    self.assertEqual(v.word(campaign.STATE),(0xA500|low)|mask)
                    for actor,name in((12,'account_repeat'),(13,'site_repeat')):
                        v.dialogue.clear();self.run_actor(v,actor)
                        self.assertEqual(v.dialogue,[self.blocks[f'{entry}_{name}']])
                    self.assert_records_preserved(v,before)

    def test_all_states_premature_depart_decline_cancel_and_exact_native_handoffs(self):
        for entry in(2,3):
            offset=(entry-2)*4;ready=3<<offset;departed=1<<(offset+3)
            for low in range(256):
                for choice in(0,1,2,3):
                    v=self.vm(entry,0xA500|low);v.choice=choice;before=bytes(v.state)
                    self.run_actor(v,14)
                    accepted=low&ready==ready and choice==1
                    members=choice==2
                    self.assertEqual(v.word(campaign.STATE),(0xA500|low)|(departed if accepted else 0))
                    self.assertEqual(v.menu,(1,628 if entry==2 else 641,0)if accepted else(1,118,entry)if members else None)
                    if not accepted and not members:self.assertTrue(v.controls)
                    self.assert_records_preserved(v,before)
            self.assertIn(campaign.NATIVE_HANDOFFS[entry],self.script.bytecode)

    def test_member_reload_mid_objective_keeps_facts_and_door_matches_scholar(self):
        for entry in(2,3):
            for first in(12,13):
                v=self.vm(entry,0xA500);self.run_actor(v,first)
                v.choice=2;self.run_actor(v,14);self.assertEqual(v.menu,(1,118,entry))
                # Model only the persistent-state handoff, not native UI/IO.
                reloaded=AnimaVM(self.room.parts[5].data,v.state)
                reloaded.execute(self.script.get_script_pointer(0,1),stop=(self.idle,))
                self.assertEqual(reloaded.word(campaign.STATE)&(3<<((entry-2)*4)),1<<((entry-2)*4+(first-12)))
                self.run_actor(reloaded,25-first);self.assertTrue(reloaded.controls)
                reloaded.choice=2;self.run_actor(reloaded,15)
                self.assertEqual(reloaded.menu,(1,118,entry));self.assertEqual(reloaded.word(0x54),0x4567)

    def test_unsupported_entry_cannot_depart_or_set_progress(self):
        for entry in(0,1,4,0xFFFF):
            v=self.vm(entry,0xA500);before=bytes(v.state)
            v.execute(self.script.get_script_pointer(0,1),stop=(self.idle,))
            for actor in(12,13,14,15):self.run_actor(v,actor)
            self.assertEqual(bytes(v.state),before);self.assertTrue(v.controls);self.assertIsNone(v.menu)

    def test_exact_sixteen_prior_bundles_only_four_existing_edit_sites(self):
        original=self.d2.read(1842);variants=campaign._prior_variants(original)
        self.assertEqual(len(variants),16)
        # Actual canonical generator above; memoize only this expensive pure
        # derivation while validating each complete known/foreign input.
        with patch.object(campaign,'_prior_variants',return_value=variants):
            for kind,data in variants.items():
                result,_=campaign._story(original,data,self.contract['story'])
                reused,_=campaign._story(original,data,self.contract['story'],prior_variants=variants)
                self.assertEqual(reused,result)
                old,new=parse_field(data),parse_field(result)
                for n in range(9):
                    if n!=5:self.assertEqual(old.parts[n].data,new.parts[n].data)
                a,b=AtelScript(old.parts[5].data),AtelScript(new.parts[5].data)
                expected=bytearray(a.to_bytes())
                for slot in(7,9):struct.pack_into('<H',expected,0x84+29*64+slot*2,b.get_script_pointer(29,slot))
                for pc,param in((0x8A7,2),(0x9BC,3)):
                    expected[a.bytecode_offset+pc:a.bytecode_offset+pc+6]=md._change_field(118,param)+b'\x5B'
                self.assertEqual(b.to_bytes()[:len(expected)],expected)
                self.assertEqual(b.bytecode[0x86C:0x86F],bytes.fromhex('091d27'))
                self.assertEqual(b.bytecode[0x97B:0x97E],bytes.fromhex('091d29'))
                self.assertEqual(b.bytecode[0x1C8A:0x1CAB],a.bytecode[0x1C8A:0x1CAB])
                for foreign in(data+b'\0',data[:-1]+bytes((data[-1]^1,))):
                    with self.assertRaises(campaign.AnimaCampaignError):campaign._story(original,foreign,self.contract['story'])
        missing=dict(variants);missing.pop(next(iter(missing)))
        with self.assertRaises(campaign.AnimaCampaignError):
            campaign._story(original,original,self.contract['story'],prior_variants=missing)

    def test_source_claim_pins_and_preserved_native_outcomes(self):
        original=self.d2.read(1842);blocks=retail_blocks(parse_field(original).parts[7].data)
        for pin in self.contract['story']['source_dialogue']:
            b=blocks[pin['block']];self.assertEqual(b.text,pin['text'])
            self.assertEqual(hashlib.sha256(b.payload).hexdigest(),pin['payload_sha256'])
        self.assertIn('last known Relic',blocks[17].text.replace('<Delay:5>','').replace('\n',' '))
        self.assertIn('first\ncivilization on our planet',blocks[19].text)
        self.assertFalse(set(self.output)&{1152,1862,1863,1878,1882,1886,1888,1906})
        for cid in(1152,1862,1878,1882,1886,1888,1906):self.assertNotIn(cid,self.output)
        for conflict in({842:b'foreign'},{843:b'foreign'},{1842:b'foreign'}):
            with self.assertRaises((campaign.AnimaCampaignError,ValueError)):
                campaign.prepare_anima_campaign(self.d2.read,donor_disc=DISCS[0],replacements=conflict)

if __name__=='__main__':unittest.main()
