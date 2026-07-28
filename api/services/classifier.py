import re
from typing import Optional

from api.config import settings
from api.ml.llm_ocr import HINT_TO_DOC_TYPE


DOCUMENT_TYPE_PATTERNS = [
    ("NIN_SLIP", r"(?:NIN|National\s*ID(?:entity)?\s*(?:Number|Slip)|NIMC)"),
    ("INTERNATIONAL_PASSPORT", r"(?:Passport|International\s*Passport|Nigerian\s*Passport)"),
    ("DRIVERS_LICENCE", r"(?:Driver[’']s?\s*Licen[cs]e|Driving\s*Licen[cs]e|FRSC)"),
    ("VOTERS_CARD", r"(?:Voter[’']s?\s*Card|PVC|INEC|Permanent\s*Voter)"),
    ("BVN_CARD", r"(?:BVN|Bank\s*Verification\s*Number)"),
    ("CAC_CERTIFICATE", r"(?:CAC|Certificate\s*of\s*Incorporation|RC\s*\d+)"),
]


def classify_from_text(raw_text: str) -> str:
    for doc_type, pattern in DOCUMENT_TYPE_PATTERNS:
        if re.search(pattern, raw_text, re.IGNORECASE):
            return doc_type
    return "UNKNOWN"


def resolve_doc_type(
    raw_text: str,
    doc_type_hint: Optional[str] = None,
    ocr_confidence: float = 0.0,
) -> str:
    if doc_type_hint and doc_type_hint != "AUTO":
        resolved = HINT_TO_DOC_TYPE.get(doc_type_hint, doc_type_hint)
        return resolved

    detected = classify_from_text(raw_text)

    if detected == "UNKNOWN" and ocr_confidence < settings.min_classifier_confidence:
        return "UNKNOWN"

    return detected
