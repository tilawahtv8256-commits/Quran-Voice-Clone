import openpyxl

wb = openpyxl.load_workbook(r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\import\import.xlsx")
ws = wb["Product Sheet"]

print("Row 1 cell styles:")
for col in range(1, 10):
    c = ws.cell(1, col)
    print(f"Col {col} ({c.value}): fill={c.fill.fill_type}, font={c.font.name}, bold={c.font.bold}")

print("\nRow 2 cell styles:")
for col in range(1, 10):
    c = ws.cell(2, col)
    print(f"Col {col} ({c.value}): fill={c.fill.fill_type}, font={c.font.name}, bold={c.font.bold}")

print("\nRow 3 sample data cell types:")
for col in range(1, 16):
    c = ws.cell(3, col)
    print(f"Col {col} ({ws.cell(2, col).value}): value={c.value!r}, data_type={c.data_type}")
