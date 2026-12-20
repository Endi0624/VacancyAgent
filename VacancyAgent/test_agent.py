import csv, json, os, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import agent

def fixture(title,company,city,country,req,des):
    j={'@context':'https://schema.org','@type':'JobPosting','title':title,'hiringOrganization':{'name':company},'jobLocation':{'address':{'addressLocality':city,'addressCountry':country}},'description':'<h2>Responsibilities</h2><p>Perform the duties of the advertised role and collaborate with the relevant professional team.</p><h2>Requirements</h2><ul>'+''.join('<li>'+x+'</li>' for x in req)+'</ul><h2>Preferred qualifications</h2><ul>'+''.join('<li>'+x+'</li>' for x in des)+'</ul>'}
    return '<html><head><script type="application/ld+json">'+json.dumps(j)+'</script></head><body>Job advertisement</body></html>'
CASES=[('Senior Mechanical Engineer','Fixture Manufacturing','Munich','DE',['CAD','SolidWorks','Mechanical engineering degree'],['Finite element analysis']),('Accountant','Fixture Finance','Zurich','CH',['Financial reporting','SAP','Excel'],['IFRS']),('Registered Nurse','Fixture Hospital','Hamburg','DE',['Nursing qualification','Patient care','German B2'],['Intensive care experience'])]
class TestAgent(unittest.TestCase):
    def setUp(self):
        self.llm=patch.object(agent,'llm',return_value=(None,[],'Offline fixture test')); self.llm.start(); self.addCleanup(self.llm.stop); self.search=patch.object(agent,'public_search',return_value=([],'Offline search fixture'));self.search.start();self.addCleanup(self.search.stop)
    def test_multiple_unrelated_jobs(self):
        for i,(title,company,city,country,req,des) in enumerate(CASES):
            with self.subTest(title=title), tempfile.TemporaryDirectory() as d:
                url=f'https://fixture.example/job/{i}'
                with patch.object(agent,'fetch',return_value=(fixture(title,company,city,country,req,des),url)):
                    progress=[]; report=agent.run('New role: '+url,d,lambda *args:progress.append(args))
                p=Path(d); role=json.loads((p/'vacancy.json').read_text()); audit=json.loads((p/'matching_audit.json').read_text())
                self.assertEqual(role['title'],title); self.assertEqual(role['required'],req); self.assertEqual(role['desirable'],des); self.assertEqual(role['city'],city)
                self.assertEqual(len(report['steps']),8); self.assertEqual(list(dict.fromkeys(x[0] for x in progress if x[1]=='running')),list(range(1,9)))
                self.assertTrue(audit['local']); self.assertTrue(audit['regional']); self.assertTrue(all(x['city']==city and x['commute_minutes']<=40 for x in audit['local']))
                self.assertEqual({x['country'] for x in audit['regional']},{'Germany','Switzerland'})
                self.assertFalse({x['id'] for x in audit['local']}&{x['id'] for x in audit['regional']})
                for suffix in ['with_email','without_email']:
                    with (p/f'sample_candidates_{suffix}.csv').open(encoding='utf-8-sig') as f:
                        reader=csv.DictReader(f); self.assertEqual(reader.fieldnames,agent.FIELDS); rows=list(reader)
                    self.assertTrue(rows); self.assertTrue(all(bool(x['work email'])==(suffix=='with_email') for x in rows))
                self.assertNotIn(company,(p/'linkedin_post.txt').read_text()); self.assertIn(title,(p/'linkedin_post.txt').read_text())
                self.assertEqual(report['status'],'completed_with_warnings'); self.assertEqual(json.loads((p/'previous_employers.json').read_text())['leads'],[])
                with zipfile.ZipFile(p/'all_results.zip') as z: self.assertIn('skills_list.txt',z.namelist()); self.assertIsNone(z.testzip())
    def test_title_only_resolves_real_feed_shape(self):
        j={'data':[{'title':'Accountant','company_name':'Fixture Finance','location':'Zurich, Switzerland','description':'<h2>Requirements</h2><li>Excel</li><li>Financial accounting experience</li><p>Our accounting team works together to produce accurate financial reporting and month end accounts.</p>','url':'https://fixture.example/accountant'}]}
        with patch.object(agent,'fetch',return_value=(json.dumps(j),'https://www.arbeitnow.com/api/job-board-api')), tempfile.TemporaryDirectory() as d:
            r=agent.run('New role: Accountant',d); self.assertEqual(r['role']['title'],'Accountant'); self.assertEqual(r['role']['url'],j['data'][0]['url']); self.assertEqual(len(r['steps']),8)
    def test_invalid_and_private_urls(self):
        with self.assertRaises(ValueError): agent.fetch('http://127.0.0.1/')
        with self.assertRaises(ValueError): agent.fetch('file:///etc/passwd')
        with patch.object(agent,'fetch',side_effect=ValueError('HTTP 403')), tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): agent.run('New role: https://fixture.example/blocked',d)
            self.assertEqual(json.loads((Path(d)/'run_report.json').read_text())['status'],'failed')
    def test_csv_formula(self): self.assertEqual(agent.safe_cell('=1+1'),"'=1+1")
    def test_llm_validated(self):
        a=agent.parse_html(fixture(*CASES[0]),'https://fixture.example/mechanical')
        response={'title':'Senior Mechanical Engineer','required':['CAD','SolidWorks'],'desirable':['FEA'],'city':'Munich','country':'Germany','company':'Fixture Manufacturing','alternative_titles':['Mechanical Design Engineer']}
        with patch.object(agent,'llm',return_value=(response,[],'OpenRouter: fixture')):
            r=agent.extract(a); self.assertEqual(r['engine'],'OpenRouter: fixture'); self.assertEqual(r['required'],response['required'])
    def test_history_does_not_invent(self):
        role={'company':'Fixture Finance','location':'Zurich','title':'Accountant'}
        fake={'leads':[{'previous_employer':'Fake','source':'https://fixture.example/profile','evidence':'This is a fake job history claim.'}]}
        with patch.object(agent,'llm',return_value=(fake,[],'OpenRouter: fixture')): self.assertEqual(agent.previous(role)[0],[])
if __name__=='__main__': unittest.main()
