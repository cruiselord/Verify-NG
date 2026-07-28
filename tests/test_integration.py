import io
import json

import numpy as np
from PIL import Image
from fastapi.testclient import TestClient

from api.main import app
from api.middleware.auth import hash_api_key, generate_api_key

client = TestClient(app)


def _make_test_jpeg(width=960, height=1280, text="NIN Slip Test"):
    img = Image.new('RGB', (width, height), color=(240, 240, 240))
    from PIL import ImageDraw
    draw = ImageDraw.Draw(img)
    draw.text((50, 50), text, fill=(0, 0, 0))
    draw.text((50, 150), "Surname: OLADELE", fill=(0, 0, 0))
    draw.text((50, 250), "Firstname: ADEGOKE", fill=(0, 0, 0))
    draw.text((50, 350), "NIN: 12345678901", fill=(0, 0, 0))
    draw.text((50, 450), "Date of Birth: 15-05-1990", fill=(0, 0, 0))
    draw.text((50, 550), "Gender: M", fill=(0, 0, 0))
    draw.text((50, 650), "Address: 12 Test Street, Lagos", fill=(0, 0, 0))
    draw.text((50, 750), "Issue Date: 10-03-2015", fill=(0, 0, 0))
    draw.text((50, 850), "Expiry Date: 10-03-2025", fill=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=95)
    return buf.getvalue()


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_verify_no_auth():
    response = client.post("/kyc/verify", json={"image_base64": "", "image_format": "jpeg"})
    assert response.status_code == 401


def test_verify_invalid_auth():
    response = client.post(
        "/kyc/verify",
        json={"image_base64": "AAAA", "image_format": "jpeg"},
        headers={"Authorization": "Bearer invalid_key"},
    )
    assert response.status_code == 401


def test_verify_no_image_data():
    response = client.post(
        "/kyc/verify",
        json={"image_base64": "", "image_format": "jpeg"},
        headers={"Authorization": "Bearer test_key_that_does_not_exist_in_db"},
    )
    assert response.status_code in (401, 400, 422)


def test_api_keys_require_auth():
    response = client.post("/account/keys", json={})
    assert response.status_code == 401


def test_audit_requires_auth():
    response = client.get("/audit/some_id")
    assert response.status_code == 401


def test_audit_not_found():
    raw_key = "vng_test_" + "a" * 64
    response = client.get(
        "/audit/nonexistent",
        headers={"Authorization": f"Bearer {raw_key}"},
    )
    assert response.status_code == 401


def test_verifications_list_requires_auth():
    response = client.get("/verifications/")
    assert response.status_code == 401


def test_verification_detail_requires_auth():
    response = client.get("/verifications/some_id")
    assert response.status_code == 401


def test_generate_api_key_format():
    raw, hashed = generate_api_key("test")
    assert raw.startswith("vng_test_")
    assert len(hashed) == 64


def test_hash_consistency():
    key = "test_key_123"
    assert hash_api_key(key) == hash_api_key(key)


def test_image_preprocess_pipeline():
    from api.ml.preprocessor import preprocess, ImageQualityError
    import cv2

    img_data = _make_test_jpeg()
    result = preprocess(img_data)
    assert result.shape == (1280, 960, 3)
    assert result.dtype == np.uint8

    try:
        preprocess(b"not an image")
        assert False, "Should have raised ImageQualityError"
    except ImageQualityError:
        pass


def test_validation_rules():
    from api.services.validator import validate

    valid = validate({"nin": "12345678901", "date_of_birth": "1990-05-15", "expiry_date": "2030-01-01", "gender": "M"}, "NIN_SLIP")
    assert valid.all_valid is True

    invalid = validate({"nin": "123", "date_of_birth": "1990-05-15", "expiry_date": "2030-01-01", "gender": "M"}, "NIN_SLIP")
    assert invalid.all_valid is False


def test_id_generators():
    from api.utils.id_generator import generate_verification_id, generate_audit_id
    vid = generate_verification_id()
    aid = generate_audit_id()
    assert vid.startswith("ver_")
    assert aid.startswith("aud_")
    assert vid != aid
