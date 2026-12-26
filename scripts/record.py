"""서버를 종료한 뒤 사용하는 기록 export/send CLI. 기본 동작은 로컬뿐."""
import argparse
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from svm_lab.core import Lesson
from svm_lab.mail import export_record,send_record,consent_phrase

p=argparse.ArgumentParser()
p.add_argument('--session',type=Path,default=ROOT/'runtime/student')
p.add_argument('--mode',choices=['student','test','developer'],default='student')
sub=p.add_subparsers(dest='command',required=True)
exp=sub.add_parser('export');exp.add_argument('--student-id',required=True);exp.add_argument('--name',required=True);exp.add_argument('--recipient',required=True);exp.add_argument('--out',type=Path,default=ROOT/'runtime/export')
send=sub.add_parser('send');send.add_argument('--manifest',type=Path,required=True);send.add_argument('--consent',required=True)
sub.add_parser('status')
a=p.parse_args()
if not (a.session/'session.sqlite').is_file():p.error('기존 세션이 없습니다. 먼저 start.py로 실제 학습을 진행하세요.')
lesson=Lesson(a.session,a.mode)
try:
    if a.command=='export':
        manifest=export_record(lesson,a.out,a.student_id,a.name,a.recipient)
        print(json.dumps(manifest,ensure_ascii=False,indent=2))
        print('LOCAL ONLY: 전송하지 않았습니다. 첨부를 읽고 수신자·개인정보를 확인하세요.')
        print('직접 검토한 뒤 전송하려는 경우에만 필요한 동의 문구:')
        print(consent_phrase(manifest))
    elif a.command=='send':
        manifest=json.loads(a.manifest.read_text(encoding='utf-8'))
        receipt=send_record(lesson,manifest,a.consent)
        # Read back the exact local target before claiming SMTP acceptance.
        matches=[e for e in lesson.events() if e['type']=='email_accepted' and e['payload']==receipt]
        if not matches:raise RuntimeError('전송 접수 기록을 재확인하지 못했습니다.')
        print(json.dumps(receipt,ensure_ascii=False,indent=2))
        print('SMTP 접수 기록만 확인했습니다. 수신함 도착은 검증되지 않았습니다. 기록은 삭제하지 않습니다.')
    else:print(json.dumps(lesson.view(),ensure_ascii=False,indent=2))
except (ValueError,OSError) as exc:p.exit(1,str(exc)+'\n')
finally:lesson.db.close()
