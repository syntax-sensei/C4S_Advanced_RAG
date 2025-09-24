import json
import os
import sys
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
IN_PATH = os.path.join(BASE, 'normalized_entities.json')
OUT_PATH = os.path.join(BASE, 'normalized_entities_merged.json')
REPORT_PATH = os.path.join(BASE, 'er_merge_report.json')

try:
    from rapidfuzz import fuzz
    HAS_RF = True
except Exception:
    import difflib
    HAS_RF = False


def merge_bucket(items, thresh=85):
    """Merge a list of dict items using fuzzy similarity on their normalized key.
    Each item is expected to have a key or 'text' we can use; we will use the 'text' lowercased
    as the canonical comparison string when no explicit key exists.
    Returns (merged_map, report_groups) where merged_map maps canon_key->merged_item
    and report_groups is a list of groups with aliases and source ids.
    """
    groups = []  # each group: {'canon': str, 'items': [item,...]}

    def score(a, b):
        if HAS_RF:
            return fuzz.token_sort_ratio(a, b)
        return int(difflib.SequenceMatcher(None, a, b).ratio() * 100)

    for it in items:
        # choose a comparison string
        comp = it.get('text') or it.get('name') or ''
        comp = comp.strip().lower()
        if not comp:
            # fall back to using the raw canonical key if present
            comp = it.get('canonical', '').strip().lower()
        placed = False
        for g in groups:
            s = score(comp, g['canon'])
            if s >= thresh:
                g['items'].append(it)
                # update group's canon to the shortest lexicographic existing canonical (stable)
                if len(comp) < len(g['canon']):
                    g['canon'] = comp
                placed = True
                break
        if not placed:
            groups.append({'canon': comp, 'items': [it]})

    merged = {}
    report = []
    for g in groups:
        canon = g['canon']
        first = g['items'][0].copy()
        # collect aliases and source ids
        aliases = []
        source_ids = []
        for it in g['items']:
            t = it.get('text') or it.get('name') or it.get('canonical')
            if t and t not in aliases:
                aliases.append(t)
            sid = it.get('source_id') or it.get('source_ids')
            if isinstance(sid, list):
                for s in sid:
                    if s not in source_ids:
                        source_ids.append(s)
            elif sid and sid not in source_ids:
                source_ids.append(sid)

        first['aliases'] = aliases
        first['source_ids'] = source_ids
        merged[canon] = first

        if len(aliases) > 1 or len(source_ids) > 1:
            report.append({
                'canonical': canon,
                'aliases': aliases,
                'count': len(g['items']),
                'source_ids': source_ids
            })

    return merged, report


def main():
    if not os.path.isfile(IN_PATH):
        print('normalized_entities.json not found at', IN_PATH)
        sys.exit(1)

    with open(IN_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)

    merged_data = {}
    full_report = {'buckets': {}, 'summary': {}}

    for bucket, items in data.items():
        # drop 'unclassified' entirely (user requested)
        if bucket == 'unclassified':
            continue

        # do NOT perform fuzzy merging for locations - keep as-is
        if bucket == 'locations':
            merged_data[bucket] = items
            full_report['buckets'][bucket] = {
                'original_count': len(items),
                'merged_count': len(items),
                'merge_groups': []
            }
            continue

        merged_map, report = merge_bucket(items, thresh=85)
        # preserve list semantics expected by downstream: convert merged_map values to list
        merged_list = list(merged_map.values())
        merged_data[bucket] = merged_list
        full_report['buckets'][bucket] = {
            'original_count': len(items),
            'merged_count': len(merged_list),
            'merge_groups': report
        }

    # write merged normalized entities
    with open(OUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(merged_data, f, ensure_ascii=False, indent=2)

    # summary
    total_orig = sum(len(v) for k, v in data.items() if k != 'unclassified')
    total_merged = sum(len(v) for k, v in merged_data.items() if k != 'unclassified')
    full_report['summary'] = {
        'total_original': total_orig,
        'total_merged': total_merged,
        'reduced_by': total_orig - total_merged
    }

    with open(REPORT_PATH, 'w', encoding='utf-8') as f:
        json.dump(full_report, f, ensure_ascii=False, indent=2)

    print('Wrote merged normalized entities to', OUT_PATH)
    print('Wrote merge report to', REPORT_PATH)


if __name__ == '__main__':
    main()
