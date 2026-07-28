import re
from datetime import date, datetime
from typing import Optional

from api.models.schemas import ValidationResult, ValidationCheck


def is_valid_date(date_str: str) -> Optional[date]:
    formats = ["%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"]
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).date()
        except (ValueError, TypeError):
            continue
    return None


def age_from_dob(dob_str: str) -> Optional[int]:
    dob = is_valid_date(dob_str)
    if dob is None:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def is_expired(date_str: str) -> Optional[bool]:
    d = is_valid_date(date_str)
    if d is None:
        return None
    return d < date.today()


NIN_REGEX = re.compile(r'^\d{11}$')
PASSPORT_REGEX = re.compile(r'^[A-Z][0-9]{8}$')
DL_REGEX = re.compile(r'^[A-Z]{3}-[0-9]{5}[A-Z]{2}$')
VIN_REGEX = re.compile(r'^[A-Z0-9]{19}$')
BVN_REGEX = re.compile(r'^\d{10}$')
RC_REGEX = re.compile(r'^RC\s*\d+$', re.IGNORECASE)


def validate_nin(value: str) -> tuple[bool, Optional[str]]:
    if not NIN_REGEX.match(value):
        return False, "NIN must be exactly 11 digits"
    return True, None


def validate_passport_number(value: str) -> tuple[bool, Optional[str]]:
    if not PASSPORT_REGEX.match(value):
        return False, "Passport number must be format: A00000000"
    return True, None


def validate_licence_number(value: str) -> tuple[bool, Optional[str]]:
    if not DL_REGEX.match(value):
        return False, "Licence number must be format: ABC-12345AB"
    return True, None


def validate_dob(value: str) -> tuple[bool, Optional[str]]:
    age = age_from_dob(value)
    if age is None:
        return False, "Invalid date of birth format"
    if age < 18:
        return False, "Person must be at least 18 years old"
    return True, None


def validate_expiry(value: str) -> tuple[bool, Optional[str]]:
    expired = is_expired(value)
    if expired is None:
        return False, "Invalid expiry date format"
    if expired:
        return False, "Document has expired"
    return True, None


def validate_gender(value: str) -> tuple[bool, Optional[str]]:
    if value.upper() not in ["M", "F", "MALE", "FEMALE"]:
        return False, "Gender must be M or F"
    return True, None


def validate_vin(value: str) -> tuple[bool, Optional[str]]:
    if not VIN_REGEX.match(value):
        return False, "VIN must be exactly 19 alphanumeric characters"
    return True, None


def validate_bvn(value: str) -> tuple[bool, Optional[str]]:
    if not BVN_REGEX.match(value):
        return False, "BVN must be exactly 10 digits"
    return True, None


def validate_rc_number(value: str) -> tuple[bool, Optional[str]]:
    if not RC_REGEX.match(value):
        return False, "RC number must be format: RC123456"
    return True, None


VALIDATORS_BY_DOC_TYPE = {
    "NIN_SLIP": {
        "nin": validate_nin,
        "date_of_birth": validate_dob,
        "expiry_date": validate_expiry,
        "gender": validate_gender,
    },
    "INTERNATIONAL_PASSPORT": {
        "passport_number": validate_passport_number,
        "date_of_birth": validate_dob,
        "expiry_date": validate_expiry,
    },
    "DRIVERS_LICENCE": {
        "licence_number": validate_licence_number,
        "date_of_birth": validate_dob,
        "expiry_date": validate_expiry,
    },
    "VOTERS_CARD": {
        "vin": validate_vin,
        "date_of_birth": validate_dob,
        "gender": validate_gender,
    },
    "BVN_CARD": {
        "bvn": validate_bvn,
    },
    "CAC_CERTIFICATE": {
        "rc_number": validate_rc_number,
    },
}


def validate(extracted_fields: dict, document_type: str) -> ValidationResult:
    checks = {}
    warnings = []

    if document_type not in VALIDATORS_BY_DOC_TYPE:
        return ValidationResult(all_valid=True, checks={}, warnings=[])

    field_validators = VALIDATORS_BY_DOC_TYPE[document_type]

    for field_name, validator_fn in field_validators.items():
        field_data = extracted_fields.get(field_name, {})
        if isinstance(field_data, dict):
            value = field_data.get("value", "")
        else:
            value = str(field_data) if field_data else ""

        if not value:
            checks[field_name] = ValidationCheck(
                passed=False, detail=f"Field {field_name} is empty"
            )
            warnings.append(f"{field_name.upper()}_MISSING")
            continue

        passed, detail = validator_fn(value)
        checks[field_name] = ValidationCheck(passed=passed, detail=detail)

        if not passed:
            warning_code = field_name.upper() + "_INVALID"
            if "expired" in (detail or ""):
                warning_code = "DOCUMENT_EXPIRED"
            warnings.append(warning_code)

    all_valid = all(c.passed for c in checks.values())
    return ValidationResult(all_valid=all_valid, checks=checks, warnings=warnings)
