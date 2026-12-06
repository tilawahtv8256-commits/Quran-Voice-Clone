import csv

csv_file = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\Master_Product_List_All_Combined.csv"

with open(csv_file, 'r', encoding='utf-8', errors='replace') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

over_50 = []
numeric_names = []
test_names = []
short_names = []

for r in rows:
    name = (r.get('Name') or '').strip()
    upc = (r.get('UPC') or '').strip()
    if len(name) > 50:
        over_50.append((upc, name, len(name)))
    if name.isdigit():
        numeric_names.append((upc, name))
    elif 'test' in name.lower():
        test_names.append((upc, name))
    elif len(name) <= 3:
        short_names.append((upc, name))

print(f"Names > 50 chars: {len(over_50)}")
print(f"Pure numeric names: {len(numeric_names)}")
print(f"Names with 'test': {len(test_names)}")
print(f"Short names <= 3 chars: {len(short_names)}")

print("\n--- Sample Names > 50 chars ---")
for upc, name, l in over_50[:10]:
    print(f"Length {l}: {name}")

print("\n--- All Pure Numeric Names ---")
for upc, name in numeric_names:
    print(f"UPC: {upc} -> Name: {name}")

print("\n--- All Names with 'test' ---")
for upc, name in test_names[:30]:
    print(f"UPC: {upc} -> Name: {name}")

print("\n--- All Short Names <= 3 chars ---")
for upc, name in short_names:
    print(f"UPC: {upc} -> Name: {name}")
