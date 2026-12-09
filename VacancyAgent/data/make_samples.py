import json
from pathlib import Path
# Fictional records only; no real profiles or deliverable addresses.
rows=[
('Lena','Voss','Data Engineer','Berlin','Germany',18,5,'Snowflake','AWS','Kafka;dbt','English C1;German C2',True),
('Jonas','Falk','Data Platform Engineer','Berlin','Germany',32,6,'Redshift','AWS','Kubernetes;query tuning','English C1;German C2',False),
('Mila','Winter','ETL Engineer','Potsdam','Germany',39,4,'Snowflake','GCP','dbt;data modeling','English C1;German C1',True),
('Noah','Berg','Analytics Engineer','Berlin','Germany',26,4,'Databricks','Azure','dbt;data modeling','English C2;German C1',False),
('Sofia','Kern','Data Engineer','Oranienburg','Germany',54,5,'Snowflake','AWS','Kafka','English C1;German C2',True),
('Leon','Weiss','Data Pipeline Engineer','Hamburg','Germany',None,5,'Redshift','AWS','Kafka;Kubernetes','English C1;German C2',True),
('Amelie','Stein','Data Engineer','Munich','Germany',None,4,'Databricks','Azure','machine learning;data modeling','English C2;German C1',False),
('Elias','Brand','Cloud Data Engineer','Frankfurt','Germany',None,6,'Snowflake','GCP','dbt;query tuning','English C1;German C2',True),
('Nina','Graf','Data Platform Engineer','Zurich','Switzerland',None,6,'Snowflake','AWS','Kubernetes;Kafka','English C1;German C2',False),
('Luca','Frey','ETL Developer','Basel','Switzerland',None,4,'Redshift','AWS','query tuning','English C1;German C1',True),
('Sara','Meier','Data Engineer','Geneva','Switzerland',None,5,'Databricks','Azure','machine learning','English C1;French C2',False),
('Felix','Hahn','Junior Data Engineer','Berlin','Germany',15,1,'Snowflake','AWS','dbt','English C1;German C2',True),
('Eva','Bach','Frontend Developer','Berlin','Germany',12,4,'','','React;CSS','English C1;German C2',False),
('Adam','Rose','Data Engineer','Vienna','Austria',None,6,'Snowflake','AWS','Kafka','English C1;German C2',True),
('Paul','Koch','Data Engineer','Bern','Switzerland',None,5,'Snowflake','AWS','dbt','English B1;German C2',True),
('Clara','Fischer','Data Integration Engineer','Leipzig','Germany',None,4,'Databricks','GCP','data modeling','English C1;German C1',False),
]
output=[]
for i,(name,surname,title,city,country,commute,years,warehouse,cloud,extra,lang,email) in enumerate(rows,1):
    skills='SQL;Python;Apache Airflow;Data pipelines;AI automation;'+warehouse+';'+cloud+';'+extra if warehouse else extra
    output.append({'id':f'DEMO-{i:03}', 'name':name,'surname':surname,'LinkedIn URL':f'https://linkedin.example.invalid/in/demo-{i:03}', 'job title':title,'company':f'Demo Employer {i:02}','work email':f'candidate{i:03}@example.invalid' if email else '', 'country':country,'city':city,'skills':skills,'languages':lang,'years':years,'commute_minutes':commute,'commute_office':'Alexanderplatz, Berlin','sample':True})
Path(__file__).with_name('candidates.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
