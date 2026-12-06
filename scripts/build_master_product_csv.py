C:\Huzeif Data\FTX Comm\FTX Comm All Product data\importimport os
import glob
import csv

folder = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data"
files = sorted([
    f for f in glob.glob(os.path.join(folder, "*.csv"))
    if not os.path.basename(f).startswith("Master_")
])

print(f"Found {len(files)} source CSV files to combine.")

master_all_path = os.path.join(folder, "Master_Product_List_All_Combined.csv")
master_dedup_path = os.path.join(folder, "Master_Product_List.csv")

header = None
all_rows = []
unique_rows = []
seen_rows = set()

# Also track by UPC for clean catalog
seen_upcs = set()
unique_by_upc_rows = []

for f in files:
    with open(f, mode="r", encoding="utf-8-sig", errors="replace") as fp:
        reader = csv.reader(fp)
        try:
            h = next(reader)
        except StopIteration:
            continue
        if header is None:
            header = h
        
        for row in reader:
            if not any(row):
                continue
            all_rows.append(row)
            row_t = tuple(row)
            if row_t not in seen_rows:
                seen_rows.add(row_t)
                unique_rows.append(row)
            
            upc = row[2].strip() if len(row) > 2 else ""
            if upc and upc not in seen_upcs:
                seen_upcs.add(upc)
                unique_by_upc_rows.append(row)

# 1. Write Master Deduplicated (Standard Best Practice for Product Catalogs)
with open(master_dedup_path, mode="w", encoding="utf-8-sig", newline="") as fp:
    writer = csv.writer(fp)
    writer.writerow(header)
    writer.writerows(unique_rows)

print(f"\n1. Master Unique Product List Created:")
print(f"   -> Path: {master_dedup_path}")
print(f"   -> Total Products (Deduplicated): {len(unique_rows)}")
print(f"   -> File Size: {os.path.getsize(master_dedup_path):,} bytes")

# 2. Write Master All Combined (Raw Concat)
with open(master_all_path, mode="w", encoding="utf-8-sig", newline="") as fp:
    writer = csv.writer(fp)
    writer.writerow(header)
    writer.writerows(all_rows)

print(f"\n2. Master All Rows (Raw Concat) Created:")
print(f"   -> Path: {master_all_path}")
print(f"   -> Total Combined Rows: {len(all_rows)}")
print(f"   -> File Size: {os.path.getsize(master_all_path):,} bytes")
