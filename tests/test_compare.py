from amendmenttrace.contracts.compare import compare_clauses
def test_clause_diff_detects_threshold_change():
    x=compare_clauses("Leverage ratio shall not exceed 4.00 to 1.00.","Leverage ratio shall not exceed 3.50 to 1.00.")
    assert x["changed"] and x["similarity"]<1
    assert any("4.00" in c["old_text"] and "3.50" in c["new_text"] for c in x["changes"])
