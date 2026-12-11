"""Execute the authored weight helpers and native battle/item paths."""
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import struct
import unittest

from modules.definitive import body_weight as weight, deus_fix, mechanics, weight_fix
from modules.definitive.build import RetailDisc
from modules.definitive.cpu_audit import Machine
from modules.definitive.item_spell_audit import archive_members, decode_member, record_rows
from modules.definitive.restoration import build_restoration_replacements
from shared.tools import xgbattle_weight as legacy

ROOT = Path(__file__).resolve().parents[3]


def signed(value):
    return value if value < 0x80000000 else value - 0x100000000


class DelayMachine:
    """Bounded R3000A execution with actual load/branch and HI/LO hazards.

    This models only the inserted helper and its two hook instructions. Full
    native battle/item/initializer functions are executed separately in Unicorn.
    """
    def __init__(self, decoded):
        self.code = decoded
        self.reg = [0] + [0x10100000 + i * 0x101 for i in range(1, 32)]
        self.mem = {}
        self.writes = {}
        self.lo = self.hi = 0

    def read(self, address, size):
        return int.from_bytes(bytes(self.mem.get(address + i,
            self.code[address + i - weight.BASE]
            if weight.BASE <= address + i < weight.BASE + len(self.code) else 0)
            for i in range(size)), 'little')

    def put(self, address, value, size=4, *, initial=True):
        for i in range(size):
            self.mem[address + i] = value >> (8 * i) & 255
            if not initial:
                self.writes[address + i] = self.mem[address + i]

    def run(self, start, stops):
        pc, branch, load, gap = start, None, None, 0
        for _ in range(200):
            if pc in stops and branch is None:
                return pc
            old_branch, old_load = branch, load
            branch = load = None
            word = self.read(pc, 4)
            op, rs, rt, rd = word >> 26, word >> 21 & 31, word >> 16 & 31, word >> 11 & 31
            immediate = word & 0xFFFF
            simm = immediate - 65536 if immediate & 0x8000 else immediate
            changes = {}
            new_gap = None

            def reg(index):
                if old_load is not None and old_load[0] == index and index:
                    raise AssertionError(f'R3000A load delay violated at {pc:08X}, register {index}')
                return self.reg[index]

            if not word:
                pass
            elif op == 0:
                function = word & 63
                if function == 0x21:
                    changes[rd] = reg(rs) + reg(rt)
                elif function == 0x23:
                    changes[rd] = reg(rs) - reg(rt)
                elif function == 0:
                    changes[rd] = reg(rt) << (word >> 6 & 31)
                elif function == 8:
                    branch = reg(rs)
                elif function in (0x19, 0x1A, 0x1B):
                    if gap:
                        raise AssertionError(f'R3000A MFLO-to-multiply/divide hazard at {pc:08X}')
                    left, right = reg(rs), reg(rt)
                    if function == 0x19:
                        product = left * right
                        self.lo, self.hi = product & 0xFFFFFFFF, product >> 32
                    else:
                        if function == 0x1A:
                            left, right = signed(left), signed(right)
                        if right == 0:
                            raise AssertionError('Injected division by zero')
                        quotient = abs(left) // abs(right) * (-1 if (left < 0) != (right < 0) else 1)
                        self.lo = quotient & 0xFFFFFFFF
                        self.hi = (left - quotient * right) & 0xFFFFFFFF
                elif function == 0x12:
                    changes[rd] = self.lo
                    new_gap = 2
                else:
                    raise AssertionError(f'Unsupported helper SPECIAL {word:08X}')
            elif op in (2, 3):
                branch = (pc + 4 & 0xF0000000) | (word & 0x03FFFFFF) << 2
                if op == 3:
                    changes[31] = pc + 8
            elif op in (4, 5):
                equal = reg(rs) == reg(rt)
                branch = pc + 4 + simm * 4 if equal == (op == 4) else pc + 8
            elif op in (9, 0xA, 0xB, 0xC, 0xD):
                value = reg(rs)
                changes[rt] = (value + simm if op == 9 else int(signed(value) < simm) if op == 0xA
                               else int(value < (simm & 0xFFFFFFFF)) if op == 0xB
                               else value & immediate if op == 0xC else value | immediate)
            elif op == 0xF:
                changes[rt] = immediate << 16
            elif op in (0x23, 0x24):
                load = (rt, self.read((reg(rs) + simm) & 0xFFFFFFFF, 4 if op == 0x23 else 1))
            else:
                raise AssertionError(f'Unsupported helper instruction {word:08X} at {pc:08X}')
            if old_load is not None and old_load[0] not in changes:
                self.reg[old_load[0]] = old_load[1]
            for index, value in changes.items():
                self.reg[index] = value & 0xFFFFFFFF
            self.reg[0] = 0
            gap = new_gap if new_gap is not None else max(0, gap - 1)
            pc = old_branch if old_branch is not None else pc + 4
        raise AssertionError('Weight helper did not reach its native continuation')


@unittest.skipUnless((ROOT / 'Xenogears (Disc 1).bin').is_file(), 'Configured USA retail media required')
class BodyWeightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readers = [RetailDisc(ROOT / f'Xenogears (Disc {disc}).bin', disc) for disc in (1, 2)]
        cls.source = cls.readers[0]
        cls.original = weight._decode(cls.source.read(38))
        cls.patched, cls.report = weight.patch_decoded_battle_overlay(cls.original)
        cls.initial = cls.source.read(2595)
        cls.records = [cls.initial[0x26C + c * 0xA4:0x26C + (c + 1) * 0xA4] for c in range(11)]

    def require_cpu(self):
        if importlib.util.find_spec('unicorn') is None:
            self.skipTest('Optional native CPU audit requires Unicorn')

    def delay_machine(self, character, slot, mutable, tenths, attack=100, *, gear=False):
        machine = DelayMachine(self.patched)
        pointer = 0x80100000 + slot * 0x170
        machine.put(0x800C34B0, 0x80100000)
        machine.put(weight.BATTLE_CHARACTER_IDS + slot, character, 1)
        machine.put(pointer + 0x15A, 0x80 if gear else 0, 1)
        machine.put(pointer + 0x58, attack, 1)
        machine.put(pointer + 0x78, mutable, 1)
        machine.put(pointer + 0x79, tenths, 1)
        return machine, pointer

    def test_all_native_starting_weights_and_alternate_forms_are_neutral_on_both_discs(self):
        for reader in self.readers:
            initial = reader.read(2595)
            for character in range(11):
                record = initial[0x26C + character * 0xA4:0x26C + (character + 1) * 0xA4]
                self.assertEqual(tuple(record[0x77:0x7A]), (weight.BASELINE_FIXED[character], weight.BASELINE_MUTABLE[character], 0))
                self.assertEqual(weight.delta_tenths(character, record), 0)
                for attack in (0, 1, 10, 100, 255):
                    self.assertEqual(weight.scale_physical_attack(attack, character, record), attack)
                for base in (5, 40, 80, 156, 165):
                    self.assertEqual(weight.adjust_atb_ticks(base, character, record), base)

    def test_actual_hook_execution_covers_all_characters_slots_items_fraction_and_extremes(self):
        count = 0
        for character in range(11):
            baseline = weight.BASELINE_MUTABLE[character]
            weights = sorted({0, 1, 200, 255, baseline, baseline - 4, baseline - 2, baseline + 2, baseline + 4})
            for slot in range(3):
                for mutable in weights:
                    for tenths in (0, 1, 9, 255):
                        record = bytearray(self.records[character])
                        record[0x78:0x7A] = bytes((mutable, tenths))
                        for attack in (0, 1, 37, 100, 255):
                            machine, pointer = self.delay_machine(character, slot, mutable, tenths, attack)
                            machine.reg[2] = pointer
                            before = list(machine.reg)
                            end = machine.run(weight.BASE + legacy.DAMAGE_HOOK_OFFSET, {weight.DAMAGE_RETURN})
                            self.assertEqual(end, weight.DAMAGE_RETURN)
                            self.assertEqual(machine.reg[7], weight.scale_physical_attack(attack, character, record))
                            self.assertEqual(machine.writes, {})
                            for index in set(range(32)) - {7, 8, 9, 10, 31}:
                                self.assertEqual(machine.reg[index], before[index])
                            count += 1
                        for base in (5, 40, 80, 156, 165):
                            machine, pointer = self.delay_machine(character, slot, mutable, tenths)
                            machine.reg[2], machine.reg[6], machine.reg[16] = 165, pointer, 165 - base
                            before = list(machine.reg)
                            end = machine.run(weight.BASE + legacy.ATB_HOOK_OFFSET, {legacy.XENO_RAND_ADDRESS})
                            self.assertEqual(end, legacy.XENO_RAND_ADDRESS)
                            self.assertEqual(machine.reg[16], weight.adjust_atb_ticks(base, character, record))
                            self.assertEqual(machine.reg[31], weight.ATB_RETURN)
                            self.assertEqual(machine.writes, {})
                            for index in set(range(32)) - {8, 9, 10, 16, 31}:
                                self.assertEqual(machine.reg[index], before[index])
                            count += 1
        self.assertGreater(count, 10000)

    def test_gear_enemy_and_invalid_party_id_hooks_preserve_native_stats(self):
        for slot, character, gear in ((0, 0, True), (1, 10, True), (2, 6, True),
                                      (3, 0, False), (10, 0, False), (0, 127, False), (1, 255, False)):
            machine, pointer = self.delay_machine(character, slot, 255, 255, attack=123, gear=gear)
            machine.reg[2] = pointer
            machine.run(weight.BASE + legacy.DAMAGE_HOOK_OFFSET, {weight.DAMAGE_RETURN})
            self.assertEqual(machine.reg[7], 123)
            self.assertEqual(machine.writes, {})
            machine, pointer = self.delay_machine(character, slot, 255, 255, gear=gear)
            machine.reg[2], machine.reg[6], machine.reg[16] = 165, pointer, 85
            machine.run(weight.BASE + legacy.ATB_HOOK_OFFSET, {legacy.XENO_RAND_ADDRESS})
            self.assertEqual(machine.reg[16], 80)
            self.assertEqual(machine.writes, {})

    def test_real_atb_function_preserves_rng_jitter_and_safe_timer_range(self):
        self.require_cpu()
        from unicorn import UC_HOOK_CODE
        machine = Machine(self.patched, weight.BASE)
        # The real timer function is retained; stub only RNG and the unrelated
        # status-refresh call, so original signed jitter/byte return executes.
        machine.write(legacy.XENO_RAND_ADDRESS, struct.pack('<2I', 0x03E00008, 0))
        machine.write(0x80094D24, struct.pack('<2I', 0x03E00008, 0))
        machine.write(0x800C34B0, struct.pack('<I', 0x80100000))
        machine.reg('sp', 0x801FF000)
        seen = {}

        def capture(cpu, address, size, data):
            if address == legacy.XENO_RAND_ADDRESS:
                seen['pre_jitter'] = machine.reg('s0')
                machine.reg('v0', seen['rng'])

        machine.cpu.hook_add(UC_HOOK_CODE, capture)
        for character in range(11):
            for mutable in (0, weight.BASELINE_MUTABLE[character], 200, 255):
                for agility, native_base in ((0, 156), (10, 75), (255, 5)):
                    record = bytearray(self.records[character])
                    record[0x58], record[0x5A], record[0x78], record[0x79] = 100, agility, mutable, 9
                    actor = bytearray(0x170)
                    actor[:0xA4] = record
                    machine.write(0x80100000, actor)
                    machine.write(weight.BATTLE_CHARACTER_IDS, bytes((character,)))
                    machine.write(0x80100000 + 0x5FC2, b'\0')
                    machine.write(0x80100000 + 0x1058 + 0x27, b'\0')
                    for rng in range(8):
                        seen['rng'] = rng
                        machine.reg('a0', 0)
                        machine.reg('ra', 0x801F0000)
                        machine.run(weight.BASE + 0x29008, 0x801F0000)
                        pre = weight.adjust_atb_ticks(native_base, character, record)
                        self.assertEqual(seen['pre_jitter'], pre)
                        self.assertEqual(machine.reg('v0'), pre - (rng - 4))
                        self.assertTrue(1 <= machine.reg('v0') <= 179)
                    self.assertEqual(machine.read(0x80100000, 0x170), actor)

    def test_real_damage_component_dispatch_leaves_ether_unchanged(self):
        self.require_cpu()
        # Execute the actual selector and final component store, including
        # Ether-only selector 1 and the alternate m56==4 weapon calculation.
        # Stop before later target/defence/RNG code, which is outside this hook.
        machines = [Machine(decoded, weight.BASE) for decoded in (self.original, self.patched)]
        weapon = (7, 11, 13, 17, 19)
        for machine in machines:
            machine.write(0x800C34B0, struct.pack('<I', 0x80100000))
            machine.write(0x800C3E00, struct.pack('<I', 0x80100000))
            machine.write(0x800C3DFC, struct.pack('<I', 0x80110000))
            machine.reg('sp', 0x801FF000)
            machine.write(0x801FF010, bytes(weapon))
        for character in range(11):
            for mutable in (0, weight.BASELINE_MUTABLE[character], 255):
                for loadout in (0, 4, 7, 10):
                    actor = bytearray(0x170)
                    actor[0x56], actor[0x58], actor[0x5B], actor[0x78] = loadout, 100, 73, mutable
                    for selector in (0, 1, 2):
                        for flags in (0, 0x20, 0x100, 0x120):
                            values = []
                            for patched, machine in enumerate(machines):
                                machine.write(0x80100000, actor)
                                machine.write(0x8011000A, struct.pack('<H', flags))
                                machine.write(0x80110010, b'\xF8\x0D')
                                machine.write(0x8011001A, bytes((selector,)))
                                machine.write(weight.BATTLE_CHARACTER_IDS, bytes((character,)))
                                machine.run(weight.BASE + 0x275D0, 0x800973D0)
                                actual = struct.unpack('<H', machine.read(0x801FF018, 2))[0]
                                physical = weight.scale_physical_attack(100, character, actor) if patched else 100
                                if flags & 0x20:
                                    physical = 0
                                component = sum(weapon)
                                if selector == 1:
                                    expected = 73
                                elif selector == 0:
                                    expected = component + physical
                                elif flags & 0x100:
                                    expected = 73 * 13 // 20
                                else:
                                    if loadout == 4:
                                        component = component * 6 // 10
                                    expected = (component + physical) * 13 // 20
                                self.assertEqual(actual, expected)
                                self.assertEqual(machine.read(0x80100000, 0x170), actor)
                                values.append(actual)
                            if selector == 1 or (selector == 2 and flags & 0x100):
                                self.assertEqual(values[0], values[1])

    def test_initializer_compaction_preserves_all_registers_and_destination_bytes(self):
        self.require_cpu()
        names = ['at', 'v0', 'v1', *[f'a{i}' for i in range(4)], *[f't{i}' for i in range(10)],
                 *[f's{i}' for i in range(8)], 'k0', 'k1', 'gp', 'sp', 'fp', 'ra', 'hi', 'lo']
        for seed in range(8):
            outputs = []
            for decoded in (self.original, self.patched):
                machine = Machine(decoded, weight.BASE)
                machine.write(0x8006D000, bytes((i * 37 + seed * 17) & 255 for i in range(0x2A00)))
                for index, name in enumerate(names):
                    machine.reg(name, (0xA5000000 + (index + 1) * 0x10101 + seed) & 0xFFFFFFFF)
                machine.reg('ra', 0x801F0000)
                machine.run(weight.BASE + 0x2B6F4, 0x801F0000, max_instructions=2000)
                outputs.append(([machine.reg(name) for name in names], machine.read(0x8006D000, 0x2A00)))
            self.assertEqual(outputs[0], outputs[1])

    def test_only_known_repairs_compose_and_all_other_overlay_bytes_stay_exact(self):
        repaired = mechanics.patch_decoded_battle_overlay(self.original)
        repaired = deus_fix.patch_decoded_battle(repaired)
        after, report = weight.patch_decoded_battle_overlay(repaired)
        self.assertEqual(set(report['preceding_repairs_preserved']), set(mechanics.BATTLE_FIX_IDS) | {'deus_mahanon_hp_halving_camera'})
        allowed = set(range(legacy.CLEAN_COMPACTION_START, legacy.CLEAN_COMPACTION_END))
        allowed |= set(range(legacy.DAMAGE_HOOK_OFFSET, legacy.DAMAGE_HOOK_OFFSET + 4))
        allowed |= set(range(legacy.ATB_HOOK_OFFSET, legacy.ATB_HOOK_OFFSET + 4))
        self.assertTrue({i for i, (a, b) in enumerate(zip(repaired, after)) if a != b} <= allowed)
        for fix in mechanics.BATTLE_FIXES:
            self.assertEqual(after[fix.offset:fix.offset + len(fix.after)], fix.after)
        for offset, _before, expected in deus_fix.BLOCKS:
            self.assertEqual(after[offset:offset + len(expected)], expected)
        for altered in (b'', self.patched, self.original[:-1]):
            with self.assertRaises(weight.BodyWeightError):
                weight.patch_decoded_battle_overlay(altered)
        for offset in (0, 0x24878, legacy.DAMAGE_HOOK_OFFSET, legacy.CLEAN_COMPACTION_START):
            altered = bytearray(repaired)
            altered[offset] ^= 1
            with self.assertRaises(weight.BodyWeightError):
                weight.patch_decoded_battle_overlay(bytes(altered))
        partial = bytearray(self.original)
        offset, _before, after_span = deus_fix.BLOCKS[0]
        partial[offset:offset + len(after_span)] = after_span
        with self.assertRaisesRegex(weight.BodyWeightError, 'Partial Deus'):
            weight.patch_decoded_battle_overlay(bytes(partial))

    def test_weight_only_and_bug_bundle_composition_install_cap_and_preserve_every_record(self):
        for reader in self.readers:
            independent, report = weight.build_body_weight_replacements(reader.read)
            self.assertEqual(set(independent), {38, 39, 2597, 2599, 2603})
            self.assertEqual(weight._decode(independent[38]), self.patched)
            self.assertEqual(report['physical_attack_bounds_percent'], [80, 120])
            repairs, _ = build_restoration_replacements(reader.read)
            combined, _ = weight.build_body_weight_replacements(reader.read, repairs)
            for canonical, before in repairs.items():
                if canonical != 38:
                    self.assertEqual(combined[canonical], before)
            self.assertNotIn(2595, combined)
            self.assertEqual(independent[2599], weight_fix.patch_menu(reader.read(2599)))
            wrong = {**repairs, 2599: b'foreign menu'}
            with self.assertRaisesRegex(weight.BodyWeightError, 'menu patch'):
                weight.build_body_weight_replacements(reader.read, wrong)

    def test_native_four_weight_items_feed_both_curves_for_every_character(self):
        self.require_cpu()
        rows = record_rows(decode_member(archive_members(self.source.read(2594), 56)[0]), 16, 150)
        machine = Machine(weight_fix.patch_menu(self.source.read(2599)), 0x801C5000)
        for character in range(11):
            for item, amount in ((72, -2), (73, -4), (74, 2), (75, 4)):
                for mutable in (0, weight.BASELINE_MUTABLE[character], 199, 200, 229, 255):
                    record = bytearray(self.records[character])
                    record[0x78:0x7A] = bytes((mutable, 7))
                    machine.write(0x80100000, record)
                    machine.write(0x80101000, rows[item])
                    machine.reg('a0', 0x80100000)
                    machine.reg('s0', 0x80101000)
                    machine.run(0x801C5000 + 0x1E484, 0x801C5000 + 0x1E510)
                    after = machine.read(0x80100000, 0xA4)
                    expected = (mutable if mutable >= 200 else min(200, mutable + amount)) if amount > 0 else max(0, mutable + amount)
                    record[0x78] = expected
                    self.assertEqual(after, record)
                    for slot in range(3):
                        helper, pointer = self.delay_machine(character, slot, after[0x78], after[0x79], attack=100)
                        helper.reg[2] = pointer
                        helper.run(weight.BASE + legacy.DAMAGE_HOOK_OFFSET, {weight.DAMAGE_RETURN})
                        self.assertEqual(helper.reg[7], weight.scale_physical_attack(100, character, after))
                    if mutable == weight.BASELINE_MUTABLE[character]:
                        self.assertEqual(weight.delta_tenths(character, after), amount * 10 + 7)
                        self.assertEqual(weight.adjust_atb_ticks(80, character, after), 80 + int((amount * 10 + 7) / 20))

    def test_legacy_shared_patch_default_bytes_and_hashes_are_unchanged(self):
        patched = legacy.patch_decoded_battle_overlay(self.original)
        self.assertEqual(hashlib.sha256(patched).hexdigest(), legacy.BATTLE_OVERLAY_CLEAN_DECODED_PATCHED_SHA256)
        self.assertEqual(len(weight.INJECTED_CODE), 260)
        self.assertEqual(weight.INJECTED_CODE[-12:], bytes(weight.BASELINE_MUTABLE) + b'\0')


if __name__ == '__main__':
    unittest.main()
