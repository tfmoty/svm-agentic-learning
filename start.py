"""python start.py — loopback-only deterministic learning server."""
import argparse
import json
import secrets
import sys
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
from svm_lab.core import Lesson

ROOT=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser(description='SVM 통합 학습 — localhost 전용')
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--session',type=Path,default=ROOT/'runtime'/'student')
    p.add_argument('--mode',choices=['student','test','developer'],default='student')
    p.add_argument('--no-browser',action='store_true')
    args=p.parse_args()
    # Fail before a lesson begins if execution dependencies are unavailable.
    try:
        import sklearn, numpy, matplotlib
    except ImportError as exc:
        p.exit(1,f'실행 의존성이 없습니다: {exc}. README의 설치 명령을 실행하세요.\n')
    lesson=Lesson(args.session,args.mode)
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def reply(self,code,body,mime='application/json; charset=utf-8'):
            raw=body if isinstance(body,bytes) else (body if isinstance(body,str) else json.dumps(body,ensure_ascii=False)).encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers();self.wfile.write(raw)
        def authorized_host(self):
            return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
        def do_GET(self):
            if not self.authorized_host(): return self.reply(403,{'error':'Host not allowed'})
            path=urlparse(self.path).path
            if path=='/':
                return self.reply(200,(ROOT/'web/live.html').read_text(encoding='utf-8').replace('__TOKEN__',token),'text/html; charset=utf-8')
            if path=='/api/state':return self.reply(200,lesson.view())
            if path=='/api/events':return self.reply(200,lesson.events())
            assets={'/app.js':ROOT/'web/app.js','/style.css':ROOT/'web/style.css','/SVM_practice.ipynb':ROOT/'SVM_practice.ipynb'}
            if path.startswith('/outputs/'):
                name=path.removeprefix('/outputs/')
                allowed={img for result in lesson.state['results'].values() for img in result['images']}
                if name not in allowed:return self.reply(404,{'error':'not executed'})
                assets[path]=lesson.folder/'outputs'/name
            if path in assets and assets[path].is_file():
                mime='image/png' if path.endswith('.png') else 'text/javascript; charset=utf-8' if path.endswith('.js') else 'text/css; charset=utf-8' if path.endswith('.css') else 'application/x-ipynb+json'
                return self.reply(200,assets[path].read_bytes(),mime)
            return self.reply(404,{'error':'not found'})
        def do_POST(self):
            if not self.authorized_host() or self.headers.get('X-CSRF-Token')!=token:return self.reply(403,{'error':'invalid origin/token'})
            origin=self.headers.get('Origin')
            if origin and origin not in (f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'):
                return self.reply(403,{'error':'cross-origin request blocked'})
            if self.path!='/api/action':return self.reply(404,{'error':'not found'})
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=64000:raise ValueError('요청 크기가 허용 범위를 벗어났습니다.')
                payload=json.loads(self.rfile.read(size))
                result=lesson.act(payload['action'],payload.get('data',{}))
                self.reply(200,result)
            except (ValueError,KeyError,TypeError) as exc:self.reply(400,{'error':str(exc)})
            except Exception as exc:
                # Avoid filesystem paths and credentials in the browser.
                print(f'실행 실패: {type(exc).__name__}: {exc}',file=sys.stderr,flush=True)
                self.reply(500,{'error':f'{type(exc).__name__}: 실행 실패. 터미널 오류를 확인하세요. 상태는 진행되지 않았습니다.'})
    try: server=HTTPServer(('127.0.0.1',args.port),Handler)
    except OSError as exc:p.exit(1,f'서버 시작 실패: {exc}; --port 8766처럼 다른 포트를 지정하세요.\n')
    url=f'http://127.0.0.1:{server.server_port}/'
    print(url,flush=True)
    if not args.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close();lesson.db.close()

if __name__=='__main__':main()
