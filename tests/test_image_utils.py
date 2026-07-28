import base64

import numpy as np

from api.utils.image_utils import (
    image_to_base64,
    base64_to_image,
    validate_file_size,
    get_file_format,
)


def test_image_to_base64_roundtrip():
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    b64 = image_to_base64(image)
    assert isinstance(b64, str)
    assert len(b64) > 0


def test_base64_to_image():
    b64 = base64.b64encode(b"fake data").decode()
    result = base64_to_image(b64)
    assert isinstance(result, bytes)


def test_validate_file_size_under_limit():
    assert validate_file_size(b"x" * 1024, max_mb=10) is True


def test_validate_file_size_over_limit():
    assert validate_file_size(b"x" * (11 * 1024 * 1024), max_mb=10) is False


def test_get_file_format_jpeg():
    data = b'\xff\xd8\xff\xe0' + b'\x00' * 10
    assert get_file_format(data) == "jpeg"


def test_get_file_format_png():
    data = b'\x89PNG\r\n\x1a\n'
    assert get_file_format(data) == "png"


def test_get_file_format_pdf():
    data = b'%PDF-1.4'
    assert get_file_format(data) == "pdf"


def test_get_file_format_unknown():
    assert get_file_format(b'xxxx') == "unknown"
