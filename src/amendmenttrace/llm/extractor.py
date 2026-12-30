"""Optional evidence-constrained LLM extraction adapter (OpenAI-compatible API)."""
import os, json
import httpx
from pydantic import BaseModel, Field, ValidationError

class ExtractedField(BaseModel):
    field: str
    value: str
    source_quote: str = Field(min_length=1)
    page: int = Field(ge=1)
    confidence: str = Field(description="low, medium or high")
    notes: str = ""

class ExtractionResponse(BaseModel):
    fields: list[ExtractedField]
    abstentions: list[str] = []

def extract_contract_fields(text_pages: list[dict], requested_fields: list[str] | None=None):
    """Extract candidate fields only. Every quote must be an exact substring of supplied page text."""
    api_key=os.getenv("LLM_API_KEY")
    model=os.getenv("LLM_MODEL")
    base=os.getenv("LLM_BASE_URL","https://api.openai.com/v1")
    if not api_key or not model:
        raise RuntimeError("Set LLM_API_KEY and LLM_MODEL to enable optional AI extraction.")
    requested_fields=requested_fields or ["loan_amount","interest_rate","maturity_date","financial_covenants","waivers"]
    payload={"pages":[{"page":int(p["page"]),"text":p["text"][:16000]} for p in text_pages],
             "requested_fields":requested_fields}
    system=("You extract candidate facts from credit documents. Never infer absent facts. "
            "Return JSON with fields and abstentions. Every field must include an exact verbatim source_quote "
            "and page number from the supplied pages. If unsupported, abstain. Do not calculate ratios or give legal advice.")
    with httpx.Client(timeout=90) as client:
        response=client.post(base.rstrip("/")+"/chat/completions",
          headers={"Authorization":f"Bearer {api_key}","Content-Type":"application/json"},
          json={"model":model,"temperature":0,"response_format":{"type":"json_object"},
                "messages":[{"role":"system","content":system},
                            {"role":"user","content":json.dumps(payload)}]})
        response.raise_for_status()
        raw=response.json()["choices"][0]["message"]["content"]
    parsed=ExtractionResponse.model_validate_json(raw)
    page_map={int(p["page"]):p["text"] for p in text_pages}
    verified=[]
    for field in parsed.fields:
        page_text=page_map.get(field.page,"")
        exact=field.source_quote in page_text
        verified.append({**field.model_dump(),"quote_verified":exact,
                         "verification_note":None if exact else "Quote not found verbatim; discard or manually review."})
    return {"fields":verified,"abstentions":parsed.abstentions,
            "notice":"LLM outputs are candidate interpretations. Exact quote match verifies presence only, not semantic correctness."}
