from datetime import date
def waiver_status(effective_from, expires_on, as_of=None):
    as_of=as_of or date.today()
    start=date.fromisoformat(effective_from) if isinstance(effective_from,str) else effective_from
    end=date.fromisoformat(expires_on) if isinstance(expires_on,str) and expires_on else expires_on
    if as_of < start: return "NOT_YET_EFFECTIVE"
    if end and as_of > end: return "EXPIRED"
    return "ACTIVE"
