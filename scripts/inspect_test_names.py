import json
from collections import Counter

with open(r"scripts\suspicious_items.json", "r", encoding="utf-8") as f:
    items = json.load(f)

reason_counts = Counter()
for item in items:
    for r in item['reasons']:
        reason_counts[r] += 1

print("Reason counts:", reason_counts)

# Let's inspect items that have TEST_MFR_DEPT only vs TEST_NAME
test_name_items = [x for x in items if 'TEST_NAME' in x['reasons'] or 'NUMERIC' in x['reasons'] or 'SHORT' in x['reasons'] or 'PROD_UPDATE_NUM' in x['reasons']]
print(f"\nItems where the product NAME itself is test/numeric/short/prod_num: {len(test_name_items)}")

for x in test_name_items[:40]:
    print(f"Name: {x['name']:<35} | Cat: {x['cat']:<20} | Dept: {x['dept']:<18} | Mfr: {x['mfr']}")
