from datetime import date
import pytest
from amendmenttrace.schemas import ClauseVersion
from amendmenttrace.contracts.resolver import resolve_clause, AmbiguousTermsError

def test_resolves_effective_version():
    old=ClauseVersion(clause_id="leverage",version_id="v1",effective_from=date(2024,1,1),
                      effective_to=date(2025,1,1),precedence_rank=1)
    new=ClauseVersion(clause_id="leverage",version_id="v2",effective_from=date(2025,1,1),
                      precedence_rank=2,supersedes_version_id="v1")
    assert resolve_clause([old,new],date(2025,3,31)).version_id=="v2"

def test_no_applicable_clause_is_ambiguous():
    v=ClauseVersion(clause_id="x",version_id="v",effective_from=date(2025,1,1))
    with pytest.raises(AmbiguousTermsError):
        resolve_clause([v],date(2024,12,31))
