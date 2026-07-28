import cv2
import numpy as np
from typing import Optional

from api.config import settings
from api.models.schemas import FraudCheckResult


def check_laplacian_variance(image: np.ndarray, threshold: float = 80.0) -> bool:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    return lap_var < threshold


def check_edge_coherence(image: np.ndarray) -> bool:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    h, w = edges.shape
    roi = edges[int(h * 0.1):int(h * 0.9), int(w * 0.1):int(w * 0.9)]
    edge_density = np.sum(roi > 0) / roi.size
    return edge_density > 0.15


def check_photo_boundary(image: np.ndarray) -> bool:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    rect_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    dilated = cv2.dilate(gray, rect_kernel, iterations=1)
    edges = cv2.Canny(dilated, 30, 100)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    photo_like = 0
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if 500 < area < image.shape[0] * image.shape[1] * 0.3:
            x, y, w, h = cv2.boundingRect(cnt)
            aspect = w / h
            if 0.5 < aspect < 2.0:
                photo_like += 1
    return photo_like > 3


DOC_TYPE_EXPECTED_FIELDS = {
    "NIN_SLIP": ["surname", "firstname", "nin", "date_of_birth", "gender"],
    "INTERNATIONAL_PASSPORT": ["surname", "given_names", "passport_number", "date_of_birth"],
    "DRIVERS_LICENCE": ["surname", "firstname", "licence_number", "date_of_birth"],
}

HIGH_CONFIDENCE_FIELDS = {"nin", "passport_number", "licence_number", "surname", "firstname"}


def _check_missing_required_fields(fields: dict, doc_type: str) -> list[str]:
    expected = DOC_TYPE_EXPECTED_FIELDS.get(doc_type, [])
    required = [f for f in expected if f in HIGH_CONFIDENCE_FIELDS]
    return [f for f in required if f not in fields]


def run_fraud_checks(
    image: Optional[np.ndarray],
    fields: dict,
    doc_type: str,
    ocr_confidence: float,
) -> FraudCheckResult:
    if not settings.fraud_detection_enabled:
        return FraudCheckResult(
            status="AUTHENTIC",
            score=0.0,
            signals_detected=[],
            manual_review_recommended=False,
        )

    signals = []
    score = 0.0

    if ocr_confidence < 0.5:
        score += 0.3
        signals.append("LOW_OCR_CONFIDENCE")

    missing = _check_missing_required_fields(fields, doc_type)
    if missing:
        score += 0.2
        signals.append("MISSING_REQUIRED_FIELDS")

    if image is not None:
        if check_laplacian_variance(image):
            score += 0.15
            signals.append("BLURRY_IMAGE")

        if check_edge_coherence(image):
            score += 0.1
            signals.append("IRREGULAR_EDGES")

        if check_photo_boundary(image):
            score += 0.1
            signals.append("SUSPICIOUS_PHOTO_BOUNDARY")

    doc_type_map = {
        "NIN_SLIP": "nin",
        "INTERNATIONAL_PASSPORT": "passport_number",
        "DRIVERS_LICENCE": "licence_number",
    }
    id_field = doc_type_map.get(doc_type)
    if id_field and id_field in fields:
        score = max(0, score - 0.1)

    if score >= 0.6:
        status = "LIKELY_FORGED"
    elif score >= 0.3:
        status = "SUSPICIOUS"
    else:
        status = "AUTHENTIC"

    manual_review = score >= 0.3 or ocr_confidence < settings.low_field_confidence_threshold

    return FraudCheckResult(
        status=status,
        score=round(score, 3),
        signals_detected=signals,
        manual_review_recommended=manual_review,
    )
