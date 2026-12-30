from decimal import Decimal, InvalidOperation
def numeric_match(predicted, expected, tolerance=Decimal("0.0001")):
    try: return abs(Decimal(str(predicted))-Decimal(str(expected)))<=tolerance
    except (InvalidOperation,TypeError,ValueError): return False
def grade_task(prediction:dict,gold:dict):
    fields=["operative_version_id","status"]
    checks={f:prediction.get(f)==gold.get(f) for f in fields}
    checks["actual"]=numeric_match(prediction.get("actual"),gold.get("actual")) if gold.get("actual") is not None else prediction.get("actual") is None
    checks["abstention"]=prediction.get("abstained",False)==gold.get("abstained",False)
    total=sum(checks.values())/len(checks)
    return {"components":checks,"exact_component_fraction":total,"gradable":gold.get("review_state")=="reviewed"}
def grade_evidence(predicted, gold):
    """Strict exact-span baseline; expert entailment review remains necessary."""
    expected={(x.get("document_id"),x.get("page"),x.get("quote")) for x in gold}
    got={(x.get("document_id"),x.get("page"),x.get("quote")) for x in predicted}
    return {"precision":len(got&expected)/len(got) if got else 0.0,
            "recall":len(got&expected)/len(expected) if expected else 0.0,
            "exact_match":got==expected}
