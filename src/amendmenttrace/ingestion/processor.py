from pathlib import Path
import hashlib, tempfile
from .pdf import extract_pdf
from .docx import extract_docx
from .excel import extract_xlsx

ALLOWED={".pdf",".docx",".xlsx",".xlsm"}

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def process_bytes(filename: str, data: bytes, use_ocr=True):
    suffix=Path(filename).suffix.lower()
    if suffix not in ALLOWED:
        raise ValueError(f"Unsupported file type: {suffix}. Allowed: {', '.join(sorted(ALLOWED))}")
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
        f.write(data); temp=Path(f.name)
    try:
        if suffix==".pdf":
            pages=extract_pdf(temp, use_ocr=use_ocr)
            return pages, {"kind":"pdf","pages":len(pages)}
        if suffix==".docx":
            blocks=extract_docx(str(temp))
            text=[]
            for b in blocks:
                if b["kind"]=="paragraph": text.append(b["text"])
                else: text.extend([" | ".join(map(str,row)) for row in b["rows"]])
            return [{"page":1,"text":"\n".join(text),"method":"docx"}], {"kind":"docx","blocks":len(blocks)}
        sheets=extract_xlsx(str(temp))
        text=[]
        for sheet, cells in sheets.items():
            text.append(f"[SHEET: {sheet}]")
            text.extend(f'{c["cell"]}: {c["value"]}' for c in cells)
        return [{"page":1,"text":"\n".join(text),"method":"xlsx"}], {"kind":"xlsx","sheets":list(sheets)}
    finally:
        temp.unlink(missing_ok=True)
