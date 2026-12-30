from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field
from datetime import date
from decimal import Decimal
import json
from amendmenttrace.schemas import ClauseVersion, CovenantRule
from amendmenttrace.contracts.resolver import resolve_clause, AmbiguousTermsError
from amendmenttrace.contracts.compare import compare_clauses
from amendmenttrace.finance.calculator import calculate
from amendmenttrace.ingestion.processor import process_bytes, sha256_bytes
from amendmenttrace.storage import init_db, add_document, list_documents, get_document, delete_document, search_evidence
from amendmenttrace.llm.extractor import extract_contract_fields

app=FastAPI(title="AmendmentTrace",version="1.0.0",description="Local research prototype; not legal or credit advice.")
@app.on_event("startup")
def startup(): init_db()

class ResolveRequest(BaseModel):
    test_date: date
    versions: list[ClauseVersion]
class CompareRequest(BaseModel):
    old_text: str=Field(min_length=1)
    new_text: str=Field(min_length=1)
class EvidenceSearch(BaseModel):
    query: str=Field(min_length=3)
    limit: int=Field(default=20,ge=1,le=100)

@app.get("/health")
def health(): return {"status":"ok","project":"AmendmentTrace","version":"1.0.0","storage":"sqlite"}
@app.get("/documents")
def documents(): return list_documents()
@app.get("/documents/{doc_id}")
def document(doc_id):
    result=get_document(doc_id)
    if not result: raise HTTPException(404,"Document not found")
    return result
@app.delete("/documents/{doc_id}")
def remove_document(doc_id):
    if not delete_document(doc_id): raise HTTPException(404,"Document not found")
    return {"deleted":True,"document_id":doc_id}
@app.post("/documents")
async def upload_document(file: UploadFile=File(...), category: str=Form("unclassified"), use_ocr: bool=Form(True)):
    data=await file.read()
    if len(data)>30*1024*1024: raise HTTPException(413,"File exceeds 30 MB local prototype limit")
    try: pages,metadata=process_bytes(file.filename or "upload",data,use_ocr)
    except Exception as e: raise HTTPException(400,str(e))
    doc_id=add_document(file.filename or "upload",category,file.content_type,sha256_bytes(data),pages,metadata)
    return {"document_id":doc_id,"filename":file.filename,"category":category,"page_count":len(pages),
            "characters":sum(len(p.get("text","")) for p in pages),"metadata":metadata}
@app.post("/evidence/search")
def evidence(req: EvidenceSearch): return {"query":req.query,"results":search_evidence(req.query,req.limit)}
@app.post("/resolve")
def resolve(req: ResolveRequest):
    try: return resolve_clause(req.versions,req.test_date).model_dump(mode="json")
    except AmbiguousTermsError as e: raise HTTPException(409,str(e))
@app.post("/compare")
def compare(req: CompareRequest): return compare_clauses(req.old_text,req.new_text)
@app.post("/calculate")
def calculate_endpoint(rule: CovenantRule): return calculate(rule).model_dump(mode="json")


class AIExtractRequest(BaseModel):
    pages: list[dict]
    requested_fields: list[str] = []

@app.post("/ai/extract")
def ai_extract(req: AIExtractRequest):
    if not req.pages:
        raise HTTPException(400,"At least one page is required")
    try:
        return extract_contract_fields(req.pages, req.requested_fields or None)
    except RuntimeError as e:
        raise HTTPException(503,str(e))
    except Exception as e:
        raise HTTPException(502,f"AI provider request or validation failed: {e}")
