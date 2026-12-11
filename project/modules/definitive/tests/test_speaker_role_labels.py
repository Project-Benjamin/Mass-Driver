"""Speaker labels found by paired-disc review; wording/choices stay native."""
import unittest
from modules.definitive import dialogue as d
from modules.definitive.tests.test_dialogue import component
from shared.tools.xgdialog_name_color import MARKER_BYTES,ORDINARY_BYTES

class SpeakerRoleLabelTests(unittest.TestCase):
    def test_reviewed_literal_role_rows_receive_only_name_marker(self):
        labels=('A-ton Weight Scale','Patient','Physician','Solaris Guard',
                'LAUNCH DIRECTOR','SYSTEMS OFFICER','MIANG')
        for label in labels:
            with self.subTest(label=label):
                source=component(label+'\n"Keep this original sentence."<Close>')
                result,audit=d.mark_dialogue(source,name_color='green')
                old,new=d.retail_blocks(source)[0],d.retail_blocks(result)[0]
                self.assertEqual(new.payload,MARKER_BYTES+old.payload)
                self.assertEqual((new.width,new.height),(old.width,old.height))
                self.assertEqual(audit['marked_block_ids'],[0])
                self.assertEqual(d.mark_dialogue(result,name_color='green')[0],result)

    def test_native_scale_choices_and_physician_page_markers_preserve_body(self):
        source=component('A-ton Weight Scale\n"Who are you gonna weigh?"\n<Opcode:01:FF>    <Perso1>\n    Do not weigh anybody<Close>',
                         'Physician\n"Stay here."<New>Citan\n"Check their breathing."<New>Physician\n"I will."<Close>')
        result,_=d.mark_dialogue(source,name_color='green')
        for old,new in zip(d.retail_blocks(source),d.retail_blocks(result)):
            stripped=new.payload.replace(MARKER_BYTES,b'').replace(ORDINARY_BYTES,b'')
            self.assertEqual(stripped,old.payload)
        self.assertEqual(d.retail_blocks(result)[1].payload.count(MARKER_BYTES),3)

    def test_quoted_prose_and_unreviewed_allcaps_are_not_speakers(self):
        source=component('This city\'s other name is\n"the town of steam" because...<Close>',
                         'Welcome to the sand cruiser\n"Yggdrasil".<Close>',
                         'ARCHIVE RECORD\n"Some stored quotation."<Close>')
        self.assertEqual(d.mark_dialogue(source,name_color='green')[0],source)

if __name__=='__main__':unittest.main()
