import io

import cv2
import numpy as np
import pytest
from PIL import Image

from api.ml.preprocessor import (
    preprocess,
    ImageQualityError,
    correct_exif_orientation,
    auto_deskew,
    enhance_contrast,
    resize_for_model,
)


def _make_test_image(width=960, height=1280):
    img = Image.new('RGB', (width, height), color=(200, 200, 200))
    from PIL import ImageDraw
    draw = ImageDraw.Draw(img)
    draw.text((50, 50), "Test Document", fill=(0, 0, 0))
    draw.text((50, 150), "Name: TEST", fill=(0, 0, 0))
    draw.text((50, 250), "ID: 12345", fill=(0, 0, 0))
    draw.line([(0, 0), (width, height)], fill=(100, 100, 100), width=2)
    buf = io.BytesIO()
    img.save(buf, format='JPEG', quality=95)
    return buf.getvalue()


def test_preprocess_valid_image():
    data = _make_test_image()
    result = preprocess(data)
    assert result.shape == (1280, 960, 3)


def test_preprocess_too_small():
    data = _make_test_image(width=100, height=100)
    with pytest.raises(ImageQualityError, match="too small"):
        preprocess(data)


def test_preprocess_invalid_bytes():
    with pytest.raises(ImageQualityError):
        preprocess(b"not an image")


def test_correct_exif_identity():
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    result = correct_exif_orientation(img)
    assert result.shape == (100, 100, 3)


def test_auto_deskew_already_straight():
    img = np.zeros((200, 200, 3), dtype=np.uint8)
    result = auto_deskew(img)
    assert result.shape == (200, 200, 3)


def test_enhance_contrast():
    img = np.zeros((100, 100, 3), dtype=np.uint8)
    result = enhance_contrast(img)
    assert result.shape == (100, 100, 3)


def test_resize_for_model():
    img = np.zeros((500, 500, 3), dtype=np.uint8)
    result = resize_for_model(img, 960, 1280)
    assert result.shape == (1280, 960, 3)
