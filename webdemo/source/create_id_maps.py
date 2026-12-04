"""
Create asin2id.json and id2asin.json mapping files for ICSRec datasets.

Since ICSRec data uses integer item IDs directly (1-indexed),
we create identity mappings: str(id) <-> int(id).

Usage:
  python create_id_maps.py --dataset beauty
  python create_id_maps.py --dataset sports
"""

import json
import argparse
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
ICSREC_DATA = SCRIPT_DIR.parent / "ICSRec" / "data"

DATASET_MAP = {
    "beauty": "Beauty",
    "sports": "Sports_and_Outdoors",
    "toys":   "Toys_and_Games",
    "ml-1m":  "ml-1m",
}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="beauty", choices=list(DATASET_MAP.keys()))
    args = parser.parse_args()

    ds_name = DATASET_MAP[args.dataset]
    txt_path = ICSREC_DATA / f"{ds_name}.txt"

    if not txt_path.exists():
        print(f"ERROR: {txt_path} not found")
        return

    # Collect all item IDs
    items = set()
    n_users = 0
    for line in txt_path.read_text().splitlines():
        parts = line.strip().split()
        if len(parts) < 2:
            continue
        n_users += 1
        for p in parts[1:]:
            items.add(int(p))

    max_item = max(items)
    print(f"Dataset: {args.dataset} ({ds_name})")
    print(f"  Users: {n_users:,}")
    print(f"  Items: {len(items):,}")
    print(f"  Max item ID: {max_item:,}")

    # Identity mapping: str(id) -> int(id)
    asin2id = {str(i): i for i in sorted(items)}
    id2asin = {i: str(i) for i in sorted(items)}

    # Save to ICSRec data directory
    asin2id_path = ICSREC_DATA / f"{args.dataset}_asin2id.json"
    id2asin_path = ICSREC_DATA / f"{args.dataset}_id2asin.json"

    with open(asin2id_path, "w") as f:
        json.dump(asin2id, f)
    with open(id2asin_path, "w") as f:
        json.dump(id2asin, f)

    print(f"  Created: {asin2id_path}")
    print(f"  Created: {id2asin_path}")

if __name__ == "__main__":
    main()
