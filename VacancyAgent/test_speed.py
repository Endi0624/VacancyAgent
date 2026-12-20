import os, sys, time, unittest, tempfile, threading
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import agent,research
from deadlines import bounded
from test_agent import fixture,CASES

class TestSpeed(unittest.TestCase):
    def test_wall_clock_timeout(self):
        release=threading.Event()
        try:
            before=time.monotonic()
            with self.assertRaises(TimeoutError):
                bounded(lambda:release.wait(3),.08)
            self.assertLess(time.monotonic()-before,.6)
        finally: release.set()
    def test_llm_does_not_retry_timeout(self):
        with patch.dict(os.environ,{'OPENROUTER_API_KEY':'fixture','OPENROUTER_MODEL':'openrouter/free'}), patch.object(agent,'bounded',side_effect=TimeoutError) as call:
            value,_,note=agent.llm('fixture',{})
            self.assertIsNone(value);self.assertIn('budget',note);self.assertEqual(call.call_count,1)
    def test_history_skips_unrelated_results(self):
        irrelevant={'url':'https://example.invalid/hiring','title':'Careers','content':'Fixture Finance offers jobs.'}
        metrics={}
        with patch.object(agent,'public_search',return_value=([irrelevant],'fixture')),patch.object(agent,'llm') as model:
            leads,note=agent.previous({'company':'Fixture Finance'},metrics)
            self.assertEqual(leads,[]);self.assertIn('skipped',note);model.assert_not_called()
            self.assertEqual(metrics['history_ai_seconds'],0)
    def test_regional_queries_parallel(self):
        barrier=threading.Barrier(2,timeout=1)
        calls=[]
        def search(q):
            if q.startswith('site:linkedin.com/in ('):
                barrier.wait()
                calls.append(q)
            return [],'fixture'
        with tempfile.TemporaryDirectory() as d, patch.object(agent,'fetch',return_value=(fixture(*CASES[1]),'https://fixture.example/job')),patch.object(agent,'llm',return_value=(None,[],'fixture')),patch.object(agent,'public_search',side_effect=search):
            r=agent.run('New role: https://fixture.example/job',d)
            self.assertEqual(len(calls),2)
            self.assertEqual([s['step'] for s in r['steps']],list(range(1,9)))
            self.assertIn('advert_fetch_seconds',r['performance']);self.assertIn('advert_extraction_seconds',r['performance'])
    def test_title_lookup_does_not_wait_for_slow_first_result(self):
        slow=threading.Event()
        hits=[{'url':'https://fixture.example/slow'}, {'url':'https://fixture.example/good'}]
        def get(url):
            if url.endswith('slow'):
                slow.wait(2);raise ValueError('unusable')
            return agent.parse_html(fixture(*CASES[1]),url)
        try:
            before=time.monotonic()
            with patch.object(agent,'fetch',side_effect=ValueError('feed unavailable')),patch.object(agent,'public_search',return_value=(hits,'fixture')),patch.object(agent,'get_ad',side_effect=get):
                self.assertEqual(agent.title_search('Accountant')['url'],hits[1]['url'])
            self.assertLess(time.monotonic()-before,1)
        finally: slow.set()
if __name__=='__main__': unittest.main()
