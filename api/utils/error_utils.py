from fastapi import HTTPException


def error_response(code: str, message: str, http_status: int = 400) -> HTTPException:
    return HTTPException(
        status_code=http_status,
        detail={
            "error": {
                "code": code,
                "message": message,
                "http_status": http_status,
            }
        },
    )


ERROR_CODES = {
    "AUTH_KEY_INVALID": {"http_status": 401, "message": "API key not found or has been revoked."},
    "AUTH_KEY_EXPIRED": {"http_status": 401, "message": "API key has expired."},
    "RATE_LIMIT_EXCEEDED": {"http_status": 429, "message": "Too many requests. Please wait and retry."},
    "QUOTA_EXCEEDED": {"http_status": 402, "message": "Monthly verification quota reached."},
    "IMAGE_MISSING": {"http_status": 400, "message": "No image provided in request."},
    "IMAGE_FORMAT_UNSUPPORTED": {"http_status": 400, "message": "Unsupported format. Use JPEG, PNG, or PDF."},
    "IMAGE_TOO_LARGE": {"http_status": 400, "message": "Image exceeds 10MB limit."},
    "IMAGE_QUALITY_TOO_LOW": {"http_status": 400, "message": "Image resolution is insufficient."},
    "DOC_TYPE_UNCLEAR": {"http_status": 422, "message": "Cannot determine document type with sufficient confidence."},
    "DOC_TYPE_UNSUPPORTED": {"http_status": 422, "message": "Document type not supported."},
    "EXTRACTION_FAILED": {"http_status": 422, "message": "Field extraction failed."},
    "MULTIPLE_DOCS_DETECTED": {"http_status": 422, "message": "Image contains more than one document."},
    "MODEL_UNAVAILABLE": {"http_status": 503, "message": "ML model temporarily unavailable."},
    "INTERNAL_ERROR": {"http_status": 500, "message": "Unexpected server error."},
}


def raise_error(code: str, message: str = None, http_status: int = None):
    error_info = ERROR_CODES.get(code, ERROR_CODES["INTERNAL_ERROR"])
    raise HTTPException(
        status_code=http_status or error_info["http_status"],
        detail={
            "error": {
                "code": code,
                "message": message or error_info["message"],
                "http_status": http_status or error_info["http_status"],
            }
        },
    )
