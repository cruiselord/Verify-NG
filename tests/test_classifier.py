from api.services.classifier import classify_from_text, resolve_doc_type


def test_classify_nin():
    assert classify_from_text("NIN: 12345678901") == "NIN_SLIP"


def test_classify_passport():
    assert classify_from_text("Nigerian Passport") == "INTERNATIONAL_PASSPORT"


def test_classify_drivers_licence():
    assert classify_from_text("Driver's Licence") == "DRIVERS_LICENCE"
    assert classify_from_text("Driving License") == "DRIVERS_LICENCE"


def test_classify_voters_card():
    assert classify_from_text("Voter's Card PVC") == "VOTERS_CARD"


def test_classify_bvn():
    assert classify_from_text("BVN Number") == "BVN_CARD"


def test_classify_cac():
    assert classify_from_text("CAC RC1234567") == "CAC_CERTIFICATE"


def test_classify_unknown():
    assert classify_from_text("Some random text") == "UNKNOWN"


def test_resolve_with_hint():
    result = resolve_doc_type("some text", doc_type_hint="NIN")
    assert result == "NIN_SLIP"


def test_resolve_auto():
    result = resolve_doc_type("This is a Nigerian Passport document", doc_type_hint="AUTO")
    assert result == "INTERNATIONAL_PASSPORT"
