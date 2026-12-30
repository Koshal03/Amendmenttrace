from decimal import Decimal
from amendmenttrace.schemas import CovenantRule
from amendmenttrace.finance.calculator import calculate

def test_debt_to_ebitda_applies_addback_cap():
    rule=CovenantRule(covenant_id="c1",metric="debt_to_ebitda",threshold=Decimal("2.5"),
        operator="max",debt=Decimal("100"),cash=Decimal("10"),ebitda=Decimal("40"),
        addbacks=Decimal("10"),addback_cap=Decimal("5"))
    result=calculate(rule)
    assert result.actual == Decimal("2")
    assert result.status == "PASS"

def test_missing_inputs_abstain():
    rule=CovenantRule(covenant_id="c2",metric="interest_coverage",threshold=Decimal("3"),
        operator="min",ebitda=Decimal("30"))
    assert calculate(rule).status == "INSUFFICIENT_EVIDENCE"
