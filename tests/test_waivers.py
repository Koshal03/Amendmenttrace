from datetime import date
from amendmenttrace.waivers import waiver_status
def test_waiver_dates():
    assert waiver_status("2026-01-01","2026-12-31",date(2026,6,1))=="ACTIVE"
    assert waiver_status("2026-07-01","2026-12-31",date(2026,6,1))=="NOT_YET_EFFECTIVE"
    assert waiver_status("2026-01-01","2026-06-01",date(2026,6,2))=="EXPIRED"
