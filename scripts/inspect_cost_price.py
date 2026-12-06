import csv

csv_file = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\Master_Product_List_All_Combined.csv"

with open(csv_file, 'r', encoding='utf-8', errors='replace') as f:
    reader = csv.DictReader(f)
    rows = list(reader)

cost_samples = []
price_samples = []
empty_cost = 0
empty_price = 0

for r in rows:
    cost = (r.get('Cost') or '').strip().replace('$', '').replace(',', '')
    price = (r.get('Price') or '').strip().replace('$', '').replace(',', '')
    if not cost: empty_cost += 1
    if not price: empty_price += 1
    try:
        c_val = float(cost)
    except:
        c_val = None
    try:
        p_val = float(price)
    except:
        p_val = None

print(f"Total rows: {len(rows)}")
print(f"Empty cost: {empty_cost}, Empty price: {empty_price}")
print("First 10 cost/price parsed:")
for r in rows[:10]:
    c_raw = r.get('Cost')
    p_raw = r.get('Price')
    c_clean = float(c_raw.replace('$', '').replace(',', '')) if c_raw else 0.0
    p_clean = float(p_raw.replace('$', '').replace(',', '')) if p_raw else 0.0
    print(f"Cost: {c_raw} -> {c_clean} | Price: {p_raw} -> {p_clean}")
