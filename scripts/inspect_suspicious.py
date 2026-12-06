import csv
import re

csv_file = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\Master_Product_List_All_Combined.csv"

with open(csv_file, 'r', encoding='utf-8', errors='replace') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

test_pattern = re.compile(r'\b(test|sample|dummy|demo|temp|fake|testing|placeholder)\b', re.IGNORECASE)

print(f"Total rows: {len(rows)}")

all_suspicious = []
for i, r in enumerate(rows):
    name = (r.get('Name') or '').strip()
    upc = (r.get('UPC') or '').strip()
    reason = []
    if not name:
        reason.append('EMPTY_NAME')
    if name.isdigit():
        reason.append('NUMERIC_NAME')
    elif len(name) <= 3:
        reason.append('SHORT_NAME')
    if test_pattern.search(name):
        reason.append('TEST_KEYWORD_IN_NAME')
    
    # Check if category, dept, or manufacturer is also test/synthetic
    cat = (r.get('Category') or '').strip()
    dept = (r.get('Department') or '').strip()
    mfr = (r.get('Manufacturer') or '').strip()
    if test_pattern.search(cat) or test_pattern.search(dept) or test_pattern.search(mfr):
        reason.append('TEST_IN_METADATA')
    if cat.lower() in ['test', 'pablo category', 'pablo sub child', 'test category pos']:
        reason.append('PLACEHOLDER_CAT')
    if dept.lower() in ['xy', 'ab1', 'dep 11', 'department name', 'department cc 12', 'department pos 23', 'new dept pos 4545']:
        reason.append('PLACEHOLDER_DEPT')

    if reason:
        all_suspicious.append((i, reason, r))

print(f"Total suspicious/synthetic rows: {len(all_suspicious)}")
print("\nFirst 30 suspicious rows:")
for i, reasons, r in all_suspicious[:30]:
    print(f"Row {i} | Reasons: {reasons} | UPC: {r.get('UPC')} | Name: '{r.get('Name')}' | Dept: '{r.get('Department')}' | Cat: '{r.get('Category')}' | Mfr: '{r.get('Manufacturer')}'")
