import openpyxl

file_path = r"C:\Huzeif Data\FTX Comm\FTX Comm All Product data\import\import.xlsx"
wb = openpyxl.load_workbook(file_path, data_only=True)

if 'Glossary   Field Definition' in wb.sheetnames:
    glossary = wb['Glossary   Field Definition']
    print(f"Glossary has {glossary.max_row} rows:")
    for r in range(1, min(30, glossary.max_row + 1)):
        vals = [cell.value for cell in glossary[r] if cell.value is not None]
        if vals:
            print(f"Row {r}: {vals}")
