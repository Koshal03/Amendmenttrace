from datetime import date
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, model_validator

class EvidenceRef(BaseModel):
    document_id: str
    page: int = Field(ge=1)
    section: str | None = None
    quote: str = Field(min_length=1)
    span_id: str | None = None

class ClauseVersion(BaseModel):
    clause_id: str
    version_id: str
    effective_from: date
    effective_to: date | None = None
    supersedes_version_id: str | None = None
    precedence_rank: int = 0
    status: Literal["approved","candidate","ambiguous"]="approved"
    evidence: list[EvidenceRef]=[]
    @model_validator(mode="after")
    def check_dates(self):
        if self.effective_to and self.effective_to<=self.effective_from:
            raise ValueError("effective_to must be later than effective_from (exclusive)")
        return self

class CovenantRule(BaseModel):
    covenant_id: str
    metric: Literal["debt_to_ebitda","interest_coverage","current_ratio","dscr"]
    threshold: Decimal
    operator: Literal["max","min"]
    addback_cap: Decimal=Decimal("0")
    debt: Decimal|None=None
    cash: Decimal=Decimal("0")
    ebitda: Decimal|None=None
    addbacks: Decimal=Decimal("0")
    interest: Decimal|None=None
    current_assets: Decimal|None=None
    current_liabilities: Decimal|None=None
    debt_service: Decimal|None=None
    evidence: list[EvidenceRef]=[]
    @model_validator(mode="after")
    def nonnegative_caps(self):
        if self.addback_cap<0: raise ValueError("addback_cap cannot be negative")
        if self.addbacks<0: raise ValueError("addbacks cannot be negative")
        if self.threshold<0: raise ValueError("threshold cannot be negative")
        return self

class CalculationResult(BaseModel):
    covenant_id: str
    formula: str
    inputs: dict[str,str]
    actual: Decimal|None
    threshold: Decimal
    headroom: Decimal|None
    status: Literal["PASS","BREACH","INSUFFICIENT_EVIDENCE","INVALID"]
    notes: list[str]=[]
    evidence: list[EvidenceRef]=[]
