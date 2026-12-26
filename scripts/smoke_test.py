"""실제 브라우저·노트북 smoke test. 모든 입력은 mode=test이며 학생 수행이 아님."""
import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=ROOT/'smoke_output'
OUT.mkdir(exist_ok=True)

def main():
    import nbformat
    from nbclient import NotebookClient
    from playwright.sync_api import sync_playwright, expect
    import numpy, sklearn, matplotlib
    summary={'mode':'test','student_completion':False,
             'environment':{'python':platform.python_version(),'platform':platform.system(),'numpy':numpy.__version__,'sklearn':sklearn.__version__,'matplotlib':matplotlib.__version__}}
    tests=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=ROOT,text=True,capture_output=True)
    # Normalize machine-specific traceback roots only if a test fails, not metric data.
    (OUT/'unit_tests.txt').write_text((tests.stdout+tests.stderr).replace(str(ROOT),'<PACKAGE_ROOT>'),encoding='utf-8')
    assert tests.returncode==0,tests.stdout+tests.stderr
    summary['unit_tests']='PASS; see unit_tests.txt'
    with tempfile.TemporaryDirectory(prefix='svm-smoke-') as temp:
        temp=Path(temp)
        session=temp/'browser-session'
        proc=subprocess.Popen([sys.executable,'start.py','--port','0','--session',str(session),'--mode','test','--no-browser'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            url=proc.stdout.readline().strip()
            assert url.startswith('http://127.0.0.1:'),url
            with sync_playwright() as pw:
                browser=pw.chromium.launch(headless=True)
                page=browser.new_page(viewport={'width':1440,'height':1100},device_scale_factor=1)
                errors=[];console_errors=[]
                page.on('pageerror',lambda exc:errors.append(str(exc)))
                page.on('console',lambda msg:console_errors.append(msg.text) if msg.type=='error' else None)
                page.goto(url);page.wait_for_selector('#title:text("선을 긋는")')
                assert page.evaluate("""() => {const rect=e=>e.getBBox(); return [...document.querySelectorAll('svg circle')].every(c=>[...document.querySelectorAll('svg text')].every(t=>{let a=rect(c),b=rect(t);return a.x+a.width<b.x || b.x+b.width<a.x || a.y+a.height<b.y || b.y+b.height<a.y}))}"""), 'diagram labels overlap points'
                page.screenshot(path=str(OUT/'live_desktop.png'),full_page=True)
                def wait_ready():expect(page.locator('#status')).to_have_text('',timeout=180000)
                cli=subprocess.run([sys.executable,'scripts/agent.py','--url',url,'next'],cwd=ROOT,capture_output=True,text=True)
                assert cli.returncode==0,cli.stderr
                expect(page.locator('#title')).to_have_text('마진은 경계 주변의 안전 거리',timeout=7000)
                question_count=0
                for i in range(1,10):
                    if page.locator('#answer').count():
                        question_count+=1
                        assert page.locator('#next').is_disabled()
                        assert '해설 · 답변 후 공개' not in page.locator('#interaction').inner_text()
                        if question_count==1:
                            expect(page.locator('#unsure')).to_be_visible()
                            page.locator('#unsure').click();wait_ready()
                            assert page.locator('#answer').is_visible()
                            assert page.locator('#next').is_disabled()
                            assert page.locator('.feedback').count()==0
                            assert page.locator('.hint').is_visible()
                            page.locator('summary').click()
                            page.locator('#clarification').fill('TEST ONLY: 용어를 다시 설명해 주세요.')
                            page.locator('#ask').click();page.wait_for_selector('#status:text("질문을 기록")')
                            assert page.locator('#next').is_disabled()
                            events_now=page.request.get(url+'api/events').json()
                            seq=next(e['seq'] for e in reversed(events_now) if e['type']=='clarification')
                            reply=subprocess.run([sys.executable,'scripts/agent.py','--url',url,'facilitator_reply','--to-seq',str(seq),'--text','TEST ONLY: 활성 제약 정의를 확인하세요.'],cwd=ROOT,capture_output=True,text=True)
                            assert reply.returncode==0,reply.stderr
                            expect(page.locator('.clarification-thread')).to_contain_text('TEST ONLY: 활성 제약 정의를 확인하세요.',timeout=7000)
                            expect(page.locator('#continuation')).to_have_text(page.locator('.question h2').inner_text())
                            assert page.locator('#next').is_disabled()
                            page.locator('#answer').fill('<script>alert("TEST")</script> TEST ONLY: 경계는 무조건 변한다.')
                        else:page.locator('#answer').fill('TEST ONLY: 자동화 경로 검증용 입력. 학생 답변 아님.')
                        page.locator('#submitAnswer').click();wait_ready()
                        assert page.locator('.feedback').is_visible()
                        assert page.locator('#next').is_enabled()
                        if question_count==1:page.screenshot(path=str(OUT/'question_feedback.png'),full_page=True)
                    page.locator('#next').click();wait_ready()
                assert question_count==5
                for n in range(1,9):
                    assert page.locator('#next').is_disabled()
                    expect(page.locator('.code-explanation')).to_be_visible()
                    assert page.locator('.code-explanation li').count()>=2
                    assert page.locator('.result-explanation').count()==0
                    if n in (4,6,8):
                        assert page.locator('#run').is_disabled(), 'prediction must gate execution in UI'
                        assert page.locator('#answer').is_visible()
                        assert page.locator('.feedback').count()==0
                        page.locator('#answer').fill('TEST ONLY: 실제 결과 전에 작성한 예측. 학생 응답 아님.')
                        page.locator('#submitAnswer').click();wait_ready()
                        assert page.locator('.feedback').count()==0
                        assert page.locator('#run').is_enabled()
                    page.locator('#run').click();wait_ready()
                    assert '실제 실행 결과' in page.locator('#output').inner_text()
                    actual=page.request.get(url+'api/state').json()
                    expect(page.locator('.result-explanation p')).to_have_text(actual['result_explanation'])
                    if n in (4,6,8): assert page.locator('.feedback').is_visible()
                    assert page.locator('#run').is_disabled()
                    if n==6:page.screenshot(path=str(OUT/'parameter_comparison.png'),full_page=True)
                    page.locator('#next').click();wait_ready()
                assert page.locator('#C').input_value()==''
                assert page.locator('#kernel').input_value()==''
                assert page.locator('#gamma').input_value()==''
                assert page.locator('#finalize').is_disabled()
                for c in ['0.1','1']:
                    page.locator('#kernel').select_option('rbf');page.locator('#C').fill(c);page.locator('#gamma').fill('scale');page.locator('#reason').fill('TEST ONLY: UI 시험 파라미터, 학생 선택이 아님.')
                    page.locator('#attempt').click();wait_ready()
                page.locator('#chosen').fill('2');page.locator('#reflection').fill('TEST ONLY: 두 CV 결과를 읽는 최종 확정 경로 시험. 학생 성찰이 아님.')
                page.on('dialog',lambda dialog:dialog.accept())
                page.locator('#finalize').click();wait_ready()
                assert '확정된 최종 테스트' in page.locator('#interaction').inner_text()
                assert page.locator('#attempt').count()==0
                page.reload();page.wait_for_selector('h2:text("확정된 최종 테스트")')
                # Mobile layout and accessible focus-size checks on initial independent test session are unnecessary:
                # current final state is also a dense mobile stress case.
                page.set_viewport_size({'width':390,'height':844})
                page.screenshot(path=str(OUT/'live_mobile.png'),full_page=True)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'mobile page overflow'
                summary['browser']={'engine':browser.version,'judgment_questions':question_count,'executed_cells':8,'mini_attempts':2,'finalization':'PASS','reload_persistence':'PASS','agent_cli_live_sync':'PASS','diagram_label_overlap':'none','mobile_width':390,'page_errors':errors,'console_errors':console_errors}
                assert not errors,errors
                assert not console_errors,console_errors
                deck=browser.new_page(viewport={'width':1440,'height':1100})
                deck_errors=[];deck.on('pageerror',lambda exc:deck_errors.append(str(exc)))
                deck.goto((ROOT/'theory.html').as_uri());deck.wait_for_selector('.slide.active')
                assert deck.locator('.slide').count()==10
                assert deck.locator('svg').count()==10
                deck.screenshot(path=str(OUT/'theory_deck.png'),full_page=True)
                for _ in range(9):deck.locator('#next').click()
                assert deck.locator('#counter').inner_text()=='10 / 10'
                deck.reload();assert deck.locator('#counter').inner_text()=='10 / 10'
                assert not deck_errors,deck_errors
                summary['standalone_deck']={'slides':10,'svg_diagrams':10,'navigation_and_reload':'PASS','page_errors':deck_errors}
                browser.close()
        finally:
            proc.terminate();proc.wait(timeout=10);proc.stdout.close();proc.stderr.close()
        from svm_lab.core import Lesson
        from svm_lab.mail import export_record,send_record,consent_phrase
        lesson=Lesson(session,mode='test')
        manifest=export_record(lesson,temp/'export','학번','테스트','nobody@example.invalid')
        try:send_record(lesson,manifest,consent_phrase(manifest))
        except ValueError as exc:summary['email']={'local_export':'PASS','real_send':'NOT performed','test_mode_send_blocked':str(exc)}
        else:raise AssertionError('test-mode send must be blocked')
        events=lesson.events()
        assert all(e['mode']=='test' for e in events)
        assert sum(e['type']=='answer' for e in events)==8
        for n in (4,6,8):
            answer=next(e for e in events if e['type']=='answer' and e['payload']['id']==f'P{n}')
            execution=next(e for e in events if e['type']=='cell_executed' and e['payload']['cell']==n)
            assert answer['seq'] < execution['seq']
        assert sum(e['type']=='cell_executed' for e in events)==8
        assert sum(e['type']=='assignment_finalized' for e in events)==1
        assert not any(e['type']=='email_accepted' for e in events)
        for action,data in [('attempt',{}),('finalize',{'id':1,'reflection':'TEST ONLY'})]:
            try:lesson.act(action,data)
            except ValueError:pass
            else:raise AssertionError('must lock final assignment')
        summary['events']={'count':len(lesson.events()),'all_test_mode':True,'student_session_created':False,'final_lock':'PASS'}
        (OUT/'test_events.jsonl').write_text(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in lesson.events()),encoding='utf-8')
        (OUT/'test_export.md').write_text(Path(manifest['record']).read_text(encoding='utf-8'),encoding='utf-8')
        for name in ['comparison.json','test_result.json','comparison.png','boundary.png','confusion.png']:
            (OUT/name).write_bytes((session/'outputs'/name).read_bytes())
        lesson.db.close()
        # A real isolated Jupyter kernel, not exec pretending to be notebook execution.
        kernels=temp/'jupyter/kernels/svm-validation';kernels.mkdir(parents=True)
        (kernels/'kernel.json').write_text(json.dumps({'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],'display_name':'SVM validation','language':'python'}))
        os.environ['JUPYTER_PATH']=str(temp/'jupyter')+os.pathsep+os.environ.get('JUPYTER_PATH','')
        nb=nbformat.read(ROOT/'SVM_practice.ipynb',as_version=4)
        NotebookClient(nb,timeout=180,kernel_name='svm-validation',resources={'metadata':{'path':str(temp)}}).execute()
        code=[c for c in nb.cells if c.cell_type=='code']
        assert len(code)==8 and all(c.execution_count is not None for c in code)
        assert not any(o.output_type=='error' for c in code for o in c.outputs)
        nb.metadata['validation']={'mode':'developer','student_completion':False,'executed_with':'real isolated Jupyter kernel'}
        nbformat.write(nb,OUT/'SVM_executed_DEVELOPER.ipynb')
        summary['notebook']={'real_kernel':True,'code_cells_executed':len(code),'errors':0,'student_notebook_outputs':'empty; separately distributed'}
    (OUT/'smoke_report.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
