import csv
import json
import re

csv_file = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\Master_Product_List_All_Combined.csv"

with open(csv_file, 'r', encoding='utf-8', errors='replace') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

# Deduplicate by UPC (taking first or best)
unique_rows = {}
for r in rows:
    upc = (r.get('UPC') or '').strip()
    if upc not in unique_rows:
        unique_rows[upc] = r

suspicious_items = []
for upc, r in unique_rows.items():
    name = (r.get('Name') or '').strip()
    cat = (r.get('Category') or '').strip()
    dept = (r.get('Department') or '').strip()
    mfr = (r.get('Manufacturer') or '').strip()
    
    is_suspicious = False
    reasons = []
    if not name:
        is_suspicious = True
        reasons.append('EMPTY_NAME')
    if name.isdigit():
        is_suspicious = True
        reasons.append('NUMERIC')
    elif len(name) <= 3:
        is_suspicious = True
        reasons.append('SHORT')
    if re.search(r'test|dummy|demo|temp|fake|sample|placeholder', name, re.I):
        is_suspicious = True
        reasons.append('TEST_NAME')
    if re.search(r'test|pablo', cat, re.I) and (name.isdigit() or re.search(r'test|prod', name, re.I)):
        is_suspicious = True
        reasons.append('TEST_CAT_PROD')
    if re.search(r'test', mfr, re.I) or re.search(r'test', dept, re.I):
        is_suspicious = True
        reasons.append('TEST_MFR_DEPT')
    if re.search(r'prod\s*\d|update\d', name, re.I):
        is_suspicious = True
        reasons.append('PROD_UPDATE_NUM')

    if is_suspicious:
        suspicious_items.append({
            'upc': upc,
            'name': name,
            'dept': dept,
            'cat': cat,
            'mfr': mfr,
            'reasons': reasons
        })

print(f"Total unique suspicious items: {len(suspicious_items)}")
with open(r"scripts\suspicious_items.json", "w", encoding="utf-8") as f:
    json.dump(suspicious_items, f, indent=2)

print("Saved to scripts/suspicious_items.json")
