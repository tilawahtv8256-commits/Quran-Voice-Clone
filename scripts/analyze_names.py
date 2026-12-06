import csv
import re
from collections import Counter

csv_file = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\Master_Product_List_All_Combined.csv"

with open(csv_file, 'r', encoding='utf-8', errors='replace') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

print(f"Total rows: {len(rows)}")

pure_numeric = []
very_short = []
test_keywords = []
weird_patterns = []

test_pattern = re.compile(r'\b(test|sample|dummy|demo|temp|fake|testing|placeholder)\b', re.IGNORECASE)

for i, r in enumerate(rows):
    name = (r.get('Name') or '').strip()
    if not name:
        weird_patterns.append(('EMPTY', r))
    elif name.isdigit():
        pure_numeric.append(r)
    elif len(name) <= 3:
        very_short.append(r)
    elif test_pattern.search(name):
        test_keywords.append(r)

print(f"Pure numeric names: {len(pure_numeric)}")
print(f"Very short names (<=3 chars): {len(very_short)}")
print(f"Test keywords in names: {len(test_keywords)}")
print(f"Empty names: {len(weird_patterns)}")

print("\n--- Sample Pure Numeric Names ---")
for r in pure_numeric[:15]:
    print(f"UPC: {r.get('UPC')} | Name: '{r.get('Name')}' | Dept: {r.get('Department')} | Cat: {r.get('Category')} | Mfr: {r.get('Manufacturer')} | Price: {r.get('Price')}")

print("\n--- Sample Very Short Names ---")
for r in very_short[:15]:
    print(f"UPC: {r.get('UPC')} | Name: '{r.get('Name')}' | Dept: {r.get('Department')} | Cat: {r.get('Category')} | Mfr: {r.get('Manufacturer')} | Price: {r.get('Price')}")

print("\n--- Sample Test Keyword Names ---")
for r in test_keywords[:15]:
    print(f"UPC: {r.get('UPC')} | Name: '{r.get('Name')}' | Dept: {r.get('Department')} | Cat: {r.get('Category')} | Mfr: {r.get('Manufacturer')} | Price: {r.get('Price')}")
