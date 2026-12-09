import json, threading, uuid, os, mimetypes
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from agent import run, ROOT, STEPS
RUNS={}; LOCK=threading.Lock()
ALLOWED={'vacancy.json','alternative_titles.txt','previous_employers.txt','previous_employers.json','matching_audit.json','candidates_with_email.csv','candidates_without_email.csv','skills_list.txt','linkedin_post.txt','banner_prompt.txt','run_report.json','all_results.zip'}
def worker(id,message):
    def update(i,status,detail):
        with LOCK: RUNS[id]['steps'][i-1].update(status=status,detail=detail)
    try:
        report=run(message,ROOT/'results'/id,update)
        with LOCK: RUNS[id].update(status='completed',report=report,files=sorted(ALLOWED))
    except Exception as e:
        with LOCK: RUNS[id].update(status='failed',error=str(e))
class Handler(BaseHTTPRequestHandler):
    def respond(self,data,status=200,ctype='application/json',extra=None):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
        if extra:
            for k,v in extra.items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        p=urlparse(self.path).path; parts=p.strip('/').split('/')
        if p=='/': return self.respond((ROOT/'index.html').read_bytes(),ctype='text/html; charset=utf-8')
        if len(parts)==3 and parts[:2]==['api','run']:
            with LOCK: d=RUNS.get(parts[2]); return self.respond(d if d else {'error':'Unknown run'},200 if d else 404)
        if len(parts)==3 and parts[0] in ('download','preview') and parts[1] in RUNS and parts[2] in ALLOWED:
            f=ROOT/'results'/parts[1]/parts[2]
            if f.is_file():
                if parts[0]=='preview' and f.suffix in ('.txt','.json','.csv'): return self.respond(f.read_bytes(),ctype='text/plain; charset=utf-8')
                return self.respond(f.read_bytes(),ctype=mimetypes.guess_type(f.name)[0] or 'application/octet-stream',extra={'Content-Disposition':f'attachment; filename="{f.name}"'})
        return self.respond({'error':'Not found'},404)
    def do_POST(self):
        if self.path!='/api/run': return self.respond({'error':'Not found'},404)
        try:
            n=int(self.headers.get('Content-Length',0)); assert 0<n<8192
            message=json.loads(self.rfile.read(n))['message']; assert isinstance(message,str) and len(message)<2048
        except Exception: return self.respond({'error':'Invalid message'},400)
        with LOCK:
            if any(d['status']=='running' for d in RUNS.values()): return self.respond({'error':'An agent run is already active.'},409)
            id=uuid.uuid4().hex; RUNS[id]={'status':'running','steps':[{'step':i+1,'task':s,'status':'pending','detail':''} for i,s in enumerate(STEPS)]}
        threading.Thread(target=worker,args=(id,message),daemon=True).start(); return self.respond({'id':id},202)
if __name__=='__main__':
    port=int(os.getenv('PORT','8000')); host=os.getenv('HOST','127.0.0.1'); print(f'VacancyAgent: http://{host}:{port}',flush=True); ThreadingHTTPServer((host,port),Handler).serve_forever()
