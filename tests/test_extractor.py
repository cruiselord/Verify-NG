from api.services.extractor import distribute_confidence, EXPECTED_FIELDS


def test_distribute_confidence_nin():
    fields = {"surname": "OLADELE", "nin": "12345678901", "date_of_birth": "1990-05-15", "address": "Lagos"}
    result = distribute_confidence(fields, 0.85, "NIN_SLIP")
    assert result["surname"].value == "OLADELE"
    assert result["surname"].confidence >= 0.89
    assert result["nin"].value == "12345678901"
    assert result["date_of_birth"].confidence <= 0.95
    assert result["address"].confidence <= 0.85


def test_distribute_confidence_extra_fields():
    fields = {"surname": "OLADELE", "nin": "12345678901", "unexpected_field": "value"}
    result = distribute_confidence(fields, 0.8, "NIN_SLIP")
    assert "surname" in result
    assert "nin" in result
    assert "unexpected_field" in result


def test_expected_fields_nin():
    assert "surname" in EXPECTED_FIELDS["NIN_SLIP"]
    assert "nin" in EXPECTED_FIELDS["NIN_SLIP"]
    assert "date_of_birth" in EXPECTED_FIELDS["NIN_SLIP"]


def test_expected_fields_passport():
    assert "passport_number" in EXPECTED_FIELDS["INTERNATIONAL_PASSPORT"]
    assert "mrz" not in EXPECTED_FIELDS["INTERNATIONAL_PASSPORT"]


def test_expected_fields_dl():
    assert "licence_number" in EXPECTED_FIELDS["DRIVERS_LICENCE"]
    assert "licence_class" in EXPECTED_FIELDS["DRIVERS_LICENCE"]


def test_distribute_empty_fields():
    result = distribute_confidence({}, 0.9, "NIN_SLIP")
    assert result == {}
