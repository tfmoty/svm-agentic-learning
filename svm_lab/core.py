"""SQLite를 단일 진실 원천으로 사용하는 명시적 학습 상태 머신."""
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from .content import SLIDES, CELL_NOTES, MINI_PROMPT, PREDICTIONS, CELL_GUIDES

ROOT = Path(__file__).resolve().parents[1]

class Lesson:
    def __init__(self, folder, mode='student'):
        if mode not in ('student', 'test', 'developer'): raise ValueError('invalid mode')
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.folder / 'session.sqlite')
        self.db.execute('CREATE TABLE IF NOT EXISTS snapshot (id INTEGER PRIMARY KEY, value TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, value TEXT)')
        self.namespace = None
        row = self.db.execute('SELECT value FROM snapshot WHERE id=1').fetchone()
        if row:
            self.state = json.loads(row[0])
            if self.state['mode'] != mode: raise ValueError('세션 모드가 다릅니다. 별도 폴더를 사용하세요.')
        else:
            self.state = dict(session_id=str(uuid.uuid4()), mode=mode, index=0, answers={}, hints=[], results={}, attempts=[], final=None, reflection='')
            with self.db:
                self.record('session_started', {'runtime':'deterministic-local; no model API'})
                self.record('slide_shown', {'index':0, 'script':SLIDES[0]['text']})
                self.save()

    def save(self):
        self.db.execute('INSERT OR REPLACE INTO snapshot VALUES (1, ?)', (json.dumps(self.state, ensure_ascii=False),))

    def record(self, kind, payload):
        event = dict(session_id=self.state['session_id'], mode=self.state['mode'], timestamp=datetime.now(timezone.utc).isoformat(), type=kind, index=self.state['index'], payload=payload)
        self.db.execute('INSERT INTO events(value) VALUES (?)', (json.dumps(event, ensure_ascii=False),))

    def events(self):
        return [dict(seq=r[0], **json.loads(r[1])) for r in self.db.execute('SELECT seq,value FROM events ORDER BY seq')]

    def current_question(self):
        i = self.state['index']
        return SLIDES[i].get('question') if i < 10 else PREDICTIONS.get(i-9) if i < 18 else None

    def view(self):
        i = self.state['index']
        out = dict(index=i, mode=self.state['mode'], session_id=self.state['session_id'], total=19)
        if i < 10:
            slide = SLIDES[i]
            out.update({k:v for k,v in slide.items() if k != 'question'})
            q = slide.get('question')
            if q:
                out['question'] = {'id':q['id'], 'prompt':q['prompt']}
                if q['id'] in self.state['hints']: out['hint'] = q['hint']
                if q['id'] in self.state['answers']:
                    out['answer'] = self.state['answers'][q['id']]
                    out['feedback'] = dict(explanation=q['explanation'], rubric=q['rubric'], grading='자동 의미 채점 없음 · 검토자 0~3점 검토')
            out['can_next'] = not q or q['id'] in self.state['answers']
        elif i < 18:
            n = i-9
            out.update(title=CELL_NOTES[n-1][0], text=CELL_NOTES[n-1][1], tag=f'실습 · {n}/8', cell=n, code=(ROOT/'cells'/f'cell{n}.py').read_text(encoding='utf-8'))
            out['code_explanation'] = CELL_GUIDES[n]['code']
            out['theory_link'] = CELL_GUIDES[n]['theory']
            out['result'] = self.state['results'].get(str(n))
            if out['result']: out['result_explanation'] = out['result'].get('explanation', '이전 버전 결과: 실제 stdout을 확인하세요.')
            q = PREDICTIONS.get(n)
            out['can_run'] = out['result'] is None and (not q or q['id'] in self.state['answers'])
            if q:
                out['question'] = {'id':q['id'], 'prompt':q['prompt']}
                if q['id'] in self.state['hints']: out['hint'] = q['hint']
                if q['id'] in self.state['answers']: out['answer'] = self.state['answers'][q['id']]
                if out['result']:
                    out['feedback'] = dict(explanation=q['explanation'], rubric=q['rubric'], grading='자동 의미 채점 없음 · 진행자 검토')
            out['can_next'] = out['result'] is not None
        else:
            out.update(title='당신의 SVM 설계', tag='미니 과제 · 전이', text=MINI_PROMPT, attempts=self.state['attempts'], final=self.state['final'], reflection=self.state['reflection'], can_next=False)
        if out.get('question') and not out.get('answer'):
            out['continuation'] = out['question']['prompt']
        elif out.get('cell') and not out.get('result'):
            out['continuation'] = '실제로 이 셀을 실행할까요?'
        elif i == 17:
            out['continuation'] = '미니 실습과제로 넘어갈까요?'
        elif i < 18:
            out['continuation'] = '다음 화면으로 진행할까요?' if i < 10 else '다음 셀로 진행할까요?'
        else:
            out['continuation'] = '자신의 설계와 비교 성찰을 확인하세요. 이메일은 별도 동의가 필요합니다.'
        events = self.events()
        replies = {e['payload']['to_seq']:e['payload']['text'] for e in events if e['type']=='facilitator_reply'}
        out['clarifications'] = [dict(seq=e['seq'], text=e['payload']['text'], reply=replies.get(e['seq'])) for e in events if e['type']=='clarification' and e['index']==i]
        return out

    def act(self, action, data):
        # HTTPServer is deliberately single-threaded; snapshot and events commit together.
        old = json.loads(json.dumps(self.state))
        try:
            with self.db:
                i = self.state['index']
                if action == 'next':
                    if i >= 18 or not self.view()['can_next']: raise ValueError('현재 질문에 답하거나 셀을 실행한 뒤 다음으로 이동하세요.')
                    self.record('navigation', {'request':'next', 'from':i, 'to':i+1})
                    self.state['index'] += 1
                    self.record('slide_shown', {'index':i+1, 'script':self.view()['text']})
                    if self.view().get('cell'):
                        self.record('code_explanation_shown', {'cell':self.view()['cell'], 'theory':self.view()['theory_link'], 'code':self.view()['code_explanation']})
                    q = self.view().get('question')
                    if q: self.record('question_shown', q)
                elif action in ('answer', 'hint', 'unsure'):
                    q = self.current_question()
                    if not q: raise ValueError('판단 질문이 아닙니다.')
                    if q['id'] in self.state['answers']: raise ValueError('답변은 기록되었습니다. 보완은 추가 질문으로 남기세요.')
                    if action in ('hint', 'unsure'):
                        if action == 'unsure':
                            self.record('unsure', {'id':q['id'], 'text':self.require_text(data.get('text')), 'assessment':'not_an_answer'})
                        if q['id'] not in self.state['hints']:
                            self.state['hints'].append(q['id'])
                            self.record('hint', {'id':q['id'], 'text':q['hint']})
                    else:
                        text = self.require_text(data.get('text'))
                        self.state['answers'][q['id']] = text
                        self.record('answer', {'id':q['id'], 'text':text, 'assessment':'pending_human_review'})
                        if i < 10:
                            self.record('feedback_shown', {'id':q['id'], 'explanation':q['explanation'], 'rubric':q['rubric']})
                elif action == 'clarification':
                    self.record('clarification', {'text':self.require_text(data.get('text')), 'reply_status':'pending_facilitator'})
                elif action == 'facilitator_reply':
                    reference = next((e for e in self.events() if e['seq']==data.get('to_seq') and e['type']=='clarification'),None)
                    if reference is None: raise ValueError('실제 추가 질문의 이벤트 seq를 지정하세요.')
                    self.record('facilitator_reply', {'to_seq':reference['seq'], 'text':self.require_text(data.get('text')), 'source':'facilitator_supplied_not_automatically_generated'})
                elif action == 'run':
                    if not 10 <= i < 18: raise ValueError('실습 셀이 아닙니다.')
                    n = i-9
                    if str(n) in self.state['results']: raise ValueError('이미 실행했습니다. 저장된 결과를 확인하세요.')
                    if not self.view()['can_run']: raise ValueError('실행 전 예측에 먼저 답하세요. 모르겠다는 실제 응답도 기록할 수 있습니다.')
                    from .practice import run_cell
                    result, self.namespace = run_cell(n, self.namespace, self.folder / 'outputs', self.record)
                    self.state['results'][str(n)] = result
                    self.record('cell_executed', {'cell':n, **result})
                    self.record('result_explanation_shown', {'cell':n, 'text':result['explanation'], 'source_sha256':result['source_sha256']})
                    q = self.current_question()
                    if q: self.record('feedback_shown', {'id':q['id'], 'explanation':q['explanation'], 'rubric':q['rubric']})
                elif action in ('attempt', 'finalize'):
                    if i != 18: raise ValueError('먼저 이론과 실습을 완료하세요.')
                    if self.state['final'] is not None: raise ValueError('최종 평가 뒤에는 설계를 변경할 수 없습니다.')
                    from .practice import mini_attempt, mini_final
                    if action == 'attempt':
                        result = mini_attempt(data)
                        result['id'] = len(self.state['attempts'])+1
                        self.state['attempts'].append(result)
                        self.record('assignment_attempt', result)
                    else:
                        if len(self.state['attempts']) < 2: raise ValueError('두 번 이상 직접 시도한 뒤 비교하세요.')
                        reflection = self.require_text(data.get('reflection'))
                        chosen = next((x for x in self.state['attempts'] if x['id']==data.get('id')), None)
                        if chosen is None: raise ValueError('실제 시도 번호를 선택하세요.')
                        self.state['final'] = mini_final(chosen)
                        self.state['reflection'] = reflection
                        self.record('assignment_finalized', {'chosen':chosen['id'], 'reflection':reflection, **self.state['final']})
                else: raise ValueError('알 수 없는 동작입니다.')
                self.save()
        except Exception as exc:
            self.state = old
            # Failed computations may mutate the namespace; discard, never claim completion.
            if action == 'run': self.namespace = None
            with self.db:
                self.record('action_failed', {'action':action, 'error':str(exc)})
            raise
        return self.view()

    @staticmethod
    def require_text(value):
        if not isinstance(value, str) or not value.strip(): raise ValueError('빈 입력은 제출할 수 없습니다.')
        if len(value) > 12000: raise ValueError('입력은 12000자 이하로 작성하세요.')
        return value # exact learner wording, including whitespace
