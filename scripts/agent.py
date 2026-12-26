"""실행 중인 단일 서버를 사용하는 진행자 CLI. 학생의 실제 입력만 전달하세요."""
import argparse
import json
import re
import sys
import urllib.request
import urllib.error
from urllib.parse import urlparse

p=argparse.ArgumentParser()
p.add_argument('--url',default='http://127.0.0.1:8765/')
p.add_argument('action',choices=['status','events','next','answer','hint','unsure','run','clarification','facilitator_reply','attempt','finalize'])
p.add_argument('--text');p.add_argument('--to-seq',type=int);p.add_argument('--json-file',type=__import__('pathlib').Path)
a=p.parse_args()
u=urlparse(a.url)
if u.scheme!='http' or u.hostname not in ('127.0.0.1','localhost') or u.username or u.password:p.error('localhost HTTP 서버만 사용할 수 있습니다.')
url=f'http://{u.netloc}/'
try:
    if a.action in ('status','events'):
        with urllib.request.urlopen(url+'api/'+('state' if a.action=='status' else 'events'),timeout=10) as r:result=json.load(r)
    else:
        with urllib.request.urlopen(url,timeout=10) as r:html=r.read().decode()
        token=re.search(r'name="csrf-token" content="([^"]+)"',html).group(1)
        data=json.loads(a.json_file.read_text(encoding='utf-8')) if a.json_file else {}
        if a.text is not None:data['text']=a.text
        if a.to_seq is not None:data['to_seq']=a.to_seq
        req=urllib.request.Request(url+'api/action',data=json.dumps({'action':a.action,'data':data},ensure_ascii=False).encode(),headers={'Content-Type':'application/json','X-CSRF-Token':token})
        with urllib.request.urlopen(req,timeout=180) as r:result=json.load(r)
    print(json.dumps(result,ensure_ascii=False,indent=2))
except urllib.error.HTTPError as exc:
    p.exit(1,exc.read().decode()+'\n')
except (OSError,ValueError) as exc:p.exit(1,str(exc)+'\n')
