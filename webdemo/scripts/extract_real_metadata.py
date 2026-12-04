import gzip
import ast
import json
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
REV_PATH = BASE_DIR / "reviews_Beauty_5.json.gz"
META_PATH = BASE_DIR / "meta_Beauty.json.gz"
TXT_PATH = BASE_DIR / "data" / "Beauty.txt"
OUT_PATH = BASE_DIR / "data" / "beauty_items_metadata.json"
ASIN_MAP_OUT = BASE_DIR / "data" / "beauty_id2asin_real.json"

print("1. Reading reviews_Beauty_5.json.gz to rebuild sequences...")
user_reviews = defaultdict(list)
with gzip.open(REV_PATH, "rt", encoding="utf-8") as f:
    for line in f:
        try:
            r = json.loads(line)
        except Exception:
            r = ast.literal_eval(line)
        user_reviews[r["reviewerID"]].append((r["unixReviewTime"], r["asin"]))

for uid in user_reviews:
    user_reviews[uid].sort(key=lambda x: x[0])

print(f"   Loaded {len(user_reviews):,} users from raw reviews.")

print("2. Reading Beauty.txt...")
with open(TXT_PATH, "r", encoding="utf-8") as f:
    txt_lines = [l.strip().split() for l in f if l.strip()]

raw_uids = list(user_reviews.keys())
assert len(txt_lines) == len(raw_uids), "Số lượng user không khớp!"

# Xây dựng ánh xạ item_id (int) <-> ASIN
id2asin = {}
asin2id = {}

for i, line in enumerate(txt_lines):
    txt_items = [int(x) for x in line[1:]]
    raw_asins = [x[1] for x in user_reviews[raw_uids[i]]]
    assert len(txt_items) == len(raw_asins)
    for item_id, asin in zip(txt_items, raw_asins):
        if item_id in id2asin:
            assert id2asin[item_id] == asin, f"Mâu thuẫn tại item {item_id}: {id2asin[item_id]} != {asin}"
        else:
            id2asin[item_id] = asin
            asin2id[asin] = item_id

print(f"   Matched 100%: {len(id2asin):,} item IDs -> ASINs.")

# Save real id2asin
with open(ASIN_MAP_OUT, "w", encoding="utf-8") as f:
    json.dump({str(k): v for k, v in id2asin.items()}, f, indent=2, ensure_ascii=False)
print("   Saved real id2asin file successfully.")

print("3. Reading meta_Beauty.json.gz to extract Title, Image, Price...")
meta_dict = {}
with gzip.open(META_PATH, "rt", encoding="utf-8") as f:
    for line in f:
        try:
            m = ast.literal_eval(line)
        except Exception:
            try:
                m = json.loads(line)
            except Exception:
                continue
        asin = m.get("asin")
        if asin in asin2id:
            item_id = asin2id[asin]
            cats = m.get("categories", [])
            cat_str = " > ".join(cats[0]) if cats and isinstance(cats[0], list) else (str(cats) if cats else "Beauty")
            
            meta_dict[item_id] = {
                "item_id": item_id,
                "asin": asin,
                "title": m.get("title") or f"Beauty Product #{item_id}",
                "price": m.get("price"),
                "imUrl": m.get("imUrl"),
                "category": cat_str,
                "brand": m.get("brand") or ""
            }

print(f"   Found metadata for {len(meta_dict):,} / {len(id2asin):,} items.")

# Fallback for any missing items
full_items_metadata = {}
missing = 0
for item_id in range(1, len(id2asin) + 1):
    if item_id in meta_dict:
        full_items_metadata[item_id] = meta_dict[item_id]
    else:
        missing += 1
        asin = id2asin.get(item_id, f"UNKNOWN_{item_id}")
        full_items_metadata[item_id] = {
            "item_id": item_id,
            "asin": asin,
            "title": f"Amazon Beauty Product #{item_id} ({asin})",
            "price": None,
            "imUrl": None,
            "category": "Beauty",
            "brand": ""
        }

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(full_items_metadata, f, indent=2, ensure_ascii=False)

print(f"   Done! Saved metadata file. Full: {len(meta_dict):,}, missing: {missing}")
