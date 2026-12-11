"""Control-flow/preservation tests, not a rendered native scene test.

Native presentation, actor motion, camera composition and memory-card integration
must also be accepted on rebuilt media through ordinary controller inputs.
"""
from dataclasses import replace
import struct
import unittest

from modules.soylent_system import base, build as campaign
from modules.soylent_system.tools import surface_soylent_canonical_scene as scene
from modules.soylent_system.tools import surface_soylent_story_finish as story
from modules.soylent_system.tools import surface_soylent_canonical_dialogue as wording
from shared.paths import PROJECT_ROOT
from shared.tools.xgdisc import Mode2Image, FIRST_FIELD_LOCAL_FILE, directory_file_fat_index
from shared.tools.xgfield import SIZE_TABLE_OFFSET, STREAM_TABLE_OFFSET, parse_field
from shared.tools.xgscript import AtelScript
from shared.tools.xgdialog import DialogueBlockSpec, encode_dialogue, parse_dialogue


OPENING = (62, 63, 64)
CLOSING = (65, 66, 67, 68)
NORMAL_DIALOGUES = [43, *OPENING, *range(7, 18), *CLOSING]


class Probe:
    """Strict VM for owner/party branches and native portrait persistence."""
    def __init__(self, code, pc=0, state=0x008F, choice=1, variables=None):
        self.code, self.pc = code, pc
        self.variables = {campaign.STATE_OPERAND: state, **(variables or {})}
        self.choice = choice
        self.events = []
        self.stopped = False
        self.control = False
        self.portrait = None
        self.presentations = []
        self.pad_buttons = 0

    def step(self):
        c, p = self.code, self.pc
        op = c[p]
        event = None
        if op == 0:
            self.stopped = True
            return "stop"
        if op == 1:
            self.pc = struct.unpack_from("<H", c, p + 1)[0]
            return None
        if op == 2:
            var, value, control, target = struct.unpack_from("<HHBH", c, p + 1)
            current = self.variables.get(var, 0)
            if control == 0x46: branch = current & value == 0
            elif control == 0x40: branch = current != value
            elif control == 0x41: branch = current == value
            else: raise AssertionError(f"Unexpected comparison {control:02X}")
            self.pc = target if branch else p + 8
            return None
        if op == 0x31:
            mask, released = struct.unpack_from("<HH", c, p + 1)
            self.pc = p + 5 if self.pad_buttons & mask else released
            return None
        if op in (0x35, 0x38, 0x3A, 0x3B):
            var, value, control = struct.unpack_from("<HHB", c, p + 1)
            assert control == 0x40
            if op == 0x35: self.variables[var] = value
            elif op == 0x38: self.variables[var] = self.variables.get(var, 0) + value
            elif op == 0x3A: self.variables[var] = self.variables.get(var, 0) | (1 << value)
            else: self.variables[var] = self.variables.get(var, 0) & ~(1 << value)
            event = ("write", var, self.variables[var])
            size = 6
        elif op == 0xA8:
            var, modulus = struct.unpack_from("<HH", c, p + 1)
            assert modulus & 0x8000 and modulus & 0x7FFF
            self.variables[var] = (modulus & 0x7FFF) - 1
            size = 5
        elif op in (0xF5, 0xD2):
            block = struct.unpack_from("<H", c, p + 1)[0]
            self.variables[0x14] = self.choice
            self.presentations.append((block, None, self.portrait, c[p + 3]))
            event = ("dialogue", block)
            size = 4
        elif op == 0xFC:
            actor, block = c[p + 1], struct.unpack_from("<H", c, p + 2)[0]
            self.portrait = {2: "Fei", 3: "Elly", 4: "Citan", 6: "Sophia"}[actor]
            self.presentations.append((block, actor, self.portrait, c[p + 4]))
            event = ("dialogue", block)
            size = 5
        elif op == 0x71:
            event = ("battle", struct.unpack_from("<H", c, p + 1)[0] & 0x7FFF)
            size = 3
        elif op == 0x26:
            operand = struct.unpack_from("<H", c, p + 1)[0]
            frames = operand & 0x7FFF if operand & 0x8000 else self.variables.get(operand, 0)
            event = ("wait", frames)
            size = 3
        elif op == 0x07:
            event = ("async", c[p + 1], c[p + 2])
            size = 3
        elif op == 0xFE:
            ext = c[p + 1]
            lengths = {0x54: 2, 0x53: 2, 0x7F: 2, 0x60: 10, 0x61: 2,
                       0x17: 4, 0x0D: 4, 0x4A: 4, 0x4B: 2, 0x4D: 3, 0x08: 8}
            assert ext in lengths, f"Unexpected FE{ext:02X} at {p:04X}"
            size = lengths[ext]
            if ext == 0x54: self.control = False
            elif ext == 0x53: self.control = True
            elif ext == 0x60:
                assert c[p:p + 12] == scene.NATIVE_FRAGMENTS["blood_presentation"][1]
                event = ("blood_presentation",)
            elif ext == 0x17: event = ("face", c[p + 2], c[p + 3])
            elif ext == 0x0D:
                assert c[p + 2:p + 4] == b"\xFC\x80"
                self.portrait = None
        else:
            lengths = {0x33: 1, 0x9C: 1, 0xA9: 2, 0x74: 3, 0xF1: 11,
                       0x99: 1, 0x9B: 5, 0x60: 1, 0x64: 1, 0x63: 8,
                       0xA3: 8, 0xAC: 4, 0xEF: 3, 0x25: 2, 0x24: 2,
                       0x9A: 3, 0x19: 6, 0x1A: 2, 0x5F: 2, 0x21: 3,
                       0x2C: 2, 0x6F: 2, 0x4B: 8, 0xA7: 1, 0x75: 3,
                       0x69: 3, 0x22: 1}
            assert op in lengths, f"Unexpected {op:02X} at {p:04X}"
            size = lengths[op]
            if op == 0x19: event = ("position", *struct.unpack_from("<hh", c, p + 1))
            if op == 0xA7: event = ("native_update",)
            if op == 0x6F: event = ("face_current", c[p + 1])
        self.pc += size
        if event: self.events.append(event)
        return event

    def finish(self, stop_before=None):
        for _ in range(5000):
            if self.stopped or self.pc == stop_before: return self
            self.step()
        raise AssertionError("Unexpected non-yielding scene loop")

    def until_wait(self):
        for _ in range(500):
            if self.stopped: raise AssertionError("Party helper stopped before scene hold")
            event = self.step()
            if event and event[0] == "wait": return
        raise AssertionError("Party helper did not reach its bounded hold")


class CanonicalSceneFlowTests(unittest.TestCase):
    @staticmethod
    def full_script():
        boss_pc = 0x100
        return (story.boss_confirmation_action(0, boss_pc, 43, 44).ljust(boss_pc, b"\0")
                + scene.canonical_boss_action(boss_pc, opening_ids=OPENING, closing_ids=CLOSING))

    def test_normal_victory_restores_every_canonical_beat_before_completion(self):
        run = Probe(self.full_script()).finish()
        self.assertEqual([x[1] for x in run.events if x[0] == "dialogue"], NORMAL_DIALOGUES)
        self.assertEqual([x for x in run.events if x[0] == "battle"], [("battle", 9)])
        request = run.events.index(("dialogue", 7))
        presentation = run.events.index(("blood_presentation",))
        address = run.events.index(("dialogue", 8))
        completion = run.events.index(("dialogue", 68))
        self.assertLess(request, presentation)
        self.assertLess(presentation, address)
        self.assertLess(address, completion)
        self.assertEqual(run.variables[campaign.STATE_OPERAND], 0x008F | campaign.SECURED_BIT_MASK)
        self.assertEqual(run.variables[scene.PHASE], 0)
        self.assertTrue(run.control)
        self.assertEqual({x[1] for x in run.events if x[0] == "write"},
                         {campaign.STATE_OPERAND, scene.PHASE, scene.NATIVE_CROWD_RELEASE})

    def test_cancel_and_decline_preserve_state_and_do_not_stage_or_fight(self):
        for choice in (0, 2, 255):
            run = Probe(self.full_script(), choice=choice).finish()
            self.assertEqual([x[1] for x in run.events if x[0] == "dialogue"], [43, 44])
            self.assertFalse([x for x in run.events if x[0] in ("battle", "blood_presentation", "write", "async")])
            self.assertTrue(run.control)

    def test_pending_victory_replays_mercy_without_confirmation_or_battle(self):
        run = Probe(self.full_script(), state=0x008F | campaign.FINALE_EPILOGUE_PENDING_BIT_MASK).finish()
        self.assertEqual([x[1] for x in run.events if x[0] == "dialogue"], [*range(7, 18), *CLOSING])
        self.assertFalse([x for x in run.events if x[0] == "battle"])
        self.assertEqual(len([x for x in run.events if x[0] == "blood_presentation"]), 1)
        self.assertEqual(run.variables[campaign.STATE_OPERAND], 0x008F | campaign.SECURED_BIT_MASK)

    def test_secured_and_torn_secured_states_never_repeat_scene(self):
        for extra in (0, campaign.FINALE_EPILOGUE_PENDING_BIT_MASK):
            run = Probe(self.full_script(), state=0x008F | campaign.SECURED_BIT_MASK | extra).finish()
            self.assertEqual([x[1] for x in run.events if x[0] == "dialogue"], [41])
            self.assertFalse([x for x in run.events if x[0] in ("blood_presentation", "battle", "async")])
            self.assertTrue(run.control)

    def test_completion_is_not_written_until_full_response_and_receipt_close(self):
        code = self.full_script()
        commit = code.index(campaign._set_bit(campaign.STATE_OPERAND, campaign.SECURED_BIT_INDEX))
        run = Probe(code).finish(stop_before=commit)
        self.assertFalse(run.variables[campaign.STATE_OPERAND] & campaign.SECURED_BIT_MASK)
        self.assertTrue(run.variables[campaign.STATE_OPERAND] & campaign.FINALE_EPILOGUE_PENDING_BIT_MASK)
        self.assertFalse(run.control)
        self.assertEqual([x[1] for x in run.events if x[0] == "dialogue"][-4:], list(CLOSING))

    def test_party_normal_update_and_scene_cleanup_do_not_depend_on_allocated_tasks(self):
        for entity in scene.PARTY_ENTITIES:
            code = scene.party_update(0, entity)
            normal = Probe(code, variables={scene.PHASE: 0}).finish()
            self.assertEqual(normal.events, [("native_update",)])
            run = Probe(code, variables={scene.PHASE: 1})
            run.until_wait()
            for phase in (2, 3, 4):
                run.variables[scene.PHASE] = phase
                run.until_wait()
            run.variables[scene.PHASE] = 0
            run.finish()
            self.assertEqual(run.events[-1], ("native_update",))
            self.assertFalse([x for x in run.events if x[0] == "write"])
            if entity in (2, 3): self.assertIn(b"\x4B", code)

    def test_appended_windows_have_native_speakers_and_neutral_narration(self):
        run = Probe(self.full_script()).finish()
        selected = [event for event in run.presentations if event[0] in range(62, 69)]
        self.assertEqual(selected, [(62, None, None, 1), (63, 3, "Elly", 1),
                                    (64, 2, "Fei", 1), (65, 4, "Citan", 1),
                                    (66, 3, "Elly", 1), (67, 2, "Fei", 1),
                                    (68, None, None, 1)])
        # F5 retains a borrowed portrait: the negative control reproduces the
        # original final-Fei-window followed by the mixed completion text.
        original = Probe(bytes.fromhex("FC 02 11 00 11 9C F5 28 00 01 9C 00")).finish()
        self.assertEqual(original.presentations[-1], (40, None, "Fei", 1))


    def test_each_new_window_requires_physical_cross_release(self):
        for block in (*OPENING, *CLOSING):
            with self.subTest(block=block):
                run = Probe(self.full_script())
                for _ in range(2000):
                    if run.step() == ("dialogue", block): break
                else: self.fail(f"Missing speaker window {block}")
                count = len(run.presentations)
                run.pad_buttons = base.mass_driver.PAD_MASK_CROSS
                run.until_wait()
                for _ in range(40): run.step()
                self.assertEqual(len(run.presentations), count)
                self.assertFalse(run.stopped)
                run.pad_buttons = 0
                run.finish()
                self.assertEqual([x[1] for x in run.events if x[0] == "dialogue"], NORMAL_DIALOGUES)
                self.assertTrue(run.control)

    def test_crowd_moves_only_after_mercy_and_uses_the_native_release(self):
        run = Probe(self.full_script()).finish()
        presentation = run.events.index(("blood_presentation",))
        address = run.events.index(("dialogue", 8))
        expected = [("async", entity, 0x60 | slot) for entity, slot in scene.CROWD_RELOCATIONS]
        actual = [event for event in run.events if event[0] == "async" and event[1] >= 8]
        self.assertEqual(actual, expected)
        for event in expected:
            self.assertLess(presentation, run.events.index(event))
            self.assertLess(run.events.index(event), address)
        released = run.events.index(("write", scene.NATIVE_CROWD_RELEASE, 1))
        self.assertLess(released, run.events.index(expected[0]))
        self.assertEqual({event[1] for event in actual}, set(range(8, 25)) - {14, 23})
        self.assertNotIn(25, {event[1] for event in actual})

    def test_completed_arrival_dispatches_once_and_keeps_yielding(self):
        for completed in (False, True):
            state = campaign.SECURED_BIT_MASK if completed else 0
            run = Probe(scene.completed_arrival_update(0), state=state)
            run.pad_buttons = base.mass_driver.PAD_MASK_CROSS
            run.until_wait()
            expected = [("async", entity, 0x60 | slot) for entity, slot in scene.CROWD_RELOCATIONS] if completed else []
            self.assertEqual([event for event in run.events if event[0] == "async"], expected)
            self.assertEqual([event for event in run.events if event[0] == "write"],
                             [("write", scene.NATIVE_CROWD_RELEASE, 1)] if completed else [])
            for _ in range(50): run.until_wait()
            self.assertEqual([event for event in run.events if event[0] == "async"], expected)
            self.assertFalse(run.stopped)
            self.assertFalse(run.presentations)


class CanonicalScenePreservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        media = PROJECT_ROOT / "builds/soylent_system/soylent-v240-polish-20260926/Xenogears_Reimagined_soylent_system_soylent-v240-polish-20260926_CD2.bin"
        if not media.is_file(): raise unittest.SkipTest("Historical V240 field fixture is unavailable")
        image = Mode2Image(media)
        entries = image.read_index()
        first = image.read_directories()[4].first_file
        bundle = image.extract_entry(entries[directory_file_fat_index(first, FIRST_FIELD_LOCAL_FILE + 2 * 622)])
        parsed = parse_field(bundle)
        cls.before = base.PreparedField(base.FINAL_GENERATION_SCENE, bundle, b"", parsed.header,
                                       tuple(p.data for p in parsed.parts), bundle)
        cls.before = wording.prepare_canonical_dialogue(cls.before)
        cls.after = scene.prepare_canonical_scene(cls.before)

    def test_every_old_script_byte_and_unrelated_entrypoint_is_preserved(self):
        old, new = AtelScript(self.before.components[5]), AtelScript(self.after.components[5])
        self.assertEqual(new.bytecode[:len(old.bytecode)], old.bytecode)
        self.assertEqual(new.entity_count, old.entity_count)
        allowed = {(0, 1), (2, 1), (3, 1), (4, 1), (29, 2)}
        for entity in range(old.entity_count):
            for slot in range(32):
                if (entity, slot) not in allowed:
                    self.assertEqual(new.get_script_pointer(entity, slot), old.get_script_pointer(entity, slot))
        allowed_header = set(range(SIZE_TABLE_OFFSET + 4 * 5, SIZE_TABLE_OFFSET + 4 * 6))
        allowed_header.update(range(SIZE_TABLE_OFFSET + 4 * 7, SIZE_TABLE_OFFSET + 4 * 8))
        allowed_header.update(range(STREAM_TABLE_OFFSET + 4 * 6, STREAM_TABLE_OFFSET + 4 * 9))
        for offset, (a, b) in enumerate(zip(self.before.header, self.after.header)):
            if a != b: self.assertIn(offset, allowed_header)
        self.assertEqual(len(self.before.header), len(self.after.header))
        for i in range(9):
            if i not in (5, 7): self.assertEqual(self.before.components[i], self.after.components[i])
        self.assertEqual(new.bytecode[0x034C:0x0352], old.bytecode[0x034C:0x0352])

    def test_installed_confirmation_targets_restored_scene_and_keeps_native_save(self):
        code = AtelScript(self.after.components[5])
        run = Probe(code.bytecode, pc=code.get_script_pointer(29, 2)).finish()
        self.assertEqual([x[1] for x in run.events if x[0] == "dialogue"], NORMAL_DIALOGUES)
        old = AtelScript(self.before.components[5])
        self.assertEqual(code.get_script_pointer(28, 2), old.get_script_pointer(28, 2))
        save = code.get_script_pointer(28, 2)
        self.assertEqual(code.bytecode[save:save + 9], bytes.fromhex("33 FE 99 00 FE 55 FE 87 00"))

    def test_all_original62_blocks_and_exact_spoken_words_are_preserved(self):
        old = parse_dialogue(self.before.components[7]).blocks
        new = parse_dialogue(self.after.components[7]).blocks
        self.assertEqual(len(old), 62)
        self.assertEqual(len(new), 69)
        self.assertEqual([(b.width, b.height, b.payload) for b in old],
                         [(b.width, b.height, b.payload) for b in new[:62]])
        self.assertEqual([(b.width, b.height, b.payload) for b in old[:22]],
                         [(b.width, b.height, b.payload) for b in new[:22]])
        def words(text):
            for label in ("Citan\n", "Elly\n", "Fei\n"):
                text = text.replace(label, "")
            return text.replace("<Close>", "").replace("<New>", "")
        self.assertEqual(words(old[39].text), "".join(words(b.text) for b in new[62:65]))
        self.assertEqual(words(old[40].text), "".join(words(b.text) for b in new[65:69]))
        for block in new[62:]: self.assertEqual(campaign._campaign_dialogue_layout_issues(block), ())
        metadata = scene.scene_metadata(self.after)
        self.assertEqual(metadata["dialogue_ids"], [*OPENING, *range(7, 18), *CLOSING])

    def test_unreviewed_speaker_text_fails_before_appending(self):
        blocks = parse_dialogue(self.before.components[7]).blocks
        changed = encode_dialogue(tuple(DialogueBlockSpec(b.block_id, b.width, b.height,
            b.text.replace("Everyone, get back!", "Attack!") if b.block_id == 39 else b.text) for b in blocks))
        parts = list(self.before.components)
        parts[7] = changed
        with self.assertRaisesRegex(campaign.SurfaceCampaignBuildError, "reviewed39/40"):
            scene.prepare_canonical_scene(replace(self.before, components=tuple(parts)))

    def test_exact_native_crowd_tasks_finish_and_leave_cross_scripts_untouched(self):
        original = AtelScript(self.before.components[5])
        installed = AtelScript(self.after.components[5])
        for entity, slot in scene.CROWD_RELOCATIONS:
            with self.subTest(entity=entity):
                pointer = original.get_script_pointer(entity, slot)
                self.assertEqual(installed.get_script_pointer(entity, slot), pointer)
                run = Probe(original.bytecode, pc=pointer,
                            variables={scene.NATIVE_CROWD_RELEASE: 1}).finish()
                self.assertTrue(run.stopped)  # Native STOP frees the priority3 task.
                self.assertEqual([event for event in run.events if event[0] == "wait"], [("wait", 17)])
                self.assertEqual(run.events[-1], ("face_current", 6))
                self.assertEqual(len([event for event in run.events if event[0] == "position"]), 1)
                self.assertEqual(installed.get_script_pointer(entity, 2), original.get_script_pointer(entity, 2))
        for entity in (14, 23, 25):
            for slot in range(32):
                self.assertEqual(installed.get_script_pointer(entity, slot), original.get_script_pointer(entity, slot))

    def test_wrong_baseline_and_duplicate_install_fail_closed(self):
        bad = list(self.before.components)
        bad[5] = bad[5][:-1] + bytes((bad[5][-1] ^ 1,))
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            scene.prepare_canonical_scene(replace(self.before, components=tuple(bad)))
        with self.assertRaises(campaign.SurfaceCampaignBuildError):
            scene.prepare_canonical_scene(self.after)


if __name__ == "__main__":
    unittest.main()
