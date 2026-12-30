from decimal import Decimal, DivisionByZero, InvalidOperation
from ..schemas import CovenantRule, CalculationResult

def _missing(rule: CovenantRule, names: list[str]) -> list[str]:
    return [n for n in names if getattr(rule, n) is None]

def calculate(rule: CovenantRule) -> CalculationResult:
    """Illustrative calculators; actual contract definitions must be configured per agreement."""
    notes: list[str] = ["Illustrative formula only; validate against executed agreement definition."]
    try:
        if rule.metric == "debt_to_ebitda":
            missing = _missing(rule, ["debt", "ebitda"])
            if missing: return _insufficient(rule, missing)
            adjusted_ebitda = rule.ebitda + min(rule.addbacks, rule.addback_cap)
            if adjusted_ebitda <= 0: raise ValueError("Adjusted EBITDA must be positive.")
            numerator = rule.debt - rule.cash
            if numerator < 0: notes.append("Net debt is negative under supplied inputs.")
            actual = numerator / adjusted_ebitda
            formula = "(debt - cash) / (EBITDA + min(addbacks, cap))"
            inputs = {"debt": str(rule.debt), "cash": str(rule.cash), "ebitda": str(rule.ebitda),
                      "addbacks": str(rule.addbacks), "addback_cap": str(rule.addback_cap),
                      "adjusted_ebitda": str(adjusted_ebitda)}
        elif rule.metric == "interest_coverage":
            missing = _missing(rule, ["ebitda", "interest"])
            if missing: return _insufficient(rule, missing)
            if rule.interest <= 0: raise ValueError("Interest expense must be positive.")
            actual = rule.ebitda / rule.interest
            formula = "EBITDA / interest expense"
            inputs = {"ebitda": str(rule.ebitda), "interest": str(rule.interest)}
        elif rule.metric == "current_ratio":
            missing = _missing(rule, ["current_assets", "current_liabilities"])
            if missing: return _insufficient(rule, missing)
            if rule.current_liabilities <= 0: raise ValueError("Current liabilities must be positive.")
            actual = rule.current_assets / rule.current_liabilities
            formula = "current assets / current liabilities"
            inputs = {"current_assets": str(rule.current_assets), "current_liabilities": str(rule.current_liabilities)}
        else:
            missing = _missing(rule, ["ebitda", "debt_service"])
            if missing: return _insufficient(rule, missing)
            if rule.debt_service <= 0: raise ValueError("Debt service must be positive.")
            actual = rule.ebitda / rule.debt_service
            formula = "EBITDA / debt service (illustrative; contract may define CFADS)"
            inputs = {"ebitda": str(rule.ebitda), "debt_service": str(rule.debt_service)}
        headroom = rule.threshold - actual if rule.operator == "max" else actual - rule.threshold
        status = "PASS" if headroom >= 0 else "BREACH"
        return CalculationResult(covenant_id=rule.covenant_id, formula=formula, inputs=inputs,
                                 actual=actual, threshold=rule.threshold, headroom=headroom,
                                 status=status, notes=notes)
    except (DivisionByZero, InvalidOperation, ValueError) as exc:
        return CalculationResult(covenant_id=rule.covenant_id, formula="not computed", inputs={},
                                 actual=None, threshold=rule.threshold, headroom=None,
                                 status="INVALID", notes=[str(exc)])

def _insufficient(rule: CovenantRule, missing: list[str]) -> CalculationResult:
    return CalculationResult(covenant_id=rule.covenant_id, formula="not computed", inputs={},
                             actual=None, threshold=rule.threshold, headroom=None,
                             status="INSUFFICIENT_EVIDENCE",
                             notes=["Missing required inputs: " + ", ".join(missing)])
