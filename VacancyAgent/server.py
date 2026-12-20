import copy, hmac, json, mimetypes, os, re, shutil, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from agent import ROOT, STEPS, run
RUNS={}; LOCK=threading.Lock(); RESULTS=ROOT/'results'; RESULTS.mkdir(exist_ok=True)
FILES={'vacancy.json','alternative_titles.txt','previous_employers.txt','previous_employers.json','matching_audit.json','candidates_with_email.csv','candidates_without_email.csv','skills_list.txt','linkedin_post.txt','banner_prompt.txt','run_report.json','all_results.zip','sample_candidates_with_email.csv','sample_candidates_without_email.csv','public_candidate_evidence.json','results_readme.txt'}
MAX_RUNS=int(os.getenv('MAX_RUNS_PER_HOUR','15')); TIMES=[]; MAX_ACTIVE=2

def worker(id,message):
    def update(i,status,detail):
        with LOCK: RUNS[id]['steps'][i-1].update(status=status,detail=detail)
    try:
        report=run(message,RESULTS/id,update)
        with LOCK: RUNS[id].update(status=report['status'],report=report,files=sorted(f.name for f in (RESULTS/id).iterdir() if f.name in FILES))
    except Exception as e:
        with LOCK:
            RUNS[id].update(status='failed',error=str(e)[:400],files=sorted(f.name for f in (RESULTS/id).iterdir() if f.name in FILES) if (RESULTS/id).exists() else [])
            for s in RUNS[id]['steps']:
                if s['status']=='pending': s['status']='skipped'

def prune():
    stale=[k for k,v in RUNS.items() if v['status']!='running' and time.time()-v['created']>3600]
    for k in stale: RUNS.pop(k,None); shutil.rmtree(RESULTS/k,ignore_errors=True)

class Handler(BaseHTTPRequestHandler):
    def setup(self): super().setup(); self.connection.settimeout(15)
    def respond(self,data,status=200,ctype='application/json; charset=utf-8',extra=None):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Frame-Options','DENY'); self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if extra:
            for k,v in extra.items(): self.send_header(k,v)
        self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        p=urlsplit(self.path).path; parts=p.strip('/').split('/')
        if p=='/': return self.respond((ROOT/'index.html').read_bytes(),ctype='text/html; charset=utf-8')
        if p=='/health': return self.respond({'status':'ok','version':'3.2','ai_configured':bool(os.getenv('OPENROUTER_API_KEY')),'web_research_enabled':bool(os.getenv('TAVILY_API_KEY')) and os.getenv('ENABLE_WEB_SEARCH','1')=='1','candidate_mode':'both','access_code_required':bool(os.getenv('ACCESS_CODE'))})
        if len(parts)==3 and parts[:2]==['api','run']:
            with LOCK:
                prune(); d=copy.deepcopy(RUNS.get(parts[2]));
            return self.respond(d if d else {'error':'Run not found or expired. Start a new run.'},200 if d else 404)
        if len(parts)==3 and parts[0] in ('download','preview') and re.fullmatch(r'[0-9a-f]{32}',parts[1]) and parts[2] in FILES:
            with LOCK:
                prune(); allowed=parts[1] in RUNS
            f=RESULTS/parts[1]/parts[2]
            if allowed and f.is_file():
                if parts[0]=='preview' and f.suffix in ('.txt','.json','.csv'): return self.respond(f.read_bytes(),ctype='text/plain; charset=utf-8')
                return self.respond(f.read_bytes(),ctype=mimetypes.guess_type(f.name)[0] or 'application/octet-stream',extra={'Content-Disposition':f'attachment; filename="{f.name}"'})
        return self.respond({'error':'Not found'},404)
    def do_POST(self):
        if self.path!='/api/run': return self.respond({'error':'Not found'},404)
        try:
            n=int(self.headers.get('Content-Length',0)); assert 0<n<8192
            body=json.loads(self.rfile.read(n)); message=body['message']; assert isinstance(message,str) and 0<len(message.strip())<=1550
        except Exception: return self.respond({'error':'Enter a job title or a public job advert URL.'},400)
        code=os.getenv('ACCESS_CODE',''); provided=body.get('code','')
        if code and (not isinstance(provided,str) or not hmac.compare_digest(code,provided)): return self.respond({'error':'Incorrect access code.'},403)
        with LOCK:
            prune(); TIMES[:]=[t for t in TIMES if time.time()-t<3600]
            if len(TIMES)>=MAX_RUNS: return self.respond({'error':'Hourly demo run limit reached. Try again later.'},429)
            if sum(d['status']=='running' for d in RUNS.values())>=MAX_ACTIVE: return self.respond({'error':'Two runs are active. Try again shortly.'},409)
            id=uuid.uuid4().hex; TIMES.append(time.time()); RUNS[id]={'status':'running','created':time.time(),'steps':[{'step':i+1,'task':s,'status':'pending','detail':''} for i,s in enumerate(STEPS)]}
        threading.Thread(target=worker,args=(id,message),daemon=True).start(); return self.respond({'id':id},202)
if __name__=='__main__':
    host=os.getenv('HOST','127.0.0.1'); port=int(os.getenv('PORT','8085')); server=ThreadingHTTPServer((host,port),Handler); print(f'VacancyAgent 3.2: http://{host}:{port}',flush=True); server.serve_forever()
