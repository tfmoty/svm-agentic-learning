import json
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
import urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class ServerTests(unittest.TestCase):
    def test_start_api_question_gate_and_security(self):
        self.assertTrue((ROOT/'start.py').exists(),'working start command required')
        with tempfile.TemporaryDirectory() as d:
            p=subprocess.Popen([sys.executable,'start.py','--port','0','--session',d,'--mode','test','--no-browser'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                url=p.stdout.readline().strip()
                self.assertTrue(url.startswith('http://127.0.0.1:'),url)
                with urllib.request.urlopen(url) as r: html=r.read().decode()
                self.assertIn('SVM',html)
                import re
                token=re.search('name="csrf-token" content="([^"]+)"',html).group(1)
                def post(action, headers=True):
                    req=urllib.request.Request(url+'api/action',data=json.dumps({'action':action,'data':{}}).encode(),headers={'Content-Type':'application/json', **({'X-CSRF-Token':token} if headers else {})})
                    return urllib.request.urlopen(req)
                with self.assertRaises(urllib.error.HTTPError) as ctx:post('next',False)
                self.assertEqual(ctx.exception.code,403)
                for _ in range(2):post('next').close()
                with self.assertRaises(urllib.error.HTTPError) as ctx:post('next')
                self.assertEqual(ctx.exception.code,400)
                with urllib.request.urlopen(url+'api/state') as r:self.assertEqual(json.load(r)['index'],2)
                self.assertTrue((ROOT/'scripts/agent.py').exists(),'agent CLI required')
                response=subprocess.run([sys.executable,'scripts/agent.py','--url',url,'status'],cwd=ROOT,capture_output=True,text=True)
                self.assertEqual(response.returncode,0,response.stderr)
                self.assertEqual(json.loads(response.stdout)['index'],2)
                with urllib.request.urlopen(url+'api/events') as r:
                    self.assertTrue(any(e['type']=='question_shown' for e in json.load(r)))
                with self.assertRaises(urllib.error.HTTPError):urllib.request.urlopen(url+'../README.md')
            finally:
                p.terminate();p.wait(timeout=10);p.stdout.close();p.stderr.close()
if __name__=='__main__':unittest.main()
