"""Green names preserve text controls and execute with R3000A load delays."""
import json
from pathlib import Path
import struct
import unittest

from modules.definitive import dialogue
from modules.definitive.tests.test_dialogue import component
from modules.rico.tests.test_dialogue_name_color import Machine
from shared.tools import xgdialog_name_color as color
from shared.tools.xgdialog import encode_text_unchecked
from shared.tools.xgdisc import Mode2Image


class GreenDialogueTests(unittest.TestCase):
    def test_page_markers_keep_names_green_and_continuation_prose_ordinary(self):
        text = ('<Fei>\nHello.<New>\nThe continuation mentions <Elly>.'
                '<New><Delay:20><Opcode:01:02>Elly\nYes.<Close><Delay:5><Close>')
        original = component(text)
        result, audit = dialogue.mark_dialogue(original, name_color="green")
        after = dialogue.retail_blocks(result)[0]
        self.assertEqual(after.text,
            color.MARKER_TOKEN + '<Fei>\nHello.<New>\n' + color.ORDINARY_TOKEN +
            'The continuation mentions <Elly>.<New>' + color.MARKER_TOKEN +
            '<Delay:20><Opcode:01:02>Elly\nYes.<Close><Delay:5><Close>')
        self.assertEqual(after.text.replace(color.MARKER_TOKEN, '').replace(color.ORDINARY_TOKEN, ''), text)
        self.assertEqual(audit['marked_block_ids'], [0])
        decision = dialogue.speaker_decision(after, name_color="green")
        self.assertEqual(decision.status, "already_marked")
        self.assertEqual(decision.marked_pages, (0, 2))
        self.assertEqual(dialogue.mark_dialogue(result, name_color="green")[0], result)
        self.assertEqual((after.width, after.height), (58, 4))

    def test_later_speaker_and_native_auto_close_preserve_original_payload(self):
        text = 'A record.<New>Operator\n"Ready."<Opcode:02:1E><Close>'
        result, _ = dialogue.mark_dialogue(component(text), name_color="green")
        after = dialogue.retail_blocks(result)[0]
        self.assertTrue(after.text.startswith(color.ORDINARY_TOKEN + 'A record.<New>' + color.MARKER_TOKEN))
        self.assertEqual(after.text.replace(color.MARKER_TOKEN, '').replace(color.ORDINARY_TOKEN, ''), text)
        self.assertEqual(dialogue.mark_dialogue(result, name_color="green")[0], result)

    def test_prose_inline_names_unlabelled_text_and_existing_controls_are_preserved(self):
        texts = ('Fei: "Hello."<Close>', '<Fei> said hello.\nGood day.<Close>',
                 'UNKNOWN\n"A voice."<Close>', '"Hello."<Close>',
                 '<Opcode:0B:20>Fei\nHello.<Close>', 'A record.<Close>')
        original = component(*texts)
        result, audit = dialogue.mark_dialogue(original, name_color="green")
        self.assertEqual(result, original)
        self.assertEqual(audit['marked_block_ids'], [])

    def test_dynamic_and_anonymous_retail_labels_remain_exact(self):
        text = '<Perso2>\nHello.<New>Man In Black\nI see.<Close>'
        original = component(text)
        result, _ = dialogue.mark_dialogue(original, name_color="green")
        after = dialogue.retail_blocks(result)[0]
        self.assertEqual(after.text.replace(color.MARKER_TOKEN, ''), text)
        self.assertIn(encode_text_unchecked('<Perso2>'), after.payload)

    def test_aliases_with_different_page_eligibility_are_preserved(self):
        raw = bytearray(component('Fei\nHello.<New>Imperial City Guard\nWait.<Close>',
                                  'Fei\nHello.<New>Imperial City Guard\nWait.<Close>'))
        first, second = struct.unpack_from('<HH', raw, 4)
        del raw[second:]
        struct.pack_into('<H', raw, 6, first)
        raw[10] = 8  # second alias fits Fei but not the longer page-two label
        result, audit = dialogue.mark_dialogue(bytes(raw), name_color="green")
        self.assertEqual(result, raw)
        self.assertEqual(audit['status_counts'], {'alias_review': 2})

    def test_disabling_green_is_exact_identity_and_legacy_yellow_stays_single_page(self):
        original = component('Fei\nHello.<New>Elly\nYes.<Close>')
        self.assertEqual(dialogue.mark_dialogue(original, enabled=False, name_color="green")[0], original)
        self.assertEqual(dialogue.mark_dialogue(original, name_color="yellow")[0], original)
        with self.assertRaisesRegex(ValueError, 'both'):
            dialogue.patch_disc_dialogue('unused.bin', 1, green_names=True, yellow_names=True)


class GreenRendererTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[3]
        local = root / 'project.local.json'
        if not local.is_file():
            raise unittest.SkipTest('Configured USA disc executable donors required')
        config = json.loads(local.read_text())
        cls.sources = {}
        for name, disc in (('retail_disc1', 1), ('retail_disc2', 2),
                           ('pw_disc1', 1), ('pw_disc2', 2)):
            path = Path(config['sources'][name]['path'])
            if path.is_file():
                image = Mode2Image(path)
                cls.sources[name] = image.extract_entry(image.read_index()[22 if disc == 1 else 17])
        if 'retail_disc1' not in cls.sources:
            raise unittest.SkipTest('Configured USA disc executable donors required')
        cls.source = cls.sources['retail_disc1']
        cls.patched = color.patch_executable(cls.source, name_color='green')

    def machine(self):
        machine = Machine(self.patched)
        machine.reg[16] = 0x80100000
        machine.reg[19] = 9
        machine.put(0x8010001C, 0x80110000, initial=True)
        return machine

    def test_only_fe_and_fd_consume_the_new_marker_argument(self):
        for marker in range(256):
            machine = self.machine()
            machine.put(0x80110000, int.from_bytes(bytes((15, 11, marker, 0x20)), 'little'), initial=True)
            before = list(machine.reg)
            machine.run(color.MARKER_ADDRESS, {0x800345A4})
            self.assertEqual(machine.read(0x8010001C, 4), 0x80110000 + (3 if marker in (253, 254) else 2))
            self.assertEqual(machine.read(0x8010006D, 1), marker)
            for register in set(range(32)) - {2, 3, 4}:
                self.assertEqual(machine.reg[register], before[register])

    def test_green_only_on_unscrolled_name_row_both_halves_and_buffers(self):
        for marker in (0, 253, 254, 255):
            for row in (0, 1, 6):
                for flags in (0, 1, 2, 3, 0xFE, 0xFF):
                    for physical_row in (0, 3):
                        for parity in (0, 1):
                            for hook in color.ROW_HOOK_ADDRESSES:
                                machine = self.machine()
                                machine.reg[17] = physical_row * 0x60
                                machine.reg[18] = parity * 0x28
                                machine.reg[20] = row
                                machine.put(0x80100028, 0x80140000, initial=True)
                                machine.put(0x8010006D, marker, 1, initial=True)
                                machine.put(0x80100010, flags, 1, initial=True)
                                machine.put(0x8010006E, 255, 1, initial=True)
                                before = list(machine.reg)
                                machine.run(hook, {hook + 8})
                                selected = marker == 254 and row == 0 and not flags & 1
                                self.assertEqual(machine.reg[2], 0 if selected else 255)
                                expected = {}
                                if selected:
                                    pointer = 0x80140000 + physical_row * 0x60 + parity * 0x28
                                    for offset in (4, 0x18):
                                        expected.update({pointer + offset + i: channel
                                                         for i, channel in enumerate(color.GREEN_RGB)})
                                self.assertEqual(machine.writes, expected)
                                for register in set(range(32)) - {2, 3, 31}:
                                    self.assertEqual(machine.reg[register], before[register])

    def test_queue_reset_clears_green_without_entering_ordinary_continuation(self):
        machine = self.machine()
        machine.reg[2] = 7
        machine.put(0x8010006D, 254, 1, initial=True)
        machine.put(0x80100086, 0x12345678, initial=True)
        before = list(machine.reg)
        machine.run(color.RESET_HOOK_ADDRESS, {0x80034938})
        self.assertEqual(machine.read(0x8010006D, 1), 0)
        self.assertEqual(machine.read(0x80100086, 4), 0)
        self.assertEqual(machine.reg, before)

    def test_both_disc_kernels_preserve_live_globals_fat_and_legacy_yellow(self):
        spans = ((color.SUBSTITUTION_ADDRESS, 216), (color.RESET_ADDRESS, 28),
                 (color.DISPATCH_ADDRESS + 44, 4), (color.RESET_HOOK_ADDRESS, 8),
                 *((address, 8) for address in color.ROW_HOOK_ADDRESSES))
        allowed = {color.file_offset(address) + i for address, size in spans for i in range(size)}
        for name, source in self.sources.items():
            with self.subTest(name=name):
                green = color.patch_executable(source, name_color='green')
                self.assertEqual(len(green), len(source))
                self.assertTrue({i for i, (a, b) in enumerate(zip(source, green)) if a != b} <= allowed)
                self.assertEqual(green[:0x8804], source[:0x8804])
                self.assertEqual(green[0x49ABC:], source[0x49ABC:])
                yellow = color.patch_executable(source, name_color='yellow')
                self.assertEqual(yellow, color.patch_executable(source))
                self.assertEqual(yellow[color.file_offset(color.COLOR_ADDRESS):
                                        color.file_offset(color.SUBSTITUTION_END)], color.COLOR_HELPER)
                changed = bytearray(source)
                changed[color.file_offset(color.COLOR_ADDRESS)] ^= 1
                with self.assertRaises(color.DialogueNameColorError):
                    color.patch_executable(bytes(changed), name_color='green')
        with self.assertRaises(color.DialogueNameColorError):
            color.patch_executable(self.source, name_color='blue')


if __name__ == '__main__':
    unittest.main()
