import spacy
from spacy import displacy
from spacy.pipeline import EntityRuler
from ..data.cache.webpage import motherson_site 

nlp = spacy.load("en_core_web_trf")
ruler = nlp.add_pipe("entity_ruler")

facility_patterns = [
    {"label": "FACILITY", "pattern": [{"LOWER": "plant"}]},
    {"label": "FACILITY", "pattern": [{"LOWER": "facility"}]},
    {"label": "FACILITY", "pattern": [{"LOWER": "manufacturing"}, {"LOWER": "unit"}]},
    {"label": "FACILITY", "pattern": [{"LOWER": "factory"}]},
    {"label": "FACILITY", "pattern": [{"LOWER": "site"}]},
]

event_patterns = [
    {"label": "EVENT", "pattern": [{"TEXT": {"REGEX": "inaugurat.*"}}]},
    {"label": "EVENT", "pattern": [{"TEXT": {"REGEX": "commission.*"}}]},
    {"label": "EVENT", "pattern": [{"TEXT": {"REGEX": "expand.*"}}]},
    {"label": "EVENT", "pattern": [{"LOWER": {"REGEX": "launch.*"}}]},
    {"label": "EVENT", "pattern": [{"LOWER": "set"}, {"LOWER": "up"}]},
]

job_patterns = [
    {"label": "JOB", "pattern": [{"LOWER": "operator"}]},
    {"label": "JOB", "pattern": [{"LOWER": "technician"}]},
    {"label": "JOB", "pattern": [{"LOWER": "production"}]},
    {"label": "JOB", "pattern": [{"LOWER": "assembly"}]},
    {"label": "JOB", "pattern": [{"LOWER": "maintenance"}]},
]

patterns = facility_patterns + event_patterns + job_patterns

ruler.add_patterns(patterns)

doc = nlp("OpenAI and Microsoft are tech giants. I visited MWS plant in april last year in kerela when it was inagurated and commissioned. They are also looking for operator and a technician.")

for ent in doc.ents:
    print(ent.text, ent.label_)

