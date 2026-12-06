import csv
from collections import Counter

csv_file = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\Master_Product_List_All_Combined.csv"

with open(csv_file, 'r', encoding='utf-8', errors='replace') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

major_cats = Counter()
cats = Counter()
combos = Counter()
for r in rows:
    maj = (r.get('Major Category') or '').strip()
    cat = (r.get('Category') or '').strip()
    major_cats[maj] += 1
    cats[cat] += 1
    combos[(maj, cat)] += 1

print(f"Total distinct Major Categories: {len(major_cats)}")
print(f"Total distinct Categories: {len(cats)}")
print("\nTop 15 Major Categories:")
for k, v in major_cats.most_common(15):
    print(f"  {k}: {v}")

print("\nSample (Major Category, Category) combos:")
for (m, c), v in combos.most_common(15):
    print(f"  '{m}' > '{c}': {v}")
