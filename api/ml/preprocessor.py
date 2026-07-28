from io import BytesIO

import cv2
import numpy as np
from PIL import Image

from api.config import settings


class ImageQualityError(Exception):
    pass


def load_image_from_bytes(image_bytes: bytes) -> np.ndarray:
    arr = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image is None:
        raise ImageQualityError("Could not decode image")
    return image


def load_image_from_pdf(pdf_bytes: bytes) -> np.ndarray:
    from pdf2image import convert_from_bytes
    images = convert_from_bytes(pdf_bytes, first_page=1, last_page=1)
    if not images:
        raise ImageQualityError("Could not extract page from PDF")
    pil_image = images[0]
    return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)


def correct_exif_orientation(image: np.ndarray) -> np.ndarray:
    try:
        pil_image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        exif = pil_image.getexif()
        orientation = exif.get(0x0112, 1)

        if orientation == 3:
            pil_image = pil_image.rotate(180, expand=True)
        elif orientation == 6:
            pil_image = pil_image.rotate(270, expand=True)
        elif orientation == 8:
            pil_image = pil_image.rotate(90, expand=True)

        return cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
    except Exception:
        return image


def auto_deskew(image: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.bitwise_not(gray)
    coords = np.column_stack(np.where(gray > 0))

    if len(coords) < 10:
        return image

    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle

    if abs(angle) > 15:
        return image

    h, w = image.shape[:2]
    center = (w // 2, h // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    result = cv2.warpAffine(image, matrix, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return result


def enhance_contrast(image: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    lab = cv2.merge([l, a, b])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def resize_for_model(image: np.ndarray, target_w: int, target_h: int) -> np.ndarray:
    return cv2.resize(image, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)


def preprocess(image_bytes: bytes, is_pdf: bool = False) -> np.ndarray:
    if is_pdf:
        image = load_image_from_pdf(image_bytes)
    else:
        image = load_image_from_bytes(image_bytes)

    h, w = image.shape[:2]
    if h < settings.min_image_dimension or w < settings.min_image_dimension:
        raise ImageQualityError(
            f"Image too small — minimum {settings.min_image_dimension}x{settings.min_image_dimension}px required"
        )

    image = correct_exif_orientation(image)

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    if lap_var < 10:
        raise ImageQualityError("Image too blurry for accurate extraction")

    image = auto_deskew(image)

    image = cv2.GaussianBlur(image, (3, 3), 0)

    image = enhance_contrast(image)

    image = resize_for_model(image, settings.target_image_width, settings.target_image_height)

    return image
