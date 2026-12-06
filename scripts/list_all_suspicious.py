import csv
import re

csv_file = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\Master_Product_List_All_Combined.csv"

with open(csv_file, 'r', encoding='utf-8', errors='replace') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

all_test_related = []
for r in rows:
    name = (r.get('Name') or '').strip()
    upc = (r.get('UPC') or '').strip()
    cat = (r.get('Category') or '').strip()
    dept = (r.get('Department') or '').strip()
    mfr = (r.get('Manufacturer') or '').strip()
    
    # Check if name is suspicious
    is_suspicious = False
    if name.isdigit() or len(name) <= 3:
        is_suspicious = True
    elif re.search(r'test|dummy|demo|temp|fake|sample|placeholder|prod\s*\d|update\d', name, re.I):
        is_suspicious = True
    elif re.search(r'test|pablo', cat, re.I) and (name.isdigit() or re.search(r'test|prod', name, re.I)):
        is_suspicious = True

    if is_suspicious:
        all_test_related.append((upc, name, dept, cat, mfr))

print(f"Total suspicious items: {len(all_test_related)}")
for upc, name, dept, cat, mfr in all_test_related:
    print(f"UPC: {upc:<18} | Name: {name:<38} | Dept: {dept:<18} | Cat: {cat:<20} | Mfr: {mfr}")
