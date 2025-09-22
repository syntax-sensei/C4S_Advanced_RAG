import spacy
from spacy import displacy
from spacy.pipeline import EntityRuler
import os
import json

nlp = spacy.load("en_core_web_trf")
ruler = nlp.add_pipe("entity_ruler")

facility_patterns = [
    {"label": "FACILITY", "pattern": [{"TEXT": {"REGEX": "plant.*"}}]},
    {"label": "FACILITY", "pattern": [{"LOWER": "facility"}]},
    {"label": "FACILITY", "pattern": [{"LOWER": "manufacturing"}, {"LOWER": "unit"}]},
    {"label": "FACILITY", "pattern": [{"LOWER": "factory"}]},
    {"label": "FACILITY", "pattern": [{"TEXT": {"REGEX": "site.*"}}]},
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

def batch_sentences(text, batch_size=8):
    if not text or not isinstance(text, str):
        return []  
    
    doc = nlp(text)
    sentences = [sent.text.strip() for sent in doc.sents if sent.text.strip()]

    for i in range(0, len(sentences), batch_size):
        yield " ".join(sentences[i:i+batch_size])

def extract_entities_pdf(pdf_json_file, ner_output):
    
    with open(ner_output, 'w', encoding='utf-8') as out_f:
        pass
        
    with open(pdf_json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    with open(ner_output, 'a', encoding='utf-8') as out_f:
        for item in data:
            text = item.get("text", "")
            source_id = item.get("id", "")  # Changed from "source_id" to "id"
            page_number = item.get("page_number", None)
            
            # Skip items with empty text
            if not text:
                print(f"Skipping empty text for source_id: {source_id}")
                continue
            
            batch_count = 0
            # Process in batches of 8 lines
            for batch_text in batch_sentences(text, batch_size=8):
                batch_count += 1
                doc = nlp(batch_text)
                entities = [{"text": ent.text, "label": ent.label_} for ent in doc.ents]
                
                # Only write records with entities
                if entities:
                    record = {
                        "source_id": source_id,
                        "page_number": page_number,
                        "sentence": batch_text,   
                        "entities": entities
                    }
                    
                    out_f.write(json.dumps(record, ensure_ascii=False, indent=4) + "\n")
                    
            if batch_count > 0:
                print(f"Processed {batch_count} batches for source_id: {source_id}")


def extract_entities_web(web_json_file, ner_output):

    with open(web_json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    with open(ner_output, 'a', encoding='utf-8') as out_f:
        for item in data:
            text = item.get("text", "")
            source_id = item.get("id", "")
            page_number = item.get("page_number", None)
            
            # Skip items with empty text
            if not text:
                print(f"Skipping empty text for source_id: {source_id}")
                continue
                
            batch_count = 0
            for batch_text in batch_sentences(text, batch_size=8):
                batch_count += 1
                doc = nlp(batch_text)
                entities = [{"text": ent.text, "label": ent.label_} for ent in doc.ents]
                
                # Only write records with entities
                if entities:
                    record = {
                        "source_id": source_id,
                        "page_number": page_number,
                        "sentence": batch_text,
                        "entities": entities
                    }
                    
                    out_f.write(json.dumps(record, ensure_ascii=False, indent=4) + "\n")
            
            if batch_count > 0:
                print(f"Processed {batch_count} batches for source_id: {source_id}")


if __name__ == "__main__":

    current_dir = os.path.dirname(os.path.abspath(__file__))
    pdf_json_file = os.path.join(os.path.dirname(current_dir), "data", "cache", "pdf", "mswil_pdf.json")
    web_json_file = os.path.join(os.path.dirname(current_dir), "data", "cache", "webpage", "motherson_site.json")
    ner_output = os.path.join(os.path.dirname(current_dir), "ner", "entities.json")

    extract_entities_web(web_json_file, ner_output)
    extract_entities_pdf(pdf_json_file, ner_output)
    
    print(f"Entities extracted and saved to {ner_output}")
