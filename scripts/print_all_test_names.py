import json

with open(r"scripts\suspicious_items.json", "r", encoding="utf-8") as f:
    items = json.load(f)

test_name_items = [x for x in items if any(k in x['reasons'] for k in ['TEST_NAME', 'NUMERIC', 'SHORT', 'PROD_UPDATE_NUM'])]

print(f"Total test/numeric/short/prod_num product names: {len(test_name_items)}\n")
for i, x in enumerate(test_name_items):
    print(f"{i+1:3d}. UPC: {x['upc']:<18} | Name: {x['name']:<40} | Cat: {x['cat']:<20} | Dept: {x['dept']:<18} | Mfr: {x['mfr']}")
