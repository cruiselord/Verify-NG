import cv2
import numpy as np
from typing import Optional


def add_gaussian_noise(image: np.ndarray, mean: float = 0, std: float = 15) -> np.ndarray:
    noise = np.random.normal(mean, std, image.shape).astype(np.uint8)
    return cv2.add(image, noise)


def adjust_brightness(image: np.ndarray, factor: float = 1.2) -> np.ndarray:
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * factor, 0, 255).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def adjust_contrast(image: np.ndarray, alpha: float = 1.3) -> np.ndarray:
    return cv2.convertScaleAbs(image, alpha=alpha, beta=0)


def rotate(image: np.ndarray, angle: float = 5) -> np.ndarray:
    h, w = image.shape[:2]
    center = (w // 2, h // 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    return cv2.warpAffine(image, matrix, (w, h), borderMode=cv2.BORDER_REPLICATE)


def add_compression_artifacts(image: np.ndarray, quality: int = 30) -> np.ndarray:
    _, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def simulate_scan_degradation(image: np.ndarray) -> np.ndarray:
    blurred = cv2.GaussianBlur(image, (3, 3), 0.5)
    noise = np.random.normal(0, 10, blurred.shape).astype(np.uint8)
    return cv2.add(blurred, noise)


AUGMENTATIONS = [
    ("gaussian_noise", lambda img: add_gaussian_noise(img, std=20)),
    ("brightness_up", lambda img: adjust_brightness(img, 1.3)),
    ("brightness_down", lambda img: adjust_brightness(img, 0.7)),
    ("contrast_up", lambda img: adjust_contrast(img, 1.5)),
    ("rotate_cw", lambda img: rotate(img, 3)),
    ("rotate_ccw", lambda img: rotate(img, -3)),
    ("jpeg_compression", lambda img: add_compression_artifacts(img, 25)),
    ("scan_degradation", lambda img: simulate_scan_degradation(img)),
]


def augment_image(image: np.ndarray, target_count: int = 5) -> list[tuple[str, np.ndarray]]:
    results = []
    for i in range(target_count):
        aug_name = AUGMENTATIONS[i % len(AUGMENTATIONS)][0]
        aug_fn = AUGMENTATIONS[i % len(AUGMENTATIONS)][1]
        augmented = aug_fn(image.copy())
        results.append((aug_name, augmented))
    return results


def create_synthetic_forgery(image: np.ndarray) -> Optional[np.ndarray]:
    try:
        h, w = image.shape[:2]
        manipulated = image.copy()

        x, y, fw, fh = w // 4, h // 4, w // 2, h // 8
        cv2.rectangle(manipulated, (x, y), (x + fw, y + fh), (255, 255, 255), -1)
        cv2.putText(manipulated, "99999999999", (x + 10, y + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

        manipulated = add_compression_artifacts(manipulated, 40)
        manipulated = simulate_scan_degradation(manipulated)

        return manipulated
    except Exception:
        return None
