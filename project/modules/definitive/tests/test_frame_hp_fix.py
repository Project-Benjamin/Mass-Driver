"""Actual native leaf comparisons for equipped Frame HP field repair."""
from pathlib import Path
import struct
import unittest

from modules.definitive import frame_hp_fix as fix
from modules.definitive.build import RetailDisc
from modules.definitive.cpu_audit import Machine
from modules.definitive.item_spell_audit import archive_members, decode_member
from modules.definitive import weight_fix
from shared.tools.xgfield import decompress_lzss

ROOT = Path(__file__).resolve()
while not (ROOT / 'project.py').exists():
    ROOT = ROOT.parent
STOP, STACK = 0x801FF100, 0x801FE000
MENU_BASE = 0x801C5000


class FrameHpFixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.discs = [RetailDisc(ROOT/f'Xenogears (Disc {n}).bin', n) for n in (1,2)]
        cls.original = cls.discs[0].read(2597)
        cls.patched = fix.patch_frame_hp_menu(cls.original)
        # Self-contained controlled CPU fixture with real retail action/part
        # tables. Actual captured-RAM/native-UI proof is a separate private
        # audit and is deliberately not a test-suite dependency.
        ram=bytearray(2*1024*1024)
        def put(p,value,size=4):ram[p&0x1FFFFF:(p&0x1FFFFF)+size]=int(value).to_bytes(size,'little')
        def payload(p,value):ram[p&0x1FFFFF:(p&0x1FFFFF)+len(value)]=value
        cls.context=0x80100000
        context,sub=0x80100200,0x80100100
        put(0x800625A0,context);put(context+0x330,cls.context);put(context+0x33C,sub)
        payload(sub+0x30,bytes([0,9,4]))
        members=[decode_member(x)for x in archive_members(cls.discs[0].read(2594),56)]
        put(cls.context+0x14,0x80110000);payload(0x80110000,members[19])
        for char in range(11):
            address=0x80120000+0x800*char
            put(cls.context+0x20+4*char,address);payload(address,members[3+char])
            p=0x8006D8A0+char*0xA4
            put(p+0x4C,427,2);put(p+0x4E,427,2);put(p+0x5B,13+char,1)
        for gear in range(17):
            address=0x80130000+0x800*gear
            put(cls.context+0x4C+4*gear,address);payload(address,members[22+gear])
        for char,gear,maxhp,fuel in [(0,1,17700,6600),(9,11,19000,6600),(4,13,20800,5400)]:
            put(0x8006D8A0+char*0xA4+0xA0,gear,1)
            put(0x801E9808+gear,char,1)
            p=0x8006DFAC+gear*0xA4
            payload(p+9,bytes([91,99,45]))
            put(p+0x4F,3,1);put(p+0x60,maxhp//2);put(p+0x64,maxhp)
            put(p+0x38,fuel,2);put(p+0x3A,fuel,2)
        cls.ram=bytes(ram)
        cls.gear1row=0x80130000+0x800+0x5C8

    def machine(self, patched=True):
        m = Machine(self.ram, 0x80000000)
        m.write(MENU_BASE, self.patched if patched else self.original)
        m.reg('sp',STACK)
        m.reg('ra',STOP)
        return m

    def put(self,m,p,value,size=4):
        m.write(p,int(value).to_bytes(size,'little'))

    def test_all_eight_exact_copies_and_fail_closed_guards(self):
        for disc in self.discs:
            output,receipt=fix.build_frame_hp_replacements(disc.read,{12345:b'previous restoration'})
            self.assertEqual(output[12345],b'previous restoration')
            self.assertEqual(len(receipt['copies']),4)
            for cid in fix.RESOURCES:
                source=decompress_lzss(disc.read(cid),fix.SIZE).data if cid==39 else disc.read(cid)
                actual=decompress_lzss(output[cid],int.from_bytes(output[cid][:4],'little')).data[:fix.SIZE] if cid==39 else output[cid]
                self.assertEqual(len(source),len(actual))
                self.assertEqual(actual,self.patched)
                self.assertEqual(source[:fix.HEAL_OFFSET],actual[:fix.HEAL_OFFSET])
                self.assertEqual(source[fix.HEAL_OFFSET+fix.HEAL_SIZE:fix.COST_OFFSET],actual[fix.HEAL_OFFSET+fix.HEAL_SIZE:fix.COST_OFFSET])
                self.assertEqual(source[fix.COST_OFFSET+fix.COST_SIZE:],actual[fix.COST_OFFSET+fix.COST_SIZE:])
        for value in [self.original[:-1],self.patched]:
            with self.assertRaises(fix.FrameHpFixError):fix.patch_frame_hp_menu(value)
        for offset in [0,fix.HEAL_OFFSET,fix.HEAL_OFFSET+100,fix.COST_OFFSET,fix.SIZE-1]:
            bad=bytearray(self.original);bad[offset]^=1
            with self.assertRaises(fix.FrameHpFixError):fix.patch_frame_hp_menu(bytes(bad))
        with self.assertRaises(fix.FrameHpFixError):
            fix.build_frame_hp_replacements(self.discs[0].read,{2597:self.patched})

    def test_exact_existing_weight_composition_preserves_every_prior_repair(self):
        for disc in self.discs:
            previous,_=weight_fix.build_weight_replacements(disc.read)
            previous[12345]=b'prior unrelated patch'
            actual,receipt=fix.build_frame_hp_replacements(disc.read,previous)
            self.assertEqual(actual[12345],previous[12345])
            self.assertTrue(all(row['weight_composed']for row in receipt['copies']))
            for cid in fix.RESOURCES:
                code=decompress_lzss(actual[cid],int.from_bytes(actual[cid][:4],'little')).data[:fix.SIZE]if cid==39 else actual[cid]
                self.assertEqual(code[weight_fix.GAIN_START:weight_fix.GAIN_END],weight_fix.GAIN_AFTER)
                self.assertEqual(code[fix.HEAL_OFFSET:fix.HEAL_OFFSET+fix.HEAL_SIZE],fix.HEAL_CODE)
                self.assertEqual(code[fix.COST_OFFSET:fix.COST_OFFSET+fix.COST_SIZE],fix.COST_CODE)
                with self.assertRaises(fix.FrameHpFixError):fix.build_frame_hp_replacements(disc.read,{cid:actual[cid]})
                bad=bytearray(previous[cid]);bad[len(bad)//2]^=1
                with self.assertRaises(fix.FrameHpFixError):fix.build_frame_hp_replacements(disc.read,{cid:bytes(bad)})
        with self.assertRaises(weight_fix.WeightFixError):weight_fix.patch_menu(self.patched)

    def test_r3000_load_and_hi_lo_delay_safety(self):
        def reads(word):
            op,rs,rt,fun=word>>26,(word>>21)&31,(word>>16)&31,word&63
            if op==0:
                if fun in (0,2,3):return {rt}
                if fun in (8,9,17,19):return {rs}
                if fun in (16,18):return set()
                return {rs,rt}
            if op in (2,3,15):return set()
            if op in (4,5)or 40<=op<=46:return {rs,rt}
            return {rs}
        for base,code in [(MENU_BASE+fix.HEAL_OFFSET,fix.HEAL_CODE),(MENU_BASE+fix.COST_OFFSET,fix.COST_CODE)]:
            words=struct.unpack(f'<{len(code)//4}I',code)
            for index,word in enumerate(words):
                op,rt,fun=word>>26,(word>>16)&31,word&63
                if op in (32,33,34,35,36,37,38)and rt:
                    self.assertNotIn(rt,reads(words[index+1]),f'load delay at {base+index*4:08X}')
                if op==0 and fun in (16,18):
                    for following in words[index+1:index+3]:
                        self.assertFalse(following>>26==0 and following&63 in (17,19,24,25,26,27),f'HI/LO read hazard at {base+index*4:08X}')
                if op in (1,4,5,6,7):
                    offset=word&0xFFFF
                    if offset&0x8000:offset-=0x10000
                    self.assertTrue(0<=index+1+offset<len(words))
                if op in (2,3):
                    target=((word&0x3FFFFFF)<<2)|(base&0xF0000000)
                    self.assertTrue(base<=target<base+len(code))

    def test_native_battle_tiers_field_cost_and_hp_cap(self):
        # All five original single-part tiers, combined parts, zero/overflow
        # boundaries, legal maxHPs and integer-rounding controls.
        gear=0x8006DFAC+0xA4
        for tier in (0,1,3,5,7,9,8,15,27):
            for maxhp in (0,1,9,10,11,17700,17709,20800,99999):
                for hp in sorted({0,maxhp//2,max(0,maxhp-1),maxhp}):
                    with self.subTest(tier=tier,maxhp=maxhp,hp=hp):
                        m=self.machine()
                        self.put(m,gear+0x4F,tier,1)
                        self.put(m,gear+0x64,maxhp)
                        self.put(m,gear+0x60,hp)
                        before=m.read(0x8006D8A0,11*0xA4)
                        gears=m.read(0x8006DFAC,20*0xA4)
                        inventory=m.read(0x8006F5C4,300)
                        m.reg('a0',self.context);m.reg('a1',1)
                        m.run(MENU_BASE+fix.COST_OFFSET,STOP,max_instructions=200)
                        cost=int.from_bytes(m.read(self.gear1row+0x24,2),'little')
                        native_cost=((((maxhp//10)*tier*2//9)&0xFFFF)//10)*10
                        self.assertEqual(cost,native_cost)
                        self.assertEqual(m.read(0x8006DFAC,20*0xA4),gears)
                        m.reg('sp',STACK);m.reg('ra',STOP)
                        m.reg('a0',self.context);m.reg('a1',0);m.reg('a2',0);m.reg('a3',37)
                        self.put(m,STACK+0x10,2,1)
                        m.run(MENU_BASE+fix.HEAL_OFFSET,STOP,max_instructions=200)
                        self.assertEqual(int.from_bytes(m.read(gear+0x60,4),'little'),min(maxhp,hp+maxhp*tier//10))
                        actual=m.read(0x8006DFAC,20*0xA4)
                        self.assertTrue(all(a==b for i,(a,b)in enumerate(zip(gears,actual)) if not 0xA4+0x60<=i<0xA4+0x64))
                        self.assertEqual(m.read(0x8006D8A0,11*0xA4),before)
                        self.assertEqual(m.read(0x8006F5C4,300),inventory)

    def test_original_character_ether_results_and_records_unchanged(self):
        # Compare both actual leaf functions, not a model that mirrors the new
        # assembler. Cross-targets, all native character Ether rows, full HP,
        # low HP, u8 argument masking and the original u16 wrap are covered.
        for caster,target in [(0,9),(9,0),(4,4),(1,0),(10,5)]:
            for slot in range(22,38):
                for hp in (0,998,65530):
                    old,new=self.machine(False),self.machine(True)
                    p=0x8006D8A0+target*0xA4
                    for m in (old,new):
                        self.put(m,p+0x4C,hp,2);self.put(m,p+0x4E,999,2)
                        m.reg('a0',self.context);m.reg('a1',caster|0x100)
                        m.reg('a2',target|0x200);m.reg('a3',slot|0x300)
                        self.put(m,STACK+0x10,0)
                        m.run(MENU_BASE+fix.HEAL_OFFSET,STOP,max_instructions=300)
                    for address,size in [(0x8006D8A0,11*0xA4),(0x8006DFAC,20*0xA4),(0x8006F5C4,300)]:
                        self.assertEqual(old.read(address,size),new.read(address,size),(caster,target,slot,hp))
                    self.assertEqual(old.reg('v0'),new.reg('v0'))

    def test_all_five_frame_parts_native_builder_then_repaired_consumers(self):
        # Full native accessory consumer establishes +4F from the real row;
        # healing/cost then consume that record without changing held parts.
        for item,tier in [(90,1),(91,3),(92,5),(93,7),(94,9)]:
            m=self.machine();gear=0x8006DFAC+0xA4
            self.put(m,gear+9,item,1)
            self.put(m,gear+0x60,1000)
            m.reg('a0',self.context);m.reg('a1',1)
            m.run(0x801E433C,STOP,max_instructions=4000)
            self.assertEqual(m.read(gear+0x4F,1)[0],tier)
            m.reg('sp',STACK);m.reg('ra',STOP)
            m.reg('a0',self.context);m.reg('a1',1)
            m.run(MENU_BASE+fix.COST_OFFSET,STOP,max_instructions=200)
            self.assertEqual(int.from_bytes(m.read(self.gear1row+0x24,2),'little'),[390,1180,1960,2750,3540][[1,3,5,7,9].index(tier)])
            m.reg('sp',STACK);m.reg('ra',STOP)
            m.reg('a0',self.context);m.reg('a1',0);m.reg('a2',0);m.reg('a3',37)
            self.put(m,STACK+0x10,2,1)
            m.run(MENU_BASE+fix.HEAL_OFFSET,STOP,max_instructions=200)
            self.assertEqual(int.from_bytes(m.read(gear+0x60,4),'little'),1000+1770*tier)
            self.assertEqual(m.read(gear+9,1)[0],item)

    def test_three_native_pilot_slots_fuel_gate_and_charge_consume_new_cost(self):
        for party_slot,pilot,gear,maxhp in [(0,0,1,17700),(1,9,11,19000),(2,4,13,20800)]:
            for tier in (1,3,5,7,9):
                m=self.machine();record=0x8006DFAC+gear*0xA4
                self.put(m,record+0x4F,tier,1)
                row=0x80130000+0x800*gear+0x5C8
                m.reg('a0',self.context);m.reg('a1',gear)
                m.run(MENU_BASE+fix.COST_OFFSET,STOP,max_instructions=200)
                cost=int.from_bytes(m.read(row+0x24,2),'little')
                self.assertEqual(cost,((((maxhp//10)*tier*2//9)&0xFFFF)//10)*10)
                # Unchanged native caller refuses fuel below the newly built
                # cost; the original successful-use block deducts that cost.
                for fuel in (cost-1,cost,cost+1000):
                    self.put(m,record+0x38,fuel,2)
                    m.reg('s5',party_slot);m.reg('s4',1);m.reg('fp',row)
                    m.run(0x801DDAC4,0x801DDB44,max_instructions=100)
                    self.assertEqual(m.reg('s4'),int(fuel>=cost))
                self.put(m,record+0x38,6000,2)
                m.reg('s5',party_slot);m.reg('fp',row)
                m.run(0x801DDD94,0x801DDE18,max_instructions=100)
                self.assertEqual(int.from_bytes(m.read(record+0x38,2),'little'),6000-cost)


if __name__=='__main__':unittest.main()
