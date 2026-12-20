import os,sys,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import agent
from title_resolution import matches,listing_title,search_queries
from test_agent import fixture

GERMAN=('Assistenzarzt (m/w/d) Innere Medizin','Fixture Hospital','Munich','DE',
        ['Abgeschlossenes Studium der Humanmedizin','Deutsche Approbation','Deutschkenntnisse'],['Berufserfahrung'])
URL='https://fixture.example/arzt-stelle/123'
RAW="""# Assistenzarzt (m/w/d) Innere Medizin
Fixture Hospital · München, Deutschland

## Ihre Aufgaben
Patientenversorgung und Zusammenarbeit im ärztlichen Team. Wir suchen engagierte Mitarbeitende.

## Ihr Profil
* Abgeschlossenes Studium der Humanmedizin
* Deutsche Approbation
* Gute Deutschkenntnisse

## Wünschenswert
* Berufserfahrung in der Inneren Medizin

Jetzt bewerben
"""
class Titles(unittest.TestCase):
    def test_doctor_translation(self):
        self.assertTrue(matches('Doctor','Assistenzarzt (m/w/d) Innere Medizin'))
        self.assertTrue(matches('Doctor','Médecin généraliste'))
        self.assertFalse(matches('Doctor','Dentist'))
        self.assertFalse(matches('Doctor','Physician Assistant'))
        self.assertFalse(matches('Senior physician','Assistenzarzt'))
        self.assertTrue(any('Stellenangebot' in q for q in search_queries('Doctor')))
        self.assertTrue(matches('Accountant','Finanzbuchhalter (m/w/d)'))
        self.assertTrue(matches('Mechanical Engineer','Ingenieur Maschinenbau (m/w/d)'))
        self.assertFalse(matches('Mechanical Engineer','Software Engineer'))
    def test_title_search_uses_german_ad(self):
        hits=[{'url':f'https://fixture.example/job/{n}','title':'Doctor jobs in Germany'} for n in range(7)]
        hits.append({'url':URL,'title':GERMAN[0]})
        def fetch(url):
            if url==URL:return fixture(*GERMAN),url
            raise ValueError('Blocked or overview')
        with patch.object(agent,'fetch',side_effect=fetch),patch.object(agent,'public_search',return_value=(hits,'fixture')):
            result=agent.title_search('Doctor')
            self.assertEqual(result['url'],URL)
            self.assertEqual(result['requested_title'],'Doctor')
    def test_doctor_end_to_end(self):
        hit={'url':URL,'title':GERMAN[0],'raw_content':RAW}
        requirements=['Medical degree','German medical license','German language']
        response={'title':GERMAN[0],'company':'Fixture Hospital','city':'Munich','country':'Germany','location':'Munich, Germany','required':requirements,'desirable':['Internal medicine experience'],'alternative_titles':['Resident Physician']}
        def search(q,**kwargs):
            return ([hit],'fixture') if kwargs.get('job_content') else ([], 'fixture')
        with tempfile.TemporaryDirectory() as d,patch.object(agent,'fetch',side_effect=ValueError('Blocked direct HTTP')),patch.object(agent,'public_search',side_effect=search),patch.object(agent,'llm',return_value=(response,[],'OpenRouter fixture')):
            report=agent.run('New role: Doctor',d)
            p=Path(d); self.assertEqual(len(report['steps']),8)
            self.assertIn('Tavily extracted',report['role']['source'])
            self.assertIn('Medical degree',(p/'skills_list.txt').read_text())
            self.assertTrue((p/'all_results.zip').is_file())
            self.assertEqual(report['steps'][0]['status'],'warning')
    def test_listing_rejected(self):
        hit={'url':'https://fixture.example/jobs/search','title':'Doctor jobs in Germany','raw_content':RAW}
        self.assertIsNone(agent.provider_ad(hit,'Doctor'))
        self.assertTrue(listing_title(hit['title']))
    def test_direct_url_not_replaced(self):
        hit={'url':URL,'title':GERMAN[0],'raw_content':RAW}
        with patch.object(agent,'get_ad',side_effect=ValueError('blocked')),patch.object(agent,'public_search',return_value=([hit],'fixture')):
            with self.assertRaises(ValueError):agent.read_link('https://fixture.example/other')
            self.assertEqual(agent.read_link(URL)['url'],URL)
    def test_private_not_forwarded(self):
        with patch.object(agent,'public_search') as search:
            with self.assertRaises(ValueError):agent.read_link('http://127.0.0.1/')
            search.assert_not_called()
    def test_wrong_model_title_rejected(self):
        a=agent.provider_ad({'url':URL,'title':GERMAN[0],'raw_content':RAW},'Doctor');a['requested_title']='Doctor'
        with patch.object(agent,'llm',return_value=({'title':'Software Engineer','required':['Python'],'desirable':[]},[],'fixture')):
            with self.assertRaises(ValueError):agent.extract(a)
