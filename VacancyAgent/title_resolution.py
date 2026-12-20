"""Conservative multilingual role vocabulary and job-page checks."""
import re, unicodedata
def norm(s):
    s=unicodedata.normalize('NFKD',str(s or '').casefold())
    s=''.join(c for c in s if not unicodedata.combining(c)).replace('ß','ss')
    return ' '.join(re.findall(r'[\w+#]+',s))
def root_title(value):
    value=re.sub(r'\([^)]*\)|\b(?:m/w/d|w/m/d|f/m/x|f/m/d|d/f/m|m/f/d|all genders)\b',' ',value,flags=re.I)
    # Strip only an explicit location suffix, never an ordinary job qualifier.
    value=re.split(r'\s+(?:in|at)\s+(?=(?:Germany|Switzerland|Deutschland|Schweiz|Berlin|Munich|München|Hamburg|Zurich|Zürich|Geneva|Basel|Bern)\b)',value,1,flags=re.I)[0]
    return norm(value)
# Related exact title families. Generic "doctor" is interpreted as medical physician.
# Do not map a broad family to a specialty or a different licensed profession.
GROUPS=[
('doctor','physician','medical doctor','arzt','ärztin','assistenzarzt','assistenzärztin','facharzt','fachärztin','oberarzt','oberärztin','chefarzt','chefärztin','médecin','medico'),
('general practitioner','family physician','hausarzt','hausärztin','allgemeinmediziner','allgemeinmedizinerin','facharzt für allgemeinmedizin','médecin généraliste'),
('cardiologist','kardiologe','kardiologin','facharzt für kardiologie','cardiologue'),
('dentist','zahnarzt','zahnärztin','dentiste'),
('registered nurse','staff nurse','nurse','pflegefachkraft','pflegefachfrau','pflegefachmann','gesundheits und krankenpfleger','krankenpfleger','infirmier','infirmière'),
('mechanical engineer','maschinenbauingenieur','maschinenbauingenieurin','ingenieur maschinenbau','ingenieurin maschinenbau','ingénieur mécanique'),
('software engineer','software developer','softwareentwickler','softwareentwicklerin','développeur logiciel','ingénieur logiciel'),
('data engineer','data engineering specialist','dateningenieur','dateningenieurin'),
('data analyst','datenanalyst','datenanalystin','analyste de données'),
('accountant','financial accountant','buchhalter','buchhalterin','finanzbuchhalter','finanzbuchhalterin','comptable'),
('recruiter','recruitment consultant','talent acquisition specialist','personalberater','personalberaterin','recruteur'),
('project manager','projektmanager','projektmanagerin','projektleiter','projektleiterin','chef de projet'),
('sales manager','vertriebsleiter','vertriebsleiterin','sales lead','responsable commercial'),
('electrician','elektriker','elektrikerin','électricien','électricienne'),
('civil engineer','bauingenieur','bauingenieurin','ingénieur civil'),
('pharmacist','apotheker','apothekerin','pharmacien','pharmacienne'),
('teacher','lehrer','lehrerin','enseignant','enseignante'),
('truck driver','lkw fahrer','lkw fahrerin','berufskraftfahrer','chauffeur routier'),
('warehouse worker','lagermitarbeiter','lagermitarbeiterin','lagerarbeiter','magasinier'),
('construction worker','bauarbeiter','bauarbeiterin','ouvrier du bâtiment'),
]
def variants(value):
    root=root_title(value)
    # Specific ranks remain specific; only a generic physician request expands
    # to the broad medical-doctor family.
    specific=[
        ('resident physician','assistenzarzt','assistenzärztin','médecin assistant'),
        ('specialist physician','facharzt','fachärztin','médecin spécialiste'),
        ('senior physician','oberarzt','oberärztin','médecin cadre'),
        ('chief physician','chefarzt','chefärztin','médecin chef'),
    ]
    for group in specific:
        if root in tuple(norm(x) for x in group): return list(group)
    for group in GROUPS:
        if root in tuple(norm(x) for x in group):
            return list(group)
    return [str(value).strip()]
def phrase(text,term):
    return bool(term and re.search(r'(?<!\w)'+re.escape(term)+r'(?!\w)',text))
def matches(requested, candidate):
    t=root_title(candidate); req=root_title(requested)
    if not t or not req: return False
    group=variants(requested)
    # Physician does not mean a veterinarian, dentist, doctorate, or medical assistant.
    if (req in {norm(x) for x in GROUPS[0]} or re.search(r'\b(?:physician|doctor|arzt)\b',req)) and re.search(r'\b(?:tierarzt\w*|zahnarzt\w*|veterinar\w*|dentist|veterinarian|doctorate|physician assistant|medical assistant|medical secretary|arztsekretar\w*)\b',t): return False
    for v in group:
        if phrase(t,norm(v)): return True
    # Reordered terms in a two-word specific title, without partial one-word acceptance.
    terms=req.split()
    return len(terms)>1 and set(terms)<=set(t.split())
def listing_title(title):
    t=norm(title)
    # Search/catalog pages are not a vacancy. A singular "Stellenangebot" is fine.
    return bool(re.search(r'\b(?:job search|jobsuche|jobborse|stellenborse|stellenangebote|job listings|job board|job openings|open positions|offene stellen|stellenmarkt|jobs in|jobs fur|stellen in|vacancies in|offres d emploi|all jobs|find jobs)\b',t) or re.search(r'\b(?:jobs|vacancies|stellenangebote)$',t))
def search_queries(title):
    vs=variants(title)
    english=f'{title} job vacancy employer careers apply requirements Germany Switzerland'
    if len(vs)>1:
        # Keep the query focused; avoid sending a long list of all aliases.
        translated=next((v for v in vs if any(c in v for c in 'äöüéèà') or v in {'arzt','facharzt','maschinenbauingenieur','softwareentwickler','buchhalter','pflegefachkraft','bauingenieur','elektriker','apotheker','lehrer','lagermitarbeiter','bauarbeiter','projektmanager','personalberater','vertriebsleiter','dateningenieur','datenanalyst','lkw fahrer'}),vs[1])
        german=f'{translated} Stellenangebot Karriere Arbeitgeber Ihr Profil Bewerbung Deutschland Schweiz'
        if norm(title)==norm(translated):
            english=f'{vs[0]} job vacancy careers apply requirements Germany Switzerland'
        return [english,german]
    return [english,f'{title} Stellenangebot Karriere Arbeitgeber Bewerbung Deutschland Schweiz']
