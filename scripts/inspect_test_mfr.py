import json

with open(r"scripts\suspicious_items.json", "r", encoding="utf-8") as f:
    items = json.load(f)

test_mfr_only = [x for x in items if x['reasons'] == ['TEST_MFR_DEPT']]
print(f"Items where only MFR or DEPT contains 'test': {len(test_mfr_only)}")

for x in test_mfr_only[:25]:
    print(f"Name: {x['name']:<45} | Mfr: {x['mfr']:<25} | Dept: {x['dept']}")
