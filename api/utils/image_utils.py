import base64
import struct

import numpy as np
import cv2


def image_to_base64(image: np.ndarray, fmt: str = ".jpg") -> str:
    _, buffer = cv2.imencode(fmt, image)
    return base64.b64encode(buffer.tobytes()).decode("utf-8")


def base64_to_image(b64_string: str) -> bytes:
    return base64.b64decode(b64_string)


def validate_file_size(file_bytes: bytes, max_mb: int) -> bool:
    return len(file_bytes) <= max_mb * 1024 * 1024


def get_file_format(file_bytes: bytes) -> str:
    if len(file_bytes) < 4:
        return "unknown"

    magic = file_bytes[:4]

    if magic[:2] == b'\xff\xd8':
        return "jpeg"
    if magic[:4] == b'\x89PNG':
        return "png"
    if magic[:4] == b'%PDF':
        return "pdf"

    if magic[:2] == b'\x42\x4d':
        return "bmp"
    if magic[:4] == b'RIFF' and file_bytes[8:12] == b'WEBP':
        return "webp"
    if magic[:2] == b'\x47\x49':
        return "gif"
    if magic[:3] == b'\x49\x49\x2a' or magic[:3] == b'\x4d\x4d\x00':
        return "tiff"

    return "unknown"
