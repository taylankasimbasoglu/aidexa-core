from datetime import date
from aidexa_people.calendar_verified import coverage_fingerprint,coverage_missing

def test_coverage_requires_exact_attestation():
    b=dict(year=2030,source='official',ramadan=date(2030,2,5),sacrifice=date(2030,4,15))
    assert coverage_missing({2030},[b],[])==[2030]
    a=dict(year=2030,fingerprint=coverage_fingerprint(2030,[b]))
    assert coverage_missing({2030},[b],[a])==[]
    assert coverage_missing({2030},[dict(b,source='changed')],[a])==[2030]
    assert coverage_missing({2030},[],[a])==[2030]


def test_boundary_fingerprint_and_empty_year():
    b=dict(year=2029,source='official',ramadan=date(2029,10,24),sacrifice=date(2030,1,1))
    a=dict(year=2030,fingerprint=coverage_fingerprint(2030,[b]))
    assert coverage_missing({2030},[b],[a])==[]
    assert coverage_missing({2030},[dict(b,source='changed')],[a])==[2030]
    assert coverage_missing({2030},[],[a])==[2030]
    assert coverage_missing({2030},[],[dict(year=2030,fingerprint=coverage_fingerprint(2030,[]))])==[]
    next_b=dict(year=2031,source='official',ramadan=date(2031,1,1),sacrifice=date(2031,3,11))
    assert coverage_fingerprint(2030,[b,next_b])!=a['fingerprint']
