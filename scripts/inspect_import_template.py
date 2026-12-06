import os
import openpyxl

file_path = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\import\import.xlsx"

wb = openpyxl.load_workbook(file_path, data_only=True)
print("Sheet names:", wb.sheetnames)

sheet = wb.active
print("Active sheet title:", sheet.title)
print(f"Dimensions: {sheet.max_row} rows, {sheet.max_column} columns")

headers = [cell.value for cell in sheet[1]]
print("\nHeaders in import.xlsx:")
for idx, h in enumerate(headers, 1):
    print(f"  {idx}. {h}")

print("\nSample rows (first 5 rows):")
for r in range(2, min(7, sheet.max_row + 1)):
    row_vals = [cell.value for cell in sheet[r]]
    print(f"Row {r}: {row_vals}")
