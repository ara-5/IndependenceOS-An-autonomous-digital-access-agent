from redact import leaked, mask_profile, restore, scrub

P = {"full_name": "Amira Hassan", "emirates_id": "784-1990-1234567-1", "mobile": "+971501234567",
     "email": "amira.hassan@example.com", "contract_type": "Residential", "new_start_date": "2027-01-01"}


def test_mask_hides_only_sensitive_fields():
    m = mask_profile(P)
    assert m["emirates_id"] == "{{emirates_id}}"
    assert m["contract_type"] == "Residential"
    assert not leaked(str(m), P)


def test_scrub_removes_values_echoed_by_the_page():
    page = "Summary: Amira Hassan, 784-1990-1234567-1, amira.hassan@example.com"
    out = scrub(page, P)
    assert not leaked(out, P)
    assert "{{emirates_id}}" in out


def test_scrub_catches_digits_only_forms():
    page = "ID 784199012345671 phone 971501234567"
    out = scrub(page, P)
    assert not leaked(out, P) and "{{emirates_id}}" in out and "{{mobile}}" in out
    assert leaked(page, P) == ["emirates_id", "mobile"]


def test_restore_round_trip_and_unknown_placeholder():
    assert restore("{{email}}", P) == P["email"]
    assert restore("{{nope}}", P) == "{{nope}}"
    assert restore("2027-01-01", P) == "2027-01-01"
