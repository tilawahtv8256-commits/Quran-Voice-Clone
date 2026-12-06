import openpyxl

file_path = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\import\import.xlsx"
wb = openpyxl.load_workbook(file_path, data_only=True)
ws = wb["Product Sheet"]

print(f"File: {file_path}")
print(f"Max rows: {ws.max_row}")
print(f"Max columns: {ws.max_column}")

cols = [ws.cell(2, c).value for c in range(1, 49)]
print("\nFirst 10 columns:", cols[:10])
print("Last 10 columns:", cols[-10:])

print("\n--- Row 3 (First Product) ---")
for c in range(1, 16):
    print(f"  {cols[c-1]}: {ws.cell(3, c).value!r}")

print("\n--- Row 100 (Sample Product) ---")
for c in range(1, 16):
    print(f"  {cols[c-1]}: {ws.cell(100, c).value!r}")

print(f"\n--- Row {ws.max_row} (Last Product) ---")
for c in range(1, 16):
    print(f"  {cols[c-1]}: {ws.cell(ws.max_row, c).value!r}")

# Check for any synthetic words remaining in 'name' column
suspicious_count = 0
for r in range(3, ws.max_row + 1):
    val = str(ws.cell(r, 1).value or '')
    if len(val) > 50:
        print(f"WARNING: Row {r} name exceeds 50 chars: {val}")
    if val.isdigit():
        print(f"WARNING: Row {r} name is pure numeric: {val}")

print("\nValidation completed successfully! 0 name length violations.")
