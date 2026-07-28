import numpy as np
from api.config import settings
from api.services.fraud_detector import (
    run_fraud_checks,
    check_laplacian_variance,
    DOC_TYPE_EXPECTED_FIELDS,
)


def test_authentic_when_high_confidence():
    fields = {"surname": "OLADELE", "firstname": "ADEGOKE", "nin": "12345678901", "date_of_birth": "1990-05-15", "gender": "M"}
    result = run_fraud_checks(None, fields, "NIN_SLIP", 0.9)
    assert result.status == "AUTHENTIC"
    assert result.score < 0.3


def test_suspicious_when_low_confidence():
    fields = {"surname": "OLADELE"}
    result = run_fraud_checks(None, fields, "NIN_SLIP", 0.3)
    assert result.status == "SUSPICIOUS"
    assert result.score >= 0.3


def test_suspicious_when_empty_fields():
    fields = {}
    result = run_fraud_checks(None, fields, "NIN_SLIP", 0.2)
    assert result.status == "SUSPICIOUS"
    assert 0.3 <= result.score < 0.6


def test_missing_required_fields_triggers_signal():
    fields = {"date_of_birth": "1990-05-15"}
    result = run_fraud_checks(None, fields, "NIN_SLIP", 0.85)
    assert "MISSING_REQUIRED_FIELDS" in result.signals_detected


def test_manual_review_recommended_when_suspicious():
    fields = {"surname": "OLADELE"}
    result = run_fraud_checks(None, fields, "NIN_SLIP", 0.65)
    assert result.manual_review_recommended is True


def test_doc_type_expected_fields():
    assert "surname" in DOC_TYPE_EXPECTED_FIELDS["NIN_SLIP"]
    assert "passport_number" in DOC_TYPE_EXPECTED_FIELDS["INTERNATIONAL_PASSPORT"]
    assert "licence_number" in DOC_TYPE_EXPECTED_FIELDS["DRIVERS_LICENCE"]


def test_check_laplacian_variance():
    sharp = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
    blurred = np.ones((100, 100, 3), dtype=np.uint8) * 128
    assert not check_laplacian_variance(sharp, threshold=1.0)
    assert check_laplacian_variance(blurred, threshold=200.0)


def test_disabled_fraud_detection(monkeypatch):
    monkeypatch.setattr(settings, "fraud_detection_enabled", False)
    result = run_fraud_checks(None, {}, "NIN_SLIP", 0.0)
    assert result.status == "AUTHENTIC"
    assert result.score == 0.0
    assert result.manual_review_recommended is False
