"""Free-tier public search. No LinkedIn login, scraping, enrichment or guessed contacts."""
import os, re, json, threading, time, hashlib
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
from urllib.error import HTTPError
from pathlib import Path
from deadlines import bounded, setting

LOCK=threading.Lock()
# Reserve credits before the call, with a persistent local ledger. Render free disk
# is ephemeral: the provider free quota remains the authoritative hard limit.
LEDGER=Path(__file__).resolve().parent/'results'/'search_budget.json'
def search(query,job_content=False):
    key=os.getenv('TAVILY_API_KEY','').strip()
    if not key: return [], 'Tavily free key missing; live search not performed.'
    if os.getenv('ENABLE_WEB_SEARCH','1')!='1': return [], 'Public search disabled.'
    month=time.strftime('%Y-%m',time.gmtime())
    with LOCK:
        try: state=json.loads(LEDGER.read_text())
        except Exception: state={}
        count=state.get('count',0) if state.get('month')==month else 0
        if count>=min(900,max(0,int(os.getenv('MONTHLY_SEARCH_LIMIT','900')))): return [],'Local monthly free-search budget exhausted.'
        LEDGER.parent.mkdir(exist_ok=True); LEDGER.write_text(json.dumps({'month':month,'count':count+1}))
    payload={'query':query[:400],'search_depth':'basic','auto_parameters':False,'max_results':8,'include_answer':False,'include_raw_content':bool(job_content)}
    if query.startswith('site:linkedin.com/in '):
        payload['query']=query.removeprefix('site:linkedin.com/in ')[:400];payload['include_domains']=['linkedin.com']
    req=Request('https://api.tavily.com/search',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    try:
        budget=setting('SEARCH_TIMEOUT',10,3,30)
        def request():
            with urlopen(req,timeout=budget) as r: return json.loads(r.read(3_000_000 if job_content else 1_000_000))
        data=bounded(request,budget)
        rows=[]
        for x in data.get('results',[])[:8]:
            if not isinstance(x,dict): continue
            u=x.get('url',''); p=urlsplit(u)
            if p.scheme not in ('http','https') or not p.hostname or p.username or p.password: continue
            row={'url':u,'title':str(x.get('title',''))[:350],'content':str(x.get('content',''))[:2400]}
            if job_content and isinstance(x.get('raw_content'),str):
                raw=x['raw_content']; row['raw_content']=raw if len(raw)<=30000 else raw[:20000]+'\n[Middle omitted]\n'+raw[-10000:]
            rows.append(row)
        return rows, f'Tavily basic public search: {len(rows)} results.'
    except HTTPError as e: return [],f'Tavily HTTP {e.code}; check free plan, key or quota.'
    except TimeoutError: return [],f'Tavily exceeded {budget:g}s budget.'
    except Exception as e: return [],f'Tavily search unavailable ({type(e).__name__}).'

def profile_url(u):
    p=urlsplit(u); host=(p.hostname or '').lower()
    if (host=='linkedin.com' or host.endswith('.linkedin.com')) and re.fullmatch(r'/in/[\w%.-]+/?',p.path): return 'https://www.linkedin.com'+p.path.rstrip('/')+'/'
    return ''

def evidence_profiles(results,role,scope,seen,city_country,aliases,alternatives):
    """Extract only visible search evidence. Candidate leads, not assessed applicants."""
    rows=[]; audit=[]
    normalize=lambda s: re.sub(r'\s+',' ',s).strip()
    root=re.sub(r'\([^)]*\)|\b(?:senior|junior|lead|principal|m/w/d|f/m/x)\b','',role['title'],flags=re.I).strip(' -')
    titles=[root]+alternatives(role)
    def match(hay,needle): return bool(needle and re.search(r'(?<!\w)'+re.escape(needle)+r'(?!\w)',hay,re.I))
    for result in results:
        u=profile_url(result['url']); title=normalize(result['title']); text=normalize(result['content']); combined=title+' '+text
        if not u or u in seen: continue
        parts=re.split(r'\s+[-–—|]\s+',title)
        if len(parts)<2: continue
        full=parts[0].strip(); names=full.split()
        if not 2<=len(names)<=6 or any(not re.fullmatch(r"[^\W\d_][^\W\d_.'’\-]*\.?",n,re.UNICODE) for n in names): continue
        headline=parts[1].strip(); headline=re.sub(r'\s*\|\s*LinkedIn.*$','',headline,flags=re.I)
        if not any(match(headline,t) or match(text,t) for t in titles): continue
        job,sep,company=re.split(r'\s+(at|bei|@)\s+',headline,maxsplit=1) if re.search(r'\s+(at|bei|@)\s+',headline) else (headline,'','')
        if not any(match(job,t) for t in titles):
            # A matching term elsewhere on a profile may refer to someone else or a past role.
            continue
        # Prefer explicit profile location labels; do not treat the search query as evidence.
        loc=re.search(r'(?:Location|Standort|Based in|Ort|Lieu)\s*[:·]?\s*([^.;|\n]{2,90})',text,re.I)
        loc_text=loc[1] if loc else ''
        # Common public profile snippets: "... · Berlin, Germany · ..."
        if not loc_text:
            for k,v in sorted(aliases.items(),key=lambda x:-len(x[0])):
                m=re.search(r'(?<!\w)'+re.escape(k)+r'\s*,\s*(Germany|Deutschland|Switzerland|Schweiz|Suisse)(?!\w)',text,re.I)
                if m: loc_text=m[0];break
        city,country=city_country('',loc_text,'')
        # Explicit office city may not be in the static alias list.
        if loc_text and not city and role.get('city') and match(loc_text,role['city']): city=role['city'];country=country or role['country']
        if country not in ('Germany','Switzerland') and not (scope=='local' and country==role.get('country')): continue
        if scope=='local' and (not city or city.casefold()!=role.get('city','').casefold() or country!=role.get('country')): continue
        skills=[s for s in role['required']+role['desirable'] if match(combined,s)]
        # Language is recorded only if explicitly labeled as a language in the snippet.
        lang=re.search(r'(?:Languages|Sprachen)\s*[:·]\s*([^.;|]{2,100})',text,re.I)
        # No email harvesting or speculative email generation. Public search snippets
        # cannot establish ownership of an address; all real lead emails remain blank.
        row={'id':hashlib.sha256(u.encode()).hexdigest()[:16],'name':names[0],'surname':' '.join(names[1:]),'LinkedIn URL':u,'job title':job,'company':company,'work email':'','country':country,'city':city,'skills':'; '.join(dict.fromkeys(skills)),'languages':lang[1].strip() if lang else '', 'commute_minutes':None,'sample':False}
        seen.add(u); rows.append(row);audit.append({'profile':u,'source_url':result['url'],'source_title':title,'evidence':re.sub(r'\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b','[contact omitted]',text[:650]),'location_evidence':loc_text,'matched_skills':skills,'scope':scope,'commute_status':'Same-city lead only; home location and journey time unknown.' if scope=='local' else 'Regional lead; commute unknown.','status':'Public search lead; identity, current employment and suitability not independently verified.'})
    return rows,audit
