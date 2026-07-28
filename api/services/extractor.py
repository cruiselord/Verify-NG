from typing import Optional

import numpy as np

from api.config import settings
from api.ml import llm_ocr
from api.models.schemas import ExtractedField


EXPECTED_FIELDS = {
    "NIN_SLIP": [
        "surname", "firstname", "middle_name", "nin", "date_of_birth", "gender",
        "nationality", "state_of_origin", "address", "tracking_id",
        "issue_date", "expiry_date", "photograph", "signature",
        "qr_code_present", "qr_data", "barcode_data",
    ],
    "INTERNATIONAL_PASSPORT": [
        "surname", "given_names", "passport_number", "passport_type", "country_code",
        "nationality", "date_of_birth", "place_of_birth", "gender",
        "issue_date", "expiry_date", "authority", "personal_number",
        "photograph", "signature", "mrz_line1", "mrz_line2",
    ],
    "DRIVERS_LICENCE": [
        "surname", "firstname", "middle_name", "licence_number",
        "date_of_birth", "gender", "address", "state_of_issue",
        "issue_date", "expiry_date", "licence_class",
        "blood_group", "height", "photograph", "signature",
        "next_of_kin_phone", "first_issue_date",
    ],
    "VOTERS_CARD": [
        "surname", "firstname", "middle_name", "vin",
        "date_of_birth", "gender", "state", "lga",
        "registration_area", "polling_unit", "photograph",
    ],
    "BVN_CARD": [
        "bvn", "full_name", "date_of_birth", "phone_number",
        "photograph", "gender", "enrolment_bank",
    ],
    "RESIDENCE_PERMIT": [
        "permit_number", "name", "nationality",
        "issue_date", "expiry_date", "permit_type",
        "photograph", "passport_number",
    ],
    "ECOWAS_CARD": [
        "card_number", "country", "surname", "names",
        "date_of_birth", "expiry_date", "issue_date",
        "photograph", "signature",
    ],
    "BIRTH_CERTIFICATE": [
        "certificate_number", "child_name", "date_of_birth", "gender",
        "place_of_birth", "father_name", "mother_name",
        "registration_date", "registry", "registrar",
    ],
    "CAC_CERTIFICATE": [
        "company_name", "rc_number", "company_type",
        "registration_date", "status", "registered_address", "issuing_authority",
    ],
    "CAC_STATUS_REPORT": [
        "rc_number", "company_name", "status", "nature_of_business",
        "address", "directors", "shareholders", "secretary",
    ],
    "CAC_FORM_CO7": [
        "director_name", "nin", "nationality", "address",
        "appointment_date", "occupation", "shares",
    ],
    "CAC_FORM_1_1": [
        "company_name", "rc_number", "nature_of_business",
        "registered_office", "business_email", "phone",
        "director_details", "share_capital", "shareholders",
    ],
    "TIN_CERTIFICATE": [
        "tin", "taxpayer_name", "business_name",
        "registration_date", "office", "status",
    ],
    "UTILITY_BILL": [
        "customer_name", "address", "account_number", "meter_number",
        "provider", "issue_date", "bill_period", "amount",
    ],
    "BANK_STATEMENT": [
        "account_name", "account_number", "bank", "statement_period",
        "opening_balance", "closing_balance", "transactions",
    ],
    "EMPLOYEE_ID": [
        "employer", "employee_number", "name", "department",
        "issue_date", "expiry_date", "photograph",
    ],
    "STUDENT_ID": [
        "institution", "matric_number", "student_name", "faculty",
        "programme", "issue_date", "expiry_date", "photograph",
    ],
}

HIGH_CONFIDENCE_FIELDS = {
    "nin", "bvn", "tin", "passport_number", "licence_number",
    "rc_number", "vin", "certificate_number", "permit_number",
    "card_number", "matric_number", "employee_number",
    "account_number", "meter_number", "surname", "firstname",
}

MEDIUM_CONFIDENCE_FIELDS = {
    "date_of_birth", "expiry_date", "issue_date", "registration_date",
    "appointment_date", "gender", "middle_name", "given_names",
    "full_name", "student_name", "child_name", "customer_name",
    "taxpayer_name", "business_name", "director_name",
    "company_name", "nationality", "licence_class", "passport_type",
    "permit_type", "company_type", "nature_of_business",
    "status", "state", "lga", "registration_area", "polling_unit",
    "state_of_origin", "state_of_issue", "country", "country_code",
    "issuing_authority", "authority", "registry", "registrar",
    "provider", "bank", "employer", "institution", "faculty",
    "programme", "department", "occupation",
    "qr_code_present", "barcode_data", "qr_data",
    "photograph", "signature",
    "mrz_line1", "mrz_line2",
}

LOW_CONFIDENCE_FIELDS = {
    "address", "registered_address", "registered_office", "place_of_birth",
    "father_name", "mother_name", "phone", "phone_number",
    "business_email", "email", "account_name",
    "directors", "shareholders", "secretary", "director_details",
    "share_capital", "shares", "blood_group", "height",
    "statement_period", "opening_balance", "closing_balance",
    "transactions", "amount", "bill_period", "office",
    "tracking_id", "personal_number",
    "previous_passport", "nok_name", "nok_phone", "next_of_kin_phone",
    "first_issue_date",
}


def extract_fields(image: np.ndarray, doc_type_hint: Optional[str] = None) -> dict:
    return llm_ocr.extract(image, doc_type_hint)


def distribute_confidence(fields: dict, ocr_confidence: float, doc_type: str) -> dict[str, ExtractedField]:
    result = {}
    expected = EXPECTED_FIELDS.get(doc_type, [])

    for field_name in expected:
        value = fields.get(field_name)
        if not value:
            continue

        if field_name in HIGH_CONFIDENCE_FIELDS:
            conf = min(ocr_confidence + 0.05, 0.99)
        elif field_name in MEDIUM_CONFIDENCE_FIELDS:
            conf = min(ocr_confidence * 0.95, 0.95)
        else:
            conf = min(ocr_confidence * 0.80, 0.85)

        result[field_name] = ExtractedField(value=str(value).strip(), confidence=round(conf, 3))

    for field_name, value in fields.items():
        skip_suffixes = ("_confidence",)
        skip_fields = ("document_type", "confidence", "raw_text")
        if (
            field_name not in result
            and not field_name.endswith(skip_suffixes)
            and field_name not in skip_fields
        ):
            result[field_name] = ExtractedField(
                value=str(value).strip(),
                confidence=round(ocr_confidence * 0.7, 3),
            )

    return result
