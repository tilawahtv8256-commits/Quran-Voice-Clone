import csv
from collections import defaultdict

csv_file = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\Master_Product_List_All_Combined.csv"

with open(csv_file, 'r', encoding='utf-8', errors='replace') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

upc_map = defaultdict(list)
for r in rows:
    upc = (r.get('UPC') or '').strip()
    upc_map[upc].append(r)

exact_duplicate_rows = 0
different_rows = 0

for upc, items in upc_map.items():
    if len(items) > 1:
        # Check if all items are identical
        first = items[0]
        all_same = True
        for other in items[1:]:
            for k in first:
                if first[k] != other[k]:
                    all_same = False
                    break
            if not all_same:
                break
        if all_same:
            exact_duplicate_rows += len(items) - 1
        else:
            different_rows += len(items) - 1
            print(f"UPC with differing data: {upc}")
            for item in items:
                print("  ", {k: item[k] for k in ['Name', 'Price', 'Department', 'Category', 'Manufacturer']})

print(f"\nExact duplicate rows: {exact_duplicate_rows}")
print(f"Differing duplicate rows: {different_rows}")
