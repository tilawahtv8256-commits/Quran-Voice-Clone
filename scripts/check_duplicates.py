import csv
from collections import defaultdict, Counter

csv_file = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\Master_Product_List_All_Combined.csv"

with open(csv_file, 'r', encoding='utf-8', errors='replace') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

upc_map = defaultdict(list)
for r in rows:
    upc = (r.get('UPC') or '').strip()
    upc_map[upc].append(r)

print(f"Total rows: {len(rows)}")
print(f"Unique UPCs: {len(upc_map)}")

duplicates = {k: v for k, v in upc_map.items() if len(v) > 1}
print(f"UPCs with duplicates: {len(duplicates)}")

# Analyze all names that look synthetic or dirty
dirty_names = []
for upc, r_list in upc_map.items():
    name = r_list[0].get('Name', '').strip()
    # Check if name has synthetic patterns
    # e.g., numbers only, test keywords, dates like 02022024, etc.
    dirty_names.append((upc, name, r_list[0]))

print("\nSample duplicates:")
count = 0
for upc, items in duplicates.items():
    if count >= 5: break
    names = [x.get('Name') for x in items]
    cats = [x.get('Category') for x in items]
    print(f"UPC {upc}: Names={names}, Cats={cats}")
    count += 1
