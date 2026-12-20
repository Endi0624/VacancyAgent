import json, os, sys, tempfile, threading, time, unittest, zipfile, io
from pathlib import Path
from urllib.request import Request,urlopen
from http.server import ThreadingHTTPServer
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import agent,server
from test_agent import fixture,CASES
class TestServer(unittest.TestCase):
    def test_http_end_to_end(self):
        with tempfile.TemporaryDirectory() as d, patch.object(server,'RESULTS',Path(d)), patch.object(agent,'fetch',return_value=(fixture(*CASES[1]),'https://fixture.example/accountant')), patch.object(agent,'llm',return_value=(None,[],'Offline HTTP test')), patch.dict(os.environ,{'ACCESS_CODE':'','TAVILY_API_KEY':''}):
            server.RUNS.clear();server.TIMES.clear(); h=ThreadingHTTPServer(('127.0.0.1',0),server.Handler); th=threading.Thread(target=h.serve_forever,daemon=True);th.start(); base='http://127.0.0.1:'+str(h.server_port)
            try:
                self.assertIn(b'VacancyAgent 3.2',urlopen(base+'/').read());self.assertEqual(json.load(urlopen(base+'/health'))['version'],'3.2')
                req=Request(base+'/api/run',data=json.dumps({'message':'New role: https://fixture.example/accountant'}).encode(),headers={'Content-Type':'application/json'}); id=json.load(urlopen(req))['id']
                for _ in range(50):
                    status=json.load(urlopen(base+'/api/run/'+id))
                    if status['status']!='running':break
                    time.sleep(.05)
                self.assertEqual(status['status'],'completed_with_warnings');self.assertEqual(len(status['steps']),8)
                self.assertIn(b'Accountant',urlopen(base+'/preview/'+id+'/skills_list.txt').read())
                with zipfile.ZipFile(io.BytesIO(urlopen(base+'/download/'+id+'/all_results.zip').read())) as z:self.assertIsNone(z.testzip())
            finally:h.shutdown();h.server_close();th.join();server.RUNS.clear();server.TIMES.clear()
