"""cells/와 content.py에서 노트북·고정 대본·인쇄용 이론 덱 생성."""
import html
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from svm_lab.content import SLIDES,CELL_NOTES,MINI_PROMPT,CELL_GUIDES,PREDICTIONS,RESULT_TEMPLATES
import nbformat

nb=nbformat.v4.new_notebook()
nb.metadata.kernelspec=dict(display_name='Python 3 (SVM)',language='python',name='python3')
nb.metadata.language_info=dict(name='python',version='3.11')
nb.cells=[nbformat.v4.new_markdown_cell('# SVM · 경계의 이유\n\n이 노트북은 8개 실습 셀의 단일 출처 사본입니다. 위에서 아래로 같은 커널에서 실행하세요. **노트북 직접 실행은 웹 학습 이벤트로 기록되지 않습니다.** 통합 기록은 `python start.py`로 진행하세요. 실제 수치는 실행 후에만 확인하며 배포본 출력은 비워 둡니다. 테스트를 보고 모델을 재선택하지 마세요. 그래프는 `outputs/`에 저장됩니다.')]
script=['# SVM 통합 Agentic Learning 고정 대본','', '이 문서는 svm_lab/content.py에서 생성됩니다. 고정 설명과 질문은 원문 그대로 읽습니다. 판단 답변 전에 해설·루브릭을 보여주지 않습니다. 실제 학생 응답 없이 자동 진행하지 않습니다. 추가 질문은 기록하고 답변한 뒤 같은 판단 질문으로 돌아옵니다.','']
script.extend(['## 공통 응답 분기', '오답: 자동으로 맞았다고 하지 않습니다. 답변 원문을 남기고 고정 확인 설명과 검토 기준으로 맞는 부분·보완 부분만 진행자가 확인합니다.', '모름: 모르겠어요·힌트 버튼을 누르면 원문과 힌트를 기록하고 같은 질문에서 기다립니다. 다시 생각한 응답 또는 실제 모르겠다는 답을 제출한 뒤, 실습이면 별도 실행 동의를 받습니다.', '추가 질문: 실제 질문과 진행자 답변을 연결 기록하고 원래 고정 질문으로 복귀합니다. 이해했다고 추정하거나 자동으로 다음 단계로 넘어가지 않습니다.', '기초 Python import·print 문법은 선수 학습으로 두고 이론과 연결되는 새 함수·인자·출력 의미를 빠짐없이 설명합니다.', ''])
sections=[]
for i,s in enumerate(SLIDES,1):
    script.extend([f'## 이론 {i}. {s["title"]}', '', '**고정 설명**',s['text'],'','**핵심 문장**',s['takeaway'],''])
    q=s.get('question')
    if q:
        script.extend(['**고정 판단 질문 · 반드시 대기**',q['prompt'],'','**요청 시 힌트**',q['hint'],'','**답변 후 공개 해설**',q['explanation'],'','**검토자 루브릭 · 0~3점, 자동 판정 금지**',*['- '+r for r in q['rubric']],''])
    script.extend(['**진행 질문**','다음 화면으로 진행할까요?',''])
    sections.append(f'<section class="slide" id="slide{i}"><p class="kicker">SVM / {i:02d} OF 10</p><h1>{html.escape(s["title"])}</h1><div class="diagram" data-type="{s["diagram"]}"></div><p class="body">{html.escape(s["text"])}</p><p class="key">{html.escape(s["takeaway"])}</p>'+ (f'<div class="q"><b>{q["id"]} · 판단 질문</b><p>{html.escape(q["prompt"])}</p><p class="small">답변과 해설은 통합 학습 앱에서 진행합니다.</p></div>' if q else '')+'</section>')
for n,(title,text) in enumerate(CELL_NOTES,1):
    guide = CELL_GUIDES[n]
    explanation = '\n'.join(f'{i}. {line}' for i,line in enumerate(guide['code'],1))
    q = PREDICTIONS.get(n)
    before = f'## 셀 {n}. {title}\n\n{text}\n\n**이론 연결**: {guide["theory"]}\n\n**코드 설명 — 생략하지 않음**\n{explanation}'
    if q: before += '\n\n**실행 전 예측 — 먼저 답을 쓰고 멈추세요**\n'+q['prompt']+'\n\n나의 예측: (직접 작성)'
    nb.cells.append(nbformat.v4.new_markdown_cell(before))
    nb.cells.append(nbformat.v4.new_code_cell((ROOT/f'cells/cell{n}.py').read_text(encoding='utf-8')))
    if n in (6,7,8):
        image={6:'comparison.png',7:'boundary.png',8:'confusion.png'}[n]
        nb.cells.append(nbformat.v4.new_markdown_cell(f'실행 후 생성된 그림: ![{title}](outputs/{image})'))
    script.extend([before, ''])
    if q:
        script.extend(['**요청 시 힌트**', q['hint'], '**실행 후 확인 설명 — 정오와 무관하게**', q['explanation'], '**진행자 검토 기준 (자동 채점 없음)**', *['- '+r for r in q['rubric']], ''])
    script.extend(['**실행 동의**', '실제로 이 셀을 실행할까요?', '**실행 후 결과 설명 템플릿**', '중괄호는 실행한 namespace의 값으로만 채웁니다. status의 result_explanation 원문을 읽으세요. 미실행 상태에서는 공개하지 않습니다.', RESULT_TEMPLATES[n], '**진행 동의**', '미니 실습과제로 넘어갈까요?' if n==8 else '다음 셀로 진행할까요?', ''])
nb.cells.append(nbformat.v4.new_markdown_cell('## 미니 과제 — 학생이 직접 입력\n\n'+MINI_PROMPT+'\n\n- kernel: **미입력**\n- C: **미입력**\n- gamma: **미입력**\n- 선택 이유: **미입력**\n- 두 시도 비교와 최종 선택 이유: **미입력**\n\n통합 앱 마지막 단계에서 제출하세요. 학생의 답을 자동 생성하지 않습니다.'))
script.extend(['## 미니 과제',MINI_PROMPT,'','## 정리와 내보내기','기록에 포함되는 답변·질문·실행 결과·설계 이력을 확인하세요. 학번과 수신자를 확인한 뒤 로컬 내보내기를 진행할까요?','이메일 발송은 선택입니다. 명시적 발송 동의가 없으면 초안만 보관합니다.'])
nbformat.write(nb,ROOT/'SVM_practice.ipynb')
(ROOT/'lesson_script.md').write_text('\n'.join(script)+'\n',encoding='utf-8')
# Standalone reference deck: uses the identical diagram function, never contains answer keys.
js=(ROOT/'web/app.js').read_text(encoding='utf-8')
diagram_code=js[js.index('const esc='):js.index('async function action')].replace('let state,busy=false;','')
css='''body{margin:0;background:#172c2b;color:#172c2b;font-family:"Apple SD Gothic Neo","Malgun Gothic",Arial,sans-serif}.slide{display:none;box-sizing:border-box;background:#f7f5ee;min-height:100vh;padding:38px clamp(25px,6vw,100px) 85px}.slide.active{display:block}.kicker{font-size:13px;letter-spacing:3px;color:#137b70}h1{font-size:clamp(30px,3.6vw,56px);line-height:1.2;letter-spacing:-1.5px}.body{font-size:clamp(18px,1.75vw,25px);line-height:1.75;word-break:keep-all}.key{color:#137b70;font-size:20px;font-weight:700}.diagram{background:#fffefa;border:1px solid #cbd3cb}svg{display:block;width:100%;max-height:280px}svg text{font-family:inherit;fill:#172c2b}.q{border-top:1px solid #cbd3cb;margin-top:20px;padding-top:15px;font-size:18px}.small{font-size:12px;color:#526660}nav{position:fixed;bottom:0;left:0;right:0;background:#172c2b;padding:12px 25px;color:white;display:flex;justify-content:space-between;align-items:center}button{background:#f7f5ee;border:0;padding:12px 20px;color:#172c2b;cursor:pointer;min-height:44px}a{color:#bbdfd2}:focus-visible{outline:3px solid #ac502b;outline-offset:3px}@media print{.slide{display:block!important;min-height:auto;height:auto;break-after:page;padding:20px}nav{display:none}.body{font-size:14pt}h1{font-size:26pt}svg{max-height:200px}}'''
html_doc='<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SVM 이론 · 10장</title><style>'+css+'</style></head><body>'+''.join(sections)+'<nav><button id="prev">← 이전</button><span id="counter"></span><span>참고 덱 · 통합 기록은 start.py</span><button id="next">다음 →</button></nav><script>'+diagram_code+'''\nconst slides=[...document.querySelectorAll('.slide')];
let idx=Math.max(0,Math.min(9,Number(localStorage.getItem('svm-theory-index'))||0));
document.querySelectorAll('.diagram').forEach(d=>d.innerHTML=diagram(d.dataset.type));
function show(){slides.forEach((s,i)=>s.classList.toggle('active',i===idx));document.getElementById('counter').textContent=`${idx+1} / 10`;document.getElementById('prev').disabled=idx===0;document.getElementById('next').disabled=idx===9;localStorage.setItem('svm-theory-index',idx)}
document.getElementById('prev').onclick=()=>{idx=Math.max(0,idx-1);show()};document.getElementById('next').onclick=()=>{idx=Math.min(9,idx+1);show()};document.onkeydown=e=>{if(e.key==='ArrowRight')document.getElementById('next').click();if(e.key==='ArrowLeft')document.getElementById('prev').click()};show();
</script></body></html>'''
(ROOT/'theory.html').write_text(html_doc,encoding='utf-8')
print('Generated: SVM_practice.ipynb (8 code cells), lesson_script.md, theory.html (10 slides)')
