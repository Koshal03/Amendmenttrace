from datetime import date
from ..schemas import ClauseVersion

class AmbiguousTermsError(ValueError):
    pass

def resolve_clause(versions: list[ClauseVersion], test_date: date) -> ClauseVersion:
    """Resolve a clause only when one approved version is applicable.

    effective_to is exclusive. Precedence rank is used only when it is explicit
    in the curated data; ties among distinct applicable versions are ambiguous.
    """
    active = [
        v for v in versions
        if v.status == "approved"
        and v.effective_from <= test_date
        and (v.effective_to is None or test_date < v.effective_to)
    ]
    if not active:
        raise AmbiguousTermsError("No approved clause version covers the test date.")
    max_rank = max(v.precedence_rank for v in active)
    winners = [v for v in active if v.precedence_rank == max_rank]
    if len(winners) != 1:
        raise AmbiguousTermsError("Multiple equally ranked clause versions apply.")
    return winners[0]
