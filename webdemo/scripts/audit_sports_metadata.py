"""Read-only validation of Sports archives against existing model sequences."""
import ast
import argparse
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--export', action='store_true', help='Export verified catalog after full validation')
args = parser.parse_args()
archives = root / 'webdemo'
reviews = archives / 'reviews_Sports_and_Outdoors_5.json.gz'
metadata = archives / 'meta_Sports_and_Outdoors.json.gz'
sequences = root / 'data/Sports_and_Outdoors.txt'

def parse(line):
    try:
        return json.loads(line)
    except json.JSONDecodeError:
        return ast.literal_eval(line)

users = defaultdict(list)
review_count = 0
with gzip.open(reviews, 'rt', encoding='utf-8') as stream:
    for line in stream:
        row = parse(line)
        users[row['reviewerID']].append((row['unixReviewTime'], row['asin']))
        review_count += 1
print('Read all reviews:', review_count, flush=True)
lines = [line.split() for line in sequences.read_text().splitlines() if line.strip()]
assert len(lines) == len(users), 'User count mismatch'
id2asin, asin2id = {}, {}
interactions = 0
for line, raw in zip(lines, users.values()):
    raw.sort(key=lambda value: value[0])
    ids = list(map(int, line[1:]))
    assert len(ids) == len(raw), 'Sequence length mismatch'
    for item, (_, asin) in zip(ids, raw):
        assert item not in id2asin or id2asin[item] == asin, 'ID maps to multiple ASINs'
        assert asin not in asin2id or asin2id[asin] == item, 'ASIN maps to multiple IDs'
        id2asin[item] = asin
        asin2id[asin] = item
        interactions += 1
assert set(id2asin) == set(range(1, 18358)), 'Unexpected model ID coverage'
print('All sequences match; unique items:', len(id2asin), flush=True)
found, titles, images, prices = set(), set(), set(), set()
samples = []
products = {}
metadata_count = 0
with gzip.open(metadata, 'rt', encoding='utf-8') as stream:
    for line in stream:
        row = parse(line)
        metadata_count += 1
        asin = row.get('asin')
        if asin not in asin2id:
            continue
        found.add(asin)
        item = asin2id[asin]
        categories = row.get('categories') or []
        products[str(item)] = dict(item_id=item, asin=asin, title=row.get('title') or f'Item #{item}',
            price=row.get('price'), imUrl=row.get('imUrl'), brand=row.get('brand') or '',
            category=' > '.join(categories[0]) if categories and isinstance(categories[0], list) else 'Sports & Outdoors')
        if row.get('title'): titles.add(asin)
        if row.get('imUrl'): images.add(asin)
        if type(row.get('price')) in (int, float): prices.add(asin)
        if len(samples) < 5:
            samples.append({'item_id': asin2id[asin], 'asin': asin, 'title': row.get('title')})
report = dict(users=len(users), reviews=review_count, interactions_checked=interactions,
              items=len(id2asin), mapping_conflicts=0, metadata_records=metadata_count,
              matched_metadata=len(found), with_title=len(titles), with_image_url=len(images),
              with_numeric_price=len(prices), missing_metadata=len(id2asin)-len(found), samples=samples,
              files={str(p.relative_to(root)): {'bytes': p.stat().st_size,
                     'sha256': hashlib.file_digest(p.open('rb'), 'sha256').hexdigest()}
                     for p in (reviews, metadata, sequences)})
out = root / 'runtime/sports_metadata_audit.json'
out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
if args.export:
    assert len(products) == len(id2asin), 'Metadata incomplete; export cancelled'
    for name, content in [('sports_id2asin_real.json', {str(k): v for k, v in id2asin.items()}),
                          ('sports_items_metadata.json', products)]:
        target = root / 'data' / name
        temporary = target.with_suffix('.json.tmp')
        temporary.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(target)
    print('Exported verified Sports catalog', flush=True)
print(json.dumps(report, ensure_ascii=True, indent=2))
