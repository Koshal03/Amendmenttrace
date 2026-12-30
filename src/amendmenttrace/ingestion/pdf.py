from pathlib import Path
import fitz

def extract_pdf(path: str | Path, use_ocr=True, min_text_chars=30) -> list[dict]:
    """Extract native text; attempt Tesseract OCR for image-only/near-empty pages."""
    doc=fitz.open(path); out=[]
    for idx,page in enumerate(doc):
        text=page.get_text("text") or ""; method="native"
        if use_ocr and len(text.strip()) < min_text_chars:
            try:
                import pytesseract
                from PIL import Image
                pix=page.get_pixmap(matrix=fitz.Matrix(2,2), alpha=False)
                import io
                image=Image.open(io.BytesIO(pix.tobytes("png")))
                ocr=pytesseract.image_to_string(image)
                if ocr.strip(): text=ocr; method="tesseract"
                else: method="empty"
            except Exception:
                method="native_empty_ocr_unavailable"
        out.append({"page":idx+1,"text":text,"method":method,"needs_ocr":method!="native"})
    return out
