"""로컬 내보내기와 실제 전송을 분리한다. SMTP 접수는 전달 확인이 아니다."""
import hashlib
import json
import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path


def validate_identity(student_id,name,recipient):
    for field in (student_id,name,recipient):
        if not isinstance(field,str) or not field.strip() or '\n' in field or '\r' in field: raise ValueError('학번·이름·수신자에 빈 값/줄바꿈을 사용할 수 없습니다.')
    if not re.fullmatch(r'[^\s<>@]+@[^\s<>@]+\.[^\s<>@]+',recipient): raise ValueError('수신자 이메일 형식을 확인하세요.')


def export_record(lesson,folder,student_id,name,recipient):
    validate_identity(student_id,name,recipient)
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True)
    with lesson.db:
        lesson.record('export_requested',dict(student_id=student_id,name=name,recipient=recipient,scope='all session events; local only'))
    events=lesson.events()
    meta=dict(student_id=student_id,name=name,recipient=recipient,mode=lesson.state['mode'],session_id=lesson.state['session_id'],finalized=lesson.state['final'] is not None)
    lines=['# SVM 통합 학습 기록', '', '**이 문서는 실제 이벤트만 내보냅니다. test/developer 모드는 학생 수행 기록이 아닙니다.**', '', '## 제출 정보', '```json',json.dumps(meta,ensure_ascii=False,indent=2),'```','', '## 최종 과제 및 비교 성찰','```json',json.dumps({'attempts':lesson.state['attempts'],'final':lesson.state['final'],'reflection':lesson.state['reflection']},ensure_ascii=False,indent=2),'```','','## 시간순 원문 이벤트 (UTC)','각 이벤트의 mode와 type을 확인하세요. 자동 의미 채점은 하지 않습니다.','']
    lines.extend('    '+json.dumps(e,ensure_ascii=False) for e in events)
    record=folder/'learning_record.md'
    record.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    (folder/'events.jsonl').write_text(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in events),encoding='utf-8')
    digest=hashlib.sha256(record.read_bytes()).hexdigest()
    msg=EmailMessage(); msg['To']=recipient; msg['Subject']=f'[{student_id}_{name}] SVM Agentic Learning 학습 결과'; msg['X-Unsent']='1'
    msg.set_content('첨부 학습 기록에는 답변 원문·추가 질문·실행 결과·설계 이력과 세션 모드가 포함됩니다. 로컬 초안이며 아직 전송되지 않았습니다.')
    msg.add_attachment(record.read_bytes(),maintype='text',subtype='markdown',filename='learning_record.md')
    eml=folder/'draft.eml'; eml.write_bytes(msg.as_bytes())
    manifest=dict(**meta,record=str(record),eml=str(eml),sha256=digest,subject=msg['Subject'])
    (folder/'export_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    return manifest


def consent_phrase(manifest):
    return f"SEND {manifest['recipient']} {manifest['sha256']}"


def send_record(lesson,manifest,consent):
    if consent != consent_phrase(manifest): raise ValueError('수신자와 첨부 SHA256에 대한 정확한 명시적 동의가 필요합니다.')
    if lesson.state['mode']!='student': raise ValueError('test/developer 세션은 실제 발송할 수 없습니다.')
    if lesson.state['final'] is None: raise ValueError('미니 과제를 확정한 뒤 발송하세요.')
    if not manifest.get('finalized'): raise ValueError('과제 확정 전에 만든 초안입니다. 최종 결과를 다시 내보내고 동의하세요.')
    if not re.fullmatch(r'\d{4,20}',manifest['student_id']): raise ValueError('실제 학번을 확인하세요. 학번 자리표시자는 발송할 수 없습니다.')
    validate_identity(manifest['student_id'],manifest['name'],manifest['recipient'])
    content=Path(manifest['record']).read_bytes()
    if hashlib.sha256(content).hexdigest()!=manifest['sha256']: raise ValueError('내보낸 첨부가 변경되었습니다. 다시 내보내고 동의하세요.')
    if manifest['session_id']!=lesson.state['session_id']: raise ValueError('다른 세션의 기록입니다.')
    if any(e['type']=='email_accepted' and e['payload'].get('sha256')==manifest['sha256'] for e in lesson.events()): raise ValueError('이 기록은 이미 SMTP 접수되었습니다. 중복 발송을 차단합니다.')
    host=os.environ.get('SVM_SMTP_HOST'); sender=os.environ.get('SVM_SMTP_USER'); password=os.environ.get('SVM_SMTP_PASSWORD')
    if not all((host,sender,password)): raise ValueError('환경변수 SVM_SMTP_HOST, SVM_SMTP_USER, SVM_SMTP_PASSWORD가 필요합니다. 인증정보를 패키지에 저장하지 마세요.')
    validate_identity(manifest['student_id'],manifest['name'],sender)
    msg=EmailMessage(); msg['From']=sender;msg['To']=manifest['recipient'];msg['Subject']=manifest['subject'];msg['Message-ID']=make_msgid()
    msg.set_content('학생이 첨부 내용과 수신자를 확인하고 발송에 동의한 SVM 학습 기록입니다.')
    msg.add_attachment(content,maintype='text',subtype='markdown',filename='learning_record.md')
    with lesson.db: lesson.record('email_consent',dict(recipient=manifest['recipient'],sha256=manifest['sha256'],consent=consent))
    try:
        with smtplib.SMTP_SSL(host,int(os.environ.get('SVM_SMTP_PORT','465')),context=ssl.create_default_context(),timeout=30) as smtp:
            smtp.login(sender,password)
            refused=smtp.send_message(msg,from_addr=sender,to_addrs=[manifest['recipient']])
            if refused: raise RuntimeError('SMTP 수신자 거부')
    except Exception as exc:
        with lesson.db: lesson.record('email_failed',{'error_type':type(exc).__name__,'delivery':'unknown; inspect Sent/provider before retry'})
        raise
    receipt=dict(message_id=msg['Message-ID'],sha256=manifest['sha256'],recipient=manifest['recipient'],status='smtp_accepted_not_delivery_verified')
    with lesson.db: lesson.record('email_accepted',receipt)
    return receipt
