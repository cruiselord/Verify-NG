import base64
import logging
import re
from typing import Optional

import cv2
import numpy as np
from openai import OpenAI

from api.config import settings


_client: Optional[OpenAI] = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(base_url=settings.lm_studio_url, api_key="not-needed")
    return _client


def _image_to_data_url(image: np.ndarray) -> str:
    _, buffer = cv2.imencode(".jpg", image)
    b64 = base64.b64encode(buffer.tobytes()).decode("utf-8")
    return f"data:image/jpeg;base64,{b64}"


def _strip_html(text: str) -> str:
    text = re.sub(r'<[^>]+>', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


FIELD_PATTERNS: dict[str, list[tuple[str, str]]] = {
    "NIN_SLIP": [
        ("surname", r"(?:surname|last\s*name|sur)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:first\s*name|firstname|middle|NIN|Date|Gender|Address|Tracking))"),
        ("firstname", r"(?:first\s*name|firstname|given\s*name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:middle\s*name|middlename|surname|NIN|Date|Gender|Address|Tracking))"),
        ("middle_name", r"(?:middle\s*name|middlename)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Gender|NIN|Date|Address|Tracking|$))"),
        ("nin", r"(?:NIN|National\s*ID\s*(?:No|Number)?)\s*[:.\-]?\s*(\d{11})"),
        ("date_of_birth", r"(?:DOB|Date\s*of\s*Birth|Birth\s*Date)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("gender", r"(?:Gender|Sex)\s*[:.\-]?\s*(M(?:ale)?|F(?:emale)?)\b"),
        ("address", r"(?:Address|Resident(?:ial)?\s*Address)\s*[:.\-]?\s*(.+?)(?:\n|$|(?:\s{2,})|</)"),
        ("issue_date", r"(?:Issue\s*Date|Date\s*of\s*Issue)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("expiry_date", r"(?:Expiry\s*Date|Expiration\s*Date|Valid\s*Until)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("tracking_id", r"(?:Tracking\s*ID)\s*[:.\-]?\s*([A-Za-z0-9]+)"),
        ("nationality", r"(?:Nationality)\s*[:.\-]?\s*([A-Za-z]+)"),
        ("state_of_origin", r"(?:State\s*of\s*Origin|State)\s*[:.\-]?\s*([A-Za-z\s]+?)(?:\n|$|</)"),
    ],
    "INTERNATIONAL_PASSPORT": [
        ("surname", r"(?:Surname|Last\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Given|First|Passport|Nationality|Date))"),
        ("given_names", r"(?:Given\s*Names|First\s*Name|Firstname)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Surname|Passport|Nationality|Date))"),
        ("passport_number", r"(?:Passport\s*(?:No|Number))\s*[:.\-]?\s*([A-Z]\d{8})"),
        ("nationality", r"(?:Nationality)\s*[:.\-]?\s*([A-Za-z]+)"),
        ("date_of_birth", r"(?:DOB|Date\s*of\s*Birth|Birth)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("gender", r"(?:Gender|Sex)\s*[:.\-]?\s*(M(?:ale)?|F(?:emale)?)\b"),
        ("place_of_birth", r"(?:Place\s*of\s*Birth|POB|Lieu\s*de\s*Naissance)\s*[:\-]?\s*.?\s*([A-Za-z]+?)(?:\s+(?:Date|Issue|Expiry|Previous|NIN))"),
        ("issue_date", r"Date of Issue\s*/.*?\s(\d{2}\s+[A-Z]{3}\s*/\s*[A-Z]{3}\s+\d{2,4})"),
        ("expiry_date", r"Date of Expiry\s*/.*?\s(\d{2}\s+[A-Z]{3}\s*/\s*[A-Z]{3}\s+\d{2,4})"),
        ("previous_passport", r"(?:Previous\s*Passport|Passeport\s*Pr[ée]c[ée]dent)\s*[:.\-]?\s*([A-Z0-9]+)"),
        ("nin", r"(?:\bNIN\b)\s*[:.\-]?\s*(\d{11})"),
    ],
    "DRIVERS_LICENCE": [
        ("licence_number", r"(?:L/NO|Licen[cs]e\s*(?:No|Number)|DL\s*(?:No|Number)?)\s*[:.\-]?\s*([A-Z0-9-]+)"),
        ("date_of_birth", r"(?:DOB|D\s*of\s*B|Date\s*of\s*Birth)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("expiry_date", r"(?:EXP|Expir(?:y|ation)\s*Date|Valid\s*Until)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("issue_date", r"(?:TEMPORARY\s*ISS|Issue\s*Date|Date\s*of\s*Issue)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("first_issue_date", r"(?:DATE\s*OF\s*1ST\s*ISS|DATE\s*OF\s*1st\s*ISS|First\s*Issue\s*Date)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("gender", r"(?:SEX|Gender|Sex)\s*[:.\-]?\s*(M(?:ale)?|F(?:emale)?)"),
        ("height", r"(?:HT|Height|Ht)\s*[:.\-]?\s*([\d.]+\s*M)"),
        ("blood_group", r"(?:BG|Blood\s*Group)\s*[:.\-]?\s*([A-Z][A-Z0-9+-]+)"),
        ("licence_class", r"(?:CLASS|Class|Licen[cs]e\s*Class)\s*[:.\-]?\s*([A-Za-z0-9])"),

        ("next_of_kin_phone", r"(?:N\s*of\s*K|Next\s*of\s*Kin|Phone|Mobile|Tel)\s*[:.\-]?\s*(\+?\d{10,15})"),
        ("address", r"(?:Address)\s*[:.\-]?\s*(.+?)(?:\n|$|</)"),
    ],
    "VOTERS_CARD": [
        ("surname", r"(?:Surname|Last\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:First|Given|VIN|Date|Gender))"),
        ("firstname", r"(?:First\s*Name|Firstname|Given\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Surname|VIN|Date|Gender))"),
        ("middle_name", r"(?:Middle\s*Name|Middlename|Other\s*Names)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:VIN|Date|Gender|State))"),
        ("vin", r"(?:VIN|Voter\s*(?:ID|Identification|Number)|Voter[’']s\s*(?:ID|Card\s*No))\s*[:.\-]?\s*([A-Z0-9]{19})"),
        ("date_of_birth", r"(?:DOB|Date\s*of\s*Birth)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("gender", r"(?:Gender|Sex)\s*[:.\-]?\s*(M(?:ale)?|F(?:emale)?)\b"),
        ("state", r"(?:State)\s*[:.\-]?\s*([A-Za-z\s]+?)(?:\s+(?:LGA|Registra|Polling|Date))"),
        ("lga", r"(?:LGA|Local\s*Govt|Local\s*Government)\s*[:.\-]?\s*([A-Za-z\s]+?)(?:\s+(?:Registra|Polling|Date))"),
        ("registration_area", r"(?:Registration\s*Area|Ward)\s*[:.\-]?\s*(.+?)(?:\n|$|</|\s+(?:Polling|Date))"),
        ("polling_unit", r"(?:Polling\s*Unit)\s*[:.\-]?\s*(.+?)(?:\n|$|</)"),
        ("issue_date", r"(?:Issue\s*Date|Date\s*of\s*Issue)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
    ],
    "BVN_CARD": [
        ("full_name", r"(?:Name|Full\s*Name|Account\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:BVN|Bank|Date|Phone))"),
        ("bvn", r"(?:BVN|Bank\s*Verification\s*Number)\s*[:.\-]?\s*(\d{10,11})"),
        ("date_of_birth", r"(?:DOB|Date\s*of\s*Birth)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("gender", r"(?:Gender|Sex)\s*[:.\-]?\s*(M(?:ale)?|F(?:emale)?)\b"),
        ("phone_number", r"(?:Phone|Mobile|Tel)\s*[:.\-]?\s*(\+?\d{10,15})"),
        ("enrolment_bank", r"(?:Bank|Enrolment\s*(?:Bank|Branch))\s*[:.\-]?\s*([A-Za-z\s]+?)(?:\n|$|</)"),
    ],
    "CAC_CERTIFICATE": [
        ("company_name", r"(?:Company\s*Name|Name\s*of\s*Company|Corporate\s*Name)\s*[:.\-]?\s*(.+?)(?:\n|$|(?:\s{2,})|</)"),
        ("rc_number", r"(?:RC\s*(?:No|Number)?|Registration\s*(?:No|Number)?)\s*[:.\-]?\s*(RC\s*\d+)"),
        ("registration_date", r"(?:Registration\s*Date|Date\s*of\s*Registration|Incorporation\s*Date)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("registered_address", r"(?:Registered\s*Address|Address)\s*[:.\-]?\s*(.+?)(?:\n|$|(?:\s{2,})|</)"),
        ("company_type", r"(?:Company\s*Type|Type\s*of\s*Company)\s*[:.\-]?\s*(.+?)(?:\n|$|(?:\s{2,})|</)"),
        ("status", r"(?:Status)\s*[:.\-]?\s*(.+?)(?:\n|$|</)"),
        ("issuing_authority", r"(?:Issuing\s*Authority|Authority|Registrar)\s*[:.\-]?\s*(.+?)(?:\n|$|</)"),
    ],
    "RESIDENCE_PERMIT": [
        ("permit_number", r"(?:Permit\s*(?:No|Number)|Reference\s*(?:No|Number)?)\s*[:.\-]?\s*([A-Z0-9-]+)"),
        ("name", r"(?:Name|Surname|Full\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Nationality|Permit|Date|Passport))"),
        ("nationality", r"(?:Nationality)\s*[:.\-]?\s*([A-Za-z]+)"),
        ("passport_number", r"(?:Passport\s*(?:No|Number))\s*[:.\-]?\s*([A-Z]\d{8})"),
        ("issue_date", r"(?:Issue\s*Date|Date\s*of\s*Issue)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("expiry_date", r"(?:Expiry\s*Date|Valid\s*Until|Date\s*d['']Expiration)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("permit_type", r"(?:Permit\s*Type|Type)\s*[:.\-]?\s*(.+?)(?:\n|$|</)"),
    ],
    "ECOWAS_CARD": [
        ("card_number", r"(?:Card\s*(?:No|Number)|ID\s*(?:No|Number))\s*[:.\-]?\s*([A-Z0-9-]+)"),
        ("surname", r"(?:Surname|Last\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:First|Given|Names|Date))"),
        ("names", r"(?:Names|Given\s*Names|First\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Surname|Date|Expiry))"),
        ("date_of_birth", r"(?:DOB|Date\s*of\s*Birth)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("expiry_date", r"(?:Expiry\s*Date|Valid\s*Until)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("issue_date", r"(?:Issue\s*Date|Date\s*of\s*Issue)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("country", r"(?:Country|Nationality)\s*[:.\-]?\s*([A-Za-z]+)"),
    ],
    "BIRTH_CERTIFICATE": [
        ("certificate_number", r"(?:Certificate\s*(?:No|Number))\s*[:.\-]?\s*([A-Z0-9-]+)"),
        ("child_name", r"(?:Child[''']?s?\s*Name|Name\s*of\s*Child|Full\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Date|Born|Sex|Place|Father))"),
        ("date_of_birth", r"(?:Date\s*of\s*Birth|Born|DOB)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("gender", r"(?:Sex|Gender)\s*[:.\-]?\s*(M(?:ale)?|F(?:emale)?)\b"),
        ("place_of_birth", r"(?:Place\s*of\s*Birth|Born\s*at)\s*[:.\-]?\s*(.+?)(?:\n|$|</)"),
        ("father_name", r"(?:Father[''']?s?\s*Name|Father)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Mother|Registration|Registrar))"),
        ("mother_name", r"(?:Mother[''']?s?\s*Name|Mother)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Registration|Registrar|Date))"),
        ("registration_date", r"(?:Registration\s*Date|Date\s*of\s*Registration|Registered)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
    ],
    "TIN_CERTIFICATE": [
        ("tin", r"(?:TIN|Tax\s*ID|Tax\s*Identification\s*Number)\s*[:.\-]?\s*(\d{8,15})"),
        ("taxpayer_name", r"(?:Taxpayer[''']?s?\s*Name|Taxpayer|Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:TIN|Business|Registration|Address|Status))"),
        ("business_name", r"(?:Business\s*Name|Company\s*Name|Trade\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Registration|Address|Status))"),
        ("registration_date", r"(?:Registration\s*Date|Date\s*of\s*Registration|Issue\s*Date)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("status", r"(?:Status)\s*[:.\-]?\s*(.+?)(?:\n|$|</)"),
    ],
    "EMPLOYEE_ID": [
        ("employer", r"(?:Employer|Company|Organization)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Employee|Staff|Name|Department))"),
        ("employee_number", r"(?:Employee\s*(?:No|Number|ID)|Staff\s*(?:ID|Number))\s*[:.\-]?\s*([A-Z0-9-]+)"),
        ("name", r"(?:Name|Employee\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Department|Employee|Date))"),
        ("department", r"(?:Department|Dept)\s*[:.\-]?\s*([A-Za-z\s]+?)(?:\n|$|</)"),
        ("issue_date", r"(?:Issue\s*Date|Date\s*of\s*Issue)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("expiry_date", r"(?:Expiry\s*Date|Valid\s*Until)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
    ],
    "STUDENT_ID": [
        ("institution", r"(?:Institution|School|University|College|Polytechnic)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Student|Matric|Name|Faculty))"),
        ("matric_number", r"(?:Matric\s*(?:No|Number|ID)|Registration\s*(?:No|Number)|Reg\s*(?:No|Number))\s*[:.\-]?\s*([A-Z0-9-/]+)"),
        ("student_name", r"(?:Student\s*Name|Name|Full\s*Name)\s*[:.\-]?\s*([A-Za-z\s'-]+?)(?:\s+(?:Faculty|Programme|Matric|Department))"),
        ("faculty", r"(?:Faculty)\s*[:.\-]?\s*([A-Za-z\s]+?)(?:\s+(?:Programme|Department|Student|Date))"),
        ("programme", r"(?:Programme|Program|Course|Dept)\s*[:.\-]?\s*([A-Za-z\s]+?)(?:\n|$|</|\s+(?:Issue|Expiry))"),
        ("issue_date", r"(?:Issue\s*Date|Date\s*of\s*Issue)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
        ("expiry_date", r"(?:Expiry\s*Date|Valid\s*Until)\s*[:.\-]?\s*(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"),
    ],
    "UTILITY_BILL": [],
    "BANK_STATEMENT": [],
    "CAC_STATUS_REPORT": [],
    "CAC_FORM_CO7": [],
    "CAC_FORM_1_1": [],
}

DOCUMENT_TYPE_PATTERNS = [
    ("NIN_SLIP", r"(?:NIN|National\s*ID(?:entity)?\s*(?:Number|Slip)|NIMC)"),
    ("INTERNATIONAL_PASSPORT", r"(?:Passport|International\s*Passport|Nigerian\s*Passport|MRZ|P<[A-Z]{3})"),
    ("DRIVERS_LICENCE", r"(?:Driver[’']s?\s*Licen[cs]e|Driving\s*Licen[cs]e|FRSC)"),
    ("VOTERS_CARD", r"(?:Voter[’']s?\s*Card|PVC|INEC|Permanent\s*Voter)"),
    ("BVN_CARD", r"(?:BVN|Bank\s*Verification\s*Number)"),
    ("CAC_CERTIFICATE", r"(?:CAC|Certificate\s*of\s*Incorporation|RC\s*\d+)"),
    ("CAC_STATUS_REPORT", r"(?:CAC\s*Status|Status\s*Report|Company\s*Status)"),
    ("CAC_FORM_CO7", r"(?:Form\s*CO7|CO7|Directors?\s*Form)"),
    ("CAC_FORM_1_1", r"(?:CAC\s*1\.1|Form\s*1\.1|Incorporation\s*Form)"),
    ("TIN_CERTIFICATE", r"(?:TIN|Tax\s*Identification\s*Number|FIRS)"),
    ("RESIDENCE_PERMIT", r"(?:Residence\s*Permit|Carte\s*de\s*R[eé]sident|Permanent\s*Residence)"),
    ("ECOWAS_CARD", r"(?:ECOWAS|Biometric\s*ID\s*Card|Carte\s*ECOWAS)"),
    ("BIRTH_CERTIFICATE", r"(?:Birth\s*Certificate|Certificate\s*of\s*Birth|Born\s*Live)"),
    ("UTILITY_BILL", r"(?:Utility\s*Bill|Electricity\s*Bill|Water\s*Bill|IKEDC|Eko\s*Disco|PHCN)"),
    ("BANK_STATEMENT", r"(?:Bank\s*Statement|Account\s*Statement|Statement\s*of\s*Account)"),
    ("EMPLOYEE_ID", r"(?:Employee\s*ID|Staff\s*Card|Work\s*ID|Employer\s*)"),
    ("STUDENT_ID", r"(?:Student\s*ID|Matric\s*(?:Card|Number)|School\s*ID)"),
]

HINT_TO_DOC_TYPE = {
    "NIN": "NIN_SLIP",
    "DL": "DRIVERS_LICENCE",
    "DRIVERS_LICENCE": "DRIVERS_LICENCE",
    "PASSPORT": "INTERNATIONAL_PASSPORT",
    "INTERNATIONAL_PASSPORT": "INTERNATIONAL_PASSPORT",
    "VOTERS_CARD": "VOTERS_CARD",
    "PVC": "VOTERS_CARD",
    "BVN_CARD": "BVN_CARD",
    "BVN": "BVN_CARD",
    "CAC_CERTIFICATE": "CAC_CERTIFICATE",
    "CAC_CO7": "CAC_FORM_CO7",
    "CAC_1_1": "CAC_FORM_1_1",
    "CAC_STATUS": "CAC_STATUS_REPORT",
    "TIN": "TIN_CERTIFICATE",
    "RESIDENCE_PERMIT": "RESIDENCE_PERMIT",
    "ECOWAS_CARD": "ECOWAS_CARD",
    "BIRTH_CERTIFICATE": "BIRTH_CERTIFICATE",
    "UTILITY_BILL": "UTILITY_BILL",
    "BANK_STATEMENT": "BANK_STATEMENT",
    "EMPLOYEE_ID": "EMPLOYEE_ID",
    "STUDENT_ID": "STUDENT_ID",
}


def _detect_document_type(text: str) -> str:
    for doc_type, pattern in DOCUMENT_TYPE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return doc_type
    return "UNKNOWN"


MONTH_MAP = {
    'JAN': '01', 'FEB': '02', 'MAR': '03', 'APR': '04', 'MAY': '05', 'JUN': '06',
    'JUL': '07', 'AUG': '08', 'SEP': '09', 'OCT': '10', 'NOV': '11', 'DEC': '12',
}

_MONTH_FR = {
    'JANV': '01', 'FEV': '02', 'MARS': '03', 'AVR': '04', 'MAI': '05', 'JUIN': '06',
    'JUIL': '07', 'AOU': '08', 'SEPT': '09', 'OCT': '10', 'NOV': '11', 'DEC': '12',
    'JANVIER': '01', 'FEVRIER': '02', 'AVRIL': '04',
    'JUILLET': '07', 'AOUT': '08', 'SEPTEMBRE': '09',
    'OCTOBRE': '10', 'NOVEMBRE': '11', 'DECEMBRE': '12',
}


def _normalize_bilingual_date(value: str) -> str:
    """Convert '09 MAY / MAI 22' or '04 JUL / JUIL 94' to '09/05/2022'."""
    parts = value.split(' / ')
    if len(parts) < 2:
        return value.strip()

    first = parts[0].strip()
    second = parts[1].strip()
    m_en = re.search(r'(\d{1,2})\s+([A-Za-z]{3,})', first)
    m_yr = re.search(r'([A-Za-z]{3,})\s+(\d{2,4})', second)

    if m_en and m_yr:
        dd = m_en.group(1).zfill(2)
        mm = MONTH_MAP.get(m_en.group(2).upper()[:3])
        yr_raw = m_yr.group(2)
        yr = '20' + yr_raw if len(yr_raw) == 2 and int(yr_raw) < 50 else ('19' + yr_raw if len(yr_raw) == 2 else yr_raw)
        if mm:
            return f'{dd}/{mm}/{yr}'

    # Last resort: try first part only
    m = re.match(r'(\d{1,2})\s+([A-Za-z]{3,})', first)
    if m:
        mm = MONTH_MAP.get(m.group(2).upper()[:3])
        if mm:
            return f'{m.group(1).zfill(2)}/{mm}/'
    return value


_BILINGUAL_LABEL_MAP: dict[str, list[tuple[str, str]]] = {
    "INTERNATIONAL_PASSPORT": [
        ("Surname", "surname"),
        ("Given Names", "given_names"),
        ("Passport No", "passport_number"),
        ("Type", "passport_type"),
        ("Country Code", "country_code"),
        ("Nationality", "nationality"),
        ("Date of Birth", "date_of_birth"),
        ("Sex", "gender"),
        ("Place of Birth", "place_of_birth"),
        ("Date of Issue", "issue_date"),
        ("Date of Expiry", "expiry_date"),
        ("Previous Passport", "previous_passport"),
        ("NIN", "nin"),
        ("Authority", "authority"),
        ("Holder's Signature", None),
        ("FEDERAL REPUBLIC OF NIGERIA", None),
    ],
}


def _parse_bilingual_text(text: str, doc_type: str) -> dict:
    """Parse 'English Label / French Label\\nValue' format common in LM Studio output."""
    pairs = _BILINGUAL_LABEL_MAP.get(doc_type, [])
    label_map = {eng: field for eng, field in pairs if field is not None}
    if not label_map:
        return {}

    lines = text.split('\n')
    fields = {}
    i = 0

    while i < len(lines):
        line = lines[i].strip()
        i += 1

        if not line or line.startswith('<'):
            continue

        detected_field = None
        for eng_label, field_name in label_map.items():
            if line.lower().startswith(eng_label.lower()):
                rest = line[len(eng_label):].strip()
                acceptable = (not rest or
                              rest.startswith('/') or
                              rest.startswith('-') or
                              rest.startswith(':') or
                              (len(rest) > 0 and rest.lstrip('.').lstrip().startswith('/')))
                if acceptable:
                    detected_field = field_name
                    break

        if not detected_field:
            for eng_label, field_name in label_map.items():
                if line.lower().strip().rstrip('.') == eng_label.lower():
                    detected_field = field_name
                    break

        if not detected_field:
            continue

        value_parts = []
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith('<'):
                i += 1
                continue

            # Skip MRZ lines (all-caps/digits/<, 20+ chars)
            if len(nxt) >= 20 and all(c.isupper() or c.isdigit() or c == '<' or c == ' ' for c in nxt):
                i += 1
                continue

            is_next_label = False
            all_bounds = list(label_map.keys())
            all_bounds.extend(eng for eng, _ in _BILINGUAL_LABEL_MAP.get(doc_type, []) if eng not in label_map)
            for eng_label in all_bounds:
                if nxt.lower().startswith(eng_label.lower()):
                    rest = nxt[len(eng_label):].strip()
                    if not rest or rest.startswith('/') or rest.startswith('-') or rest.startswith(':') or (len(rest) > 0 and rest.lstrip('.').lstrip().startswith('/')):
                        is_next_label = True
                        break

            if is_next_label:
                break

            value_parts.append(nxt)
            i += 1

        if value_parts:
            value = ' '.join(value_parts)
            if detected_field in ('date_of_birth', 'issue_date', 'expiry_date'):
                value = _normalize_bilingual_date(value)
            fields[detected_field] = value

    return fields


NEXT_FIELD_BOUNDARY = re.compile(
    r'\b(?:Surname|First\s*Name|Firstname|Middle\s*Name|Middlename|'
    r'NIN|Date\s*of\s*Birth|DOB|Gender|Address|Issue\s*Date|Expir\w+\s*Date|'
    r'Tracking\s*ID|Note|helpdesk|www\.)\b',
    re.IGNORECASE,
)


def _truncate_at_next_field(text: str, start_pos: int) -> str:
    remainder = text[start_pos:]
    boundary = NEXT_FIELD_BOUNDARY.search(remainder)
    if boundary and boundary.start() > 0:
        return remainder[:boundary.start()].strip()
    return remainder.strip()


def _parse_mrz(text: str) -> dict:
    """Parse ICAO 9303 MRZ lines embedded anywhere in text."""
    flat = text.replace(' ', '').replace('\n', '').replace('\r', '')
    mrz_block = re.search(r'[A-Z0-9<]{44,}', flat)
    if not mrz_block:
        return {}
    block = mrz_block.group()

    p_idx = block.find('P<')
    if p_idx == -1:
        return {}
    block = block[p_idx:]

    # Line 1 ends at the last < before alphanumeric line 2 starts
    line1_end = block.rfind('<', 5, 50) + 1
    if line1_end < 20:
        return {}
    line1 = block[:line1_end]
    line2 = block[line1_end:]
    if len(line2) < 30:
        return {}

    fields = {}

    issuer = line1[2:5]
    name_part = line1[5:].rstrip('<')
    names = name_part.split('<<')
    fields['surname'] = names[0].replace('<', ' ').strip()
    if len(names) > 1:
        fields['given_names'] = names[1].replace('<', ' ').strip()
    fields['nationality'] = issuer

    line2_clean = line2.rstrip('<')

    pass_num = line2_clean[:9].replace('<', '')
    if pass_num:
        fields['passport_number'] = pass_num

    idx = 10 if line2_clean[9:10].isdigit() else 9  # skip check digit if present
    dob_raw = line2_clean[idx+3:idx+9]
    if len(dob_raw) == 6 and dob_raw.isdigit():
        yy = int(dob_raw[:2])
        mm = dob_raw[2:4]
        dd = dob_raw[4:6]
        century = '19' if yy > 20 else '20'  # adults born before 2020s
        fields['date_of_birth'] = f"{dd}/{mm}/{century}{dob_raw[:2]}"

    sex_pos = idx + 10
    if len(line2_clean) > sex_pos:
        sex = line2_clean[sex_pos]
        if sex in ('M', 'F'):
            fields['gender'] = sex

    exp_raw = line2_clean[idx+11:idx+17]
    if len(exp_raw) == 6 and exp_raw.isdigit():
        yy = int(exp_raw[:2])
        mm = exp_raw[2:4]
        dd = exp_raw[4:6]
        century = '20'  # passport expiries are always 2000+
        fields['expiry_date'] = f"{dd}/{mm}/{century}{exp_raw[:2]}"

    optional_tag = re.search(r'[A-Z0-9]{8,}', line2_clean[idx+18:])
    if optional_tag:
        fields['personal_number'] = optional_tag.group()

    return fields


def _parse_dl_name(text: str) -> dict:
    """Parse Nigerian Driver's Licence name format: SURNAME, FIRSTNAME MIDDLENAME"""
    lines = text.split('\n')
    for line in lines:
        line = line.strip()
        # Skip img tags, empty lines, header lines
        if not line or line.startswith('<') or 'FEDERAL' in line or 'DRIVERS' in line:
            continue
        m = re.match(r'^([A-Z]+), ([A-Z]+(?: [A-Z]+)+)$', line)
        if m:
            return {"surname": m.group(1), "firstname": m.group(2)}
    return {}


def _parse_dl_address(text: str) -> str:
    """Collect address lines after the name line in DL format."""
    lines = text.split('\n')
    name_found = False
    address_parts = []
    end_markers = {'SEX', 'BG', 'END P', 'N of K', 'DATE OF 1st ISS', 'DATE OF 1ST ISS',
                   "HOLDER'S", 'AUTHORISED', '<img'}

    for line in lines:
        line = line.strip()
        if not line or line.startswith('<'):
            continue

        if not name_found:
            if re.match(r'^[A-Z]+, [A-Z]+(?: [A-Z]+)+$', line):
                name_found = True
            continue

        marker_found = any(line.startswith(m) for m in end_markers)
        if marker_found:
            break

        address_parts.append(line)

    return ' '.join(address_parts) if address_parts else ''


def _parse_fields(text: str, doc_type: str) -> dict:
    # 1) Try bilingual label parser first (handles "English / French\nValue" format)
    fields = _parse_bilingual_text(text, doc_type)

    # 2) Fall back to regex patterns for fields the bilingual parser missed
    clean_text = _strip_html(text)
    raw_text = text

    for use_raw in [False, True]:
        source = raw_text if use_raw else clean_text
        patterns = FIELD_PATTERNS.get(doc_type, [])

        for field_name, pattern in patterns:
            if field_name in fields:
                continue

            match = re.search(pattern, source, re.IGNORECASE | re.DOTALL)
            if match:
                value = match.group(1).strip()
                if value:
                    if use_raw:
                        value = _strip_html(value).strip()
                    if not value:
                        continue

                    if field_name == "address":
                        value = _truncate_at_next_field(clean_text, match.start(1))
                        if not value:
                            continue

                    fields[field_name] = value

    # 3) DL-specific: parse "SURNAME, FIRSTNAME MIDDLENAME" name format
    if doc_type == "DRIVERS_LICENCE" and "surname" not in fields:
        dl_name = _parse_dl_name(text)
        if dl_name:
            fields.update(dl_name)

    # 4) DL-specific: grab address lines (everything after name until next field marker)
    if doc_type == "DRIVERS_LICENCE" and "address" not in fields:
        dl_addr = _parse_dl_address(text)
        if dl_addr:
            fields["address"] = dl_addr

    # 5) DL-specific: extract state of issue (word before STATE on its own line)
    if doc_type == "DRIVERS_LICENCE" and "state_of_issue" not in fields:
        m = re.search(r'^([A-Z]+(?:\s+[A-Z]+)?)\s+STATE\s*$', text, re.MULTILINE)
        if m:
            fields["state_of_issue"] = m.group(1)

    # Clean up place_of_birth: strip single-letter gender prefix like "F " or "M "
    if "place_of_birth" in fields:
        trimmed = fields["place_of_birth"].strip()
        if len(trimmed) > 1 and trimmed[0] in ('F', 'M') and trimmed[1] in (' ', '\n', '\t'):
            trimmed = trimmed[2:].strip()
            if trimmed:
                fields["place_of_birth"] = trimmed

    return fields


def _estimate_confidence(fields: dict, doc_type: str) -> float:
    if not fields:
        return 0.0
    expected = len(FIELD_PATTERNS.get(doc_type, []))
    if expected == 0:
        return 0.5
    found = len(fields)
    ratio = found / expected
    if ratio >= 0.6:
        return 0.85 + (ratio - 0.6) * 0.25
    elif ratio >= 0.3:
        return 0.65 + (ratio - 0.3) * 0.67
    else:
        return max(0.3, ratio)


logger = logging.getLogger(__name__)


def extract(image: np.ndarray, doc_type_hint: Optional[str] = None) -> dict:
    client = get_client()
    data_url = _image_to_data_url(image)

    try:
        response = client.chat.completions.create(
            model=settings.lm_studio_model,
            messages=[
                {"role": "system", "content": "Extract and return ALL visible text from this identity document."},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Read and return ALL text visible in this document:"},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
            max_tokens=2048,
            temperature=0.1,
        )
        raw_text = response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"LM Studio inference failed: {e}")
        return {
            "document_type": "UNKNOWN",
            "fields": {},
            "confidence": 0.0,
            "raw_text": "",
        }

    logger.info(f"LM Studio raw output (first 500): {raw_text[:500]}")

    if doc_type_hint and doc_type_hint != "AUTO":
        detected_type = HINT_TO_DOC_TYPE.get(doc_type_hint, doc_type_hint)
    else:
        detected_type = _detect_document_type(raw_text)

    fields = _parse_fields(raw_text, detected_type)

    if detected_type == "INTERNATIONAL_PASSPORT":
        mrz_fields = _parse_mrz(raw_text)
        for k, v in mrz_fields.items():
            if k not in fields or k in ('date_of_birth', 'expiry_date', 'gender', 'surname', 'given_names'):
                fields[k] = v

    confidence = _estimate_confidence(fields, detected_type)

    return {
        "document_type": detected_type,
        "fields": fields,
        "confidence": confidence,
        "raw_text": raw_text,
        "raw_content": raw_text,
    }
