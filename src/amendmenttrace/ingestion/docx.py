from docx import Document

def extract_docx(path: str) -> list[dict]:
    doc = Document(path)
    blocks = []
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip():
            blocks.append({"kind": "paragraph", "index": i, "style": p.style.name, "text": p.text})
    for ti, table in enumerate(doc.tables):
        rows = [[cell.text for cell in row.cells] for row in table.rows]
        blocks.append({"kind": "table", "index": ti, "rows": rows})
    return blocks
