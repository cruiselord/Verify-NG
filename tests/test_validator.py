from api.services.validator import validate, is_expired, is_valid_date


def test_valid_nin_passes():
    fields = {
        "nin": "12345678901",
        "date_of_birth": "1990-05-15",
        "expiry_date": "2030-01-01",
        "gender": "M",
    }
    result = validate(fields, "NIN_SLIP")
    assert result.all_valid is True
    assert result.checks["nin"].passed is True


def test_invalid_nin_fails():
    fields = {
        "nin": "12345",
        "date_of_birth": "1990-05-15",
        "expiry_date": "2030-01-01",
        "gender": "M",
    }
    result = validate(fields, "NIN_SLIP")
    assert result.all_valid is False
    assert result.checks["nin"].passed is False


def test_expired_document_fails():
    fields = {
        "nin": "12345678901",
        "date_of_birth": "1990-05-15",
        "expiry_date": "2020-01-01",
        "gender": "M",
    }
    result = validate(fields, "NIN_SLIP")
    assert result.all_valid is False
    assert "DOCUMENT_EXPIRED" in result.warnings


def test_underage_fails():
    fields = {
        "nin": "12345678901",
        "date_of_birth": "2020-01-01",
        "expiry_date": "2030-01-01",
        "gender": "M",
    }
    result = validate(fields, "NIN_SLIP")
    assert result.all_valid is False
    assert result.checks["date_of_birth"].passed is False


def test_passport_format():
    fields = {
        "passport_number": "A12345678",
        "date_of_birth": "1990-05-15",
        "expiry_date": "2030-01-01",
    }
    result = validate(fields, "INTERNATIONAL_PASSPORT")
    assert result.all_valid is True
    assert result.checks["passport_number"].passed is True


def test_invalid_passport_format():
    fields = {
        "passport_number": "123456789",
        "date_of_birth": "1990-05-15",
        "expiry_date": "2030-01-01",
    }
    result = validate(fields, "INTERNATIONAL_PASSPORT")
    assert result.all_valid is False
    assert result.checks["passport_number"].passed is False


def test_unknown_doc_type_returns_valid():
    fields = {"some_field": "test"}
    result = validate(fields, "UNKNOWN")
    assert result.all_valid is True


def test_missing_field_fails():
    fields = {}
    result = validate(fields, "NIN_SLIP")
    assert result.all_valid is False
