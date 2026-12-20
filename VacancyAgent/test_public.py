import csv,json,tempfile,unittest,os,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import agent,research
from test_agent import fixture,CASES
class TestPublic(unittest.TestCase):
    def test_dual_sourcing(self):
        # Fabricated test fixture; these are not actual people or profiles.
        local={'url':'https://www.linkedin.com/in/fixture-local-001','title':'Test Person - Accountant at Fixture Company | LinkedIn','content':'Location: Zurich, Switzerland · Skills: Excel · Languages: English'}
        de={'url':'https://de.linkedin.com/in/fixture-regional-002','title':'Other Person - Accountant at Fixture Company | LinkedIn','content':'Location: Berlin, Germany · Skills: Excel'}
        unknown={'url':'https://www.linkedin.com/in/fixture-no-location','title':'Unknown Person - Accountant at Fixture Company | LinkedIn','content':'No location supplied; Excel'}
        def search(q):
            if 'previously' in q:return [],'fixture history empty'
            return [local,de,unknown],'fixture search'
        with tempfile.TemporaryDirectory() as d,patch.object(agent,'public_search',side_effect=search),patch.object(agent,'fetch',return_value=(fixture(*CASES[1]),'https://fixture.example/accountant')),patch.object(agent,'llm',return_value=(None,[],'offline fixture')):
            r=agent.run('New role: https://fixture.example/accountant',d); p=Path(d)
            self.assertEqual(r['public_local_matches'],1);self.assertEqual(r['public_regional_matches'],1)
            def read(name):
                with (p/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
            self.assertEqual(len(read('candidates_without_email.csv')),2);self.assertEqual(read('candidates_with_email.csv'),[])
            self.assertTrue(read('sample_candidates_with_email.csv'));self.assertTrue(read('sample_candidates_without_email.csv'))
            self.assertNotIn('example.invalid',(p/'candidates_without_email.csv').read_text());self.assertNotIn('fixture-local',(p/'sample_candidates_without_email.csv').read_text())
            self.assertEqual(len(json.loads((p/'public_candidate_evidence.json').read_text())['leads']),2)
    def test_free_guard(self):
        with patch.dict(os.environ,{'OPENROUTER_API_KEY':'fake','OPENROUTER_MODEL':'openrouter/auto'}):
            self.assertIn('Non-free',agent.llm('test',{})[2]);self.assertIn('disabled',agent.llm('test',{},True)[2])
    def test_no_key(self):
        with patch.dict(os.environ,{'TAVILY_API_KEY':''}):self.assertEqual(research.search('test')[0],[])
    def test_public_url_validation(self):
        self.assertEqual(research.profile_url('https://linkedin.com.evil.test/in/name'),'');self.assertEqual(research.profile_url('https://linkedin.com/jobs/123'),'')
    def test_history_grounding(self):
        result={'url':'https://fixture.example/bio','title':'Staff biography','content':'An employee of Fixture Finance previously worked at Example Bank.'}
        model={'leads':[{'source':result['url'],'previous_employer':'Example Bank','evidence':result['content']},{'source':result['url'],'previous_employer':'Invented Bank','evidence':'Not present'}]}
        with patch.object(agent,'public_search',return_value=([result],'fixture')),patch.object(agent,'llm',return_value=(model,[],'fixture model')):
            self.assertEqual(len(agent.previous({'company':'Fixture Finance'})[0]),1)
