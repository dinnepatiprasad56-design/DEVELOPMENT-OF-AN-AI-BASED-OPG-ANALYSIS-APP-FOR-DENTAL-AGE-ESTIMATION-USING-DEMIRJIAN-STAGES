"""OpenCV OPG validation, quality inspection, and clinically preserving preprocessing."""

from typing import Any, Dict, Tuple

import cv2
import numpy as np

from app.schemas.analysis import QualityMetrics


SUPPORTED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png"}
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def decode_opg_image(image_bytes: bytes) -> np.ndarray:
    """Decode JPG/JPEG/PNG bytes into a BGR image array."""
    if not image_bytes:
        raise ValueError("Uploaded file is empty.")
    buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if img is None or img.size == 0:
        raise ValueError("Unable to decode OPG image. Provide a valid JPG, JPEG, or PNG radiograph.")
    return img


def inspect_opg_quality(img_bgr: np.ndarray) -> QualityMetrics:
    """Evaluate OPG dimensions, contrast, sharpness, and intensity clipping."""
    height, width = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    aspect_ratio = round(width / max(height, 1), 3)
    mean_intensity = float(np.mean(gray))
    contrast_std = float(np.std(gray))
    laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    clipped_dark = float(np.mean(gray <= 4))
    clipped_bright = float(np.mean(gray >= 251))

    warnings = []
    if width < 320 or height < 180:
        warnings.append("Low spatial resolution (<320x180 px); mandibular apex details may be unclear.")
    if aspect_ratio < 1.15:
        warnings.append("Image aspect ratio is atypical for a panoramic OPG (expected width > height).")
    if contrast_std < 18.0:
        warnings.append("Low dynamic contrast detected; CLAHE enhancement applied.")
    if laplacian_var < 25.0:
        warnings.append("Low edge sharpness detected; radiograph may be blurred.")
    if clipped_dark > 0.65 or clipped_bright > 0.45:
        warnings.append("Excessive dark or overexposed clipping detected.")

    passed = width >= 120 and height >= 100 and contrast_std >= 5.0
    return QualityMetrics(
        width=width,
        height=height,
        aspectRatio=aspect_ratio,
        meanIntensity=round(mean_intensity, 2),
        contrastStd=round(contrast_std, 2),
        sharpnessLaplacianVar=round(laplacian_var, 2),
        clippedDarkRatio=round(clipped_dark, 4),
        clippedBrightRatio=round(clipped_bright, 4),
        passed=passed,
        warnings=warnings,
    )


def preprocess_opg_image(img_bgr: np.ndarray, rotation_deg: float = 0.0) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
    """
    Apply clinically preserving OPG preprocessing:
    1. Optional diagnostic rotation alignment
    2. Grayscale conversion
    3. Edge-preserving bilateral noise reduction
    4. Local contrast enhancement (CLAHE, clipLimit=2.2, tileGridSize=8x8)
    5. Normalized float32 representation for downstream analysis
    """
    working = img_bgr.copy()
    if abs(rotation_deg) > 0.1:
        h, w = working.shape[:2]
        matrix = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), -rotation_deg, 1.0)
        working = cv2.warpAffine(working, matrix, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    gray = cv2.cvtColor(working, cv2.COLOR_BGR2GRAY)
    denoised = cv2.bilateralFilter(gray, d=5, sigmaColor=35, sigmaSpace=35)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    enhanced = clahe.apply(denoised)

    # Light unsharp masking to sharpen root apices without blowing out trabecular bone
    gaussian = cv2.GaussianBlur(enhanced, (0, 0), sigmaX=1.2)
    sharpened = cv2.addWeighted(enhanced, 1.20, gaussian, -0.20, 0)
    normalized = sharpened.astype(np.float32) / 255.0

    summary = {
        "steps": [
            "grayscale_conversion",
            "bilateral_denoising(d=5,sigma=35)",
            "clahe(clipLimit=2.2,tileGrid=8x8)",
            "mild_unsharp_apex_refinement(weight=1.20)",
            "intensity_normalization(0..1)",
        ],
        "rotationAppliedDeg": round(rotation_deg, 2),
        "outputWidth": int(sharpened.shape[1]),
        "outputHeight": int(sharpened.shape[0]),
        "enhancedMeanIntensity": round(float(np.mean(sharpened)), 2),
        "enhancedContrastStd": round(float(np.std(sharpened)), 2),
        "normalizedRange": [round(float(normalized.min()), 4), round(float(normalized.max()), 4)],
    }
    return sharpened, normalized, summary


def encode_png(image_array: np.ndarray) -> bytes:
    """Encode grayscale or BGR image array as PNG bytes."""
    ok, buf = cv2.imencode(".png", image_array)
    if not ok:
        raise RuntimeError("Failed to encode PNG image.")
    return buf.tobytes()
