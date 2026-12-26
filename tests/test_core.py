import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class CoreTests(unittest.TestCase):
    def test_facilitator_reply_preserves_question_gate(self):
        from svm_lab.core import Lesson
        with tempfile.TemporaryDirectory() as d:
            lesson=Lesson(Path(d),mode='test')
            lesson.act('next',{});lesson.act('next',{})
            lesson.act('clarification',{'text':'TEST ONLY: 마진 설명 요청'})
            seq=lesson.events()[-1]['seq']
            lesson.act('facilitator_reply',{'to_seq':seq,'text':'TEST ONLY: 고정 대본의 마진 정의를 확인하세요.'})
            self.assertEqual(lesson.view()['index'],2)
            self.assertFalse(lesson.view()['can_next'])
            self.assertEqual(lesson.events()[-1]['type'],'facilitator_reply')
            with self.assertRaises(ValueError):lesson.act('facilitator_reply',{'to_seq':9999,'text':'TEST ONLY'})

    def test_question_gate_and_truthful_events(self):
        self.assertTrue((ROOT / 'svm_lab' / 'core.py').exists(), 'lesson engine must exist')
        from svm_lab.core import Lesson
        with tempfile.TemporaryDirectory() as d:
            lesson = Lesson(Path(d), mode='test')
            self.assertEqual(lesson.view()['index'], 0)
            lesson.act('next', {})
            lesson.act('next', {})
            self.assertEqual(lesson.view()['index'], 2)
            with self.assertRaises(ValueError): lesson.act('next', {})
            with self.assertRaises(ValueError): lesson.act('answer', {'text': ' '})
            lesson.act('hint', {})
            lesson.act('clarification', {'text':'마진이 무엇인가요?'})
            lesson.act('answer', {'text':'TEST ONLY: 경계에 가까운 점을 확인한다.'})
            self.assertEqual(lesson.view()['index'], 2)
            self.assertIn('feedback', lesson.view())
            lesson.act('next', {})
            self.assertEqual(lesson.view()['index'], 3)
            events = lesson.events()
            self.assertTrue(all(e['mode'] == 'test' for e in events))
            self.assertEqual(sum(e['type'] == 'answer' for e in events), 1)
            resumed = Lesson(Path(d), mode='test')
            self.assertEqual(resumed.view()['index'], 3)
            self.assertEqual(len(resumed.events()), len(events))

if __name__ == '__main__': unittest.main()
