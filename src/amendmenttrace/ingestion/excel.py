from openpyxl import load_workbook

def extract_xlsx(path: str) -> dict:
    wb = load_workbook(path, data_only=False, read_only=True)
    result = {}
    for ws in wb.worksheets:
        result[ws.title] = [
            {"cell": cell.coordinate, "value": cell.value}
            for row in ws.iter_rows() for cell in row if cell.value is not None
        ]
    return result
