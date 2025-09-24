import json
import os
import re

# Very small, easy implementation: classify, normalize, dedupe (exact match on normalized name)

BASE = os.path.dirname(os.path.abspath(__file__))
ENT_PATH = os.path.join(BASE, 'entities.json')
OUT_PATH = os.path.join(BASE, 'normalized_entities.json')

# Simple classifiers mapping spaCy labels to DB table-like buckets
LABEL_TO_BUCKET = {
    'FACILITY': 'facilities',
    'ORG': 'divisions',
    'EVENT': 'events',
    'JOB': 'jobs',
    'GPE': 'locations',
    'LOC': 'locations',
    'DATE': 'dates'
}

def normalize_facility(name: str) -> str:
    s = name.lower()
    s = re.sub(r"\n", " ", s)
    s = re.sub(r"\b(mws|mvs|motherson|sumi|samil)\b", "", s)
    s = re.sub(r"\b(plant|unit|factory|site|office|centre|center)\b", "", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def classify_and_normalize(entities):
    # Ensure we have an 'unclassified' bucket to catch unmapped labels
    buckets = {v: {} for v in set(LABEL_TO_BUCKET.values())}
    buckets.setdefault('unclassified', {})

    for doc in entities:
        src = doc.get('source_id')
        page = doc.get('page_number')
        sent = doc.get('sentence')
        for ent in doc.get('entities', []):
            text = ent.get('text')
            label = ent.get('label')
            bucket = LABEL_TO_BUCKET.get(label, 'unclassified')

            item = {
                'text': text,
                'label': label,
                'source_id': src,
                'page_number': page,
                'sentence': sent
            }

            if bucket == 'facilities':
                key = normalize_facility(text)
            else:
                key = text.strip().lower() if text else ''

            if not key:
                continue

            # dedupe by exact normalized key
            if key not in buckets[bucket]:
                buckets[bucket][key] = item
            else:
                # keep first occurrence, but you could merge sources
                pass

    # Convert dicts to lists
    out = {k: list(v.values()) for k, v in buckets.items()}
    return out


def main():
    if not os.path.isfile(ENT_PATH):
        print('entities.json not found at', ENT_PATH)
        return

    with open(ENT_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)

    result = classify_and_normalize(data)

    with open(OUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print('Wrote normalized entities to', OUT_PATH)

if __name__ == '__main__':
    main()
