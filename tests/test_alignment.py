"""V2 regression tests; TEST ONLY inputs never represent student work."""
import tempfile
import unittest
from pathlib import Path
from svm_lab.core import Lesson

class AlignmentTests(unittest.TestCase):
    def test_unsure_hint_and_clarification_return_without_advancing(self):
        with tempfile.TemporaryDirectory() as d:
            lesson = Lesson(Path(d), mode='test')
            try:
                lesson.act('next',{}); lesson.act('next',{})
                self.assertIn('continuation', lesson.view(), 'return prompt missing')
                prompt = lesson.view()['question']['prompt']
                lesson.act('unsure', {'text':'모르겠어요'})
                self.assertNotIn('answer', lesson.view())
                self.assertNotIn('feedback', lesson.view())
                self.assertFalse(lesson.view()['can_next'])
                self.assertIn('hint', lesson.view())
                lesson.act('unsure', {'text':'아직 모르겠어요'})
                self.assertEqual(sum(e['type']=='hint' for e in lesson.events()),1)
                lesson.act('clarification', {'text':'TEST ONLY: 활성 제약이 무엇인가요?'})
                seq=lesson.events()[-1]['seq']
                lesson.act('facilitator_reply', {'to_seq':seq,'text':'TEST ONLY: 이론 3의 정의로 돌아갑니다.'})
                self.assertEqual(lesson.view()['clarifications'][0]['reply'], 'TEST ONLY: 이론 3의 정의로 돌아갑니다.')
                self.assertEqual(lesson.view()['continuation'], prompt)
                self.assertEqual(lesson.view()['index'], 2)
                lesson.act('answer', {'text':'모르겠다. 해설을 확인하겠습니다.'})
                self.assertIn('feedback', lesson.view())
                self.assertEqual(lesson.view()['continuation'], '다음 화면으로 진행할까요?')
                self.assertEqual(lesson.view()['index'], 2)
                self.assertEqual(lesson.events()[-2]['payload']['assessment'], 'pending_human_review')
            finally: lesson.db.close()

    def test_every_cell_has_connected_code_and_runtime_explanation(self):
        from svm_lab import content
        self.assertTrue(hasattr(content, 'CELL_GUIDES'), 'complete practice script missing')
        from svm_lab.practice import run_cell
        ns = None
        with tempfile.TemporaryDirectory() as d:
            lesson = Lesson(Path(d)/'session', mode='test')
            try:
                for n in range(1,9):
                    guide = content.CELL_GUIDES[n]
                    self.assertTrue(guide['theory'])
                    self.assertGreaterEqual(len(guide['code']), 2)
                    lesson.state['index'] = n+9
                    self.assertEqual(lesson.view()['code_explanation'], guide['code'])
                    self.assertNotIn('result_explanation', lesson.view())
                    result, ns = run_cell(n, ns, Path(d)/'outputs', lambda *args:None)
                    self.assertTrue(result['explanation'])
                    self.assertNotIn('{', result['explanation'])
                    if n==4:
                        for row in ns['rows']:
                            self.assertIn(f"{row['cv_mean']:.6f}", result['explanation'])
                    if n==6:
                        for gamma in (0.001,10):
                            row=next(r for r in ns['rows'] if r['kernel']=='rbf' and r['C']==1 and r['gamma']==gamma)
                            self.assertIn(f"{row['train_mean']-row['cv_mean']:.6f}", result['explanation'])
                    if n==8:
                        self.assertIn(f"{ns['test_result']['balanced_accuracy']:.6f}", result['explanation'])
                    lesson.state['results'][str(n)] = result
                    self.assertEqual(lesson.view()['result_explanation'], result['explanation'])
            finally: lesson.db.close()

    def test_prediction_required_before_execution_and_feedback(self):
        with tempfile.TemporaryDirectory() as d:
            lesson = Lesson(Path(d), mode='test')
            try:
                lesson.state['index'] = 13  # cell 4, isolated state-machine test
                self.assertIn('question', lesson.view(), 'practice prediction is missing')
                self.assertEqual(lesson.view()['question']['id'], 'P4')
                with self.assertRaises(ValueError): lesson.act('run', {})
                self.assertIsNone(lesson.namespace)
                lesson.act('hint', {})
                self.assertNotIn('feedback', lesson.view())
                with self.assertRaises(ValueError): lesson.act('answer', {'text':' '})
                lesson.act('answer', {'text':'TEST ONLY: 표준화는 언제나 나쁘다.'})
                self.assertNotIn('feedback', lesson.view())
                self.assertEqual(lesson.view()['index'], 13)
                self.assertTrue(lesson.view()['can_run'])
                lesson.act('run', {})
                self.assertIn('feedback', lesson.view())
                self.assertEqual(lesson.view()['index'], 13)
                types=[e['type'] for e in lesson.events()]
                self.assertLess(types.index('answer'), types.index('cell_executed'))
                self.assertLess(types.index('cell_executed'), types.index('feedback_shown'))
            finally: lesson.db.close()
