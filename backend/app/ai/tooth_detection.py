"""Mandibular ROI extraction, 7-tooth region segmentation, and OpenCV morphological feature extraction."""

from dataclasses import dataclass
from typing import Dict, List, Tuple

import cv2
import numpy as np

from app.schemas.analysis import MandibularROI, ToothCode, ToothMorphologyFeatures


# FDI notation for mandibular left permanent teeth assessed in Demirjian's 7-tooth method
# Ordered from central incisor (mesial) to second molar (distal)
MANDIBULAR_LEFT_TEETH: List[Tuple[ToothCode, str, str]] = [
    ("31", "I1", "Mandibular Left Central Incisor"),
    ("32", "I2", "Mandibular Left Lateral Incisor"),
    ("33", "C", "Mandibular Left Canine"),
    ("34", "PM1", "Mandibular Left First Premolar"),
    ("35", "PM2", "Mandibular Left Second Premolar"),
    ("36", "M1", "Mandibular Left First Molar"),
    ("37", "M2", "Mandibular Left Second Molar"),
]

# Relative anatomical width proportions along the mandibular left dental arch (mesial -> distal)
TOOTH_WIDTH_PROPORTIONS = [0.095, 0.105, 0.125, 0.135, 0.145, 0.195, 0.200]


@dataclass
class ExtractedToothRegion:
    fdi_code: ToothCode
    tooth_symbol: str
    tooth_name: str
    bbox_norm: List[float]  # [x, y, w, h] normalized relative to full OPG
    crop_gray: np.ndarray
    morphology: ToothMorphologyFeatures


def extract_mandibular_roi_and_teeth(
    enhanced_gray: np.ndarray,
    roi: MandibularROI,
) -> Tuple[np.ndarray, List[ExtractedToothRegion]]:
    """
    Extract the mandibular region of interest and segment the 7 mandibular tooth zones (31-37).

    Uses vertical intensity-projection valley guidance inside the clinician/default mandibular ROI
    so tooth partitions adapt to interdental radiolucent gaps rather than blind equal slicing,
    while preserving strictly ordered mesial-to-distal FDI tooth correspondence.
    """
    h, w = enhanced_gray.shape[:2]

    rx = int(np.clip(roi.x, 0.0, 0.90) * w)
    ry = int(np.clip(roi.y, 0.0, 0.90) * h)
    rw = int(np.clip(roi.width, 0.10, 1.0 - roi.x) * w)
    rh = int(np.clip(roi.height, 0.10, 1.0 - roi.y) * h)
    rw = max(rw, 70)
    rh = max(rh, 48)

    rx2 = min(w, rx + rw)
    ry2 = min(h, ry + rh)
    roi_crop = enhanced_gray[ry:ry2, rx:rx2]
    roi_h, roi_w = roi_crop.shape[:2]

    # If mandibular right side was chosen, flip horizontally so mesial->distal still runs left->right
    # during arch partitioning, then map bounding boxes back into original image coordinates.
    working_roi = cv2.flip(roi_crop, 1) if roi.side == "mandibular_right" else roi_crop

    # Compute smoothed vertical projection across crown/root band to detect interdental valleys
    band_top = int(roi_h * 0.12)
    band_bot = int(roi_h * 0.78)
    band = working_roi[band_top:max(band_top + 10, band_bot), :]
    col_profile = np.mean(band.astype(np.float32), axis=0)
    if col_profile.size >= 9:
        col_profile = cv2.GaussianBlur(col_profile.reshape(1, -1), (9, 1), 0).flatten()

    # Locate 6 interdental boundaries near anatomical cumulative proportions
    boundaries = [0]
    cum_prop = 0.0
    for prop in TOOTH_WIDTH_PROPORTIONS[:-1]:
        cum_prop += prop
        expected_x = int(cum_prop * roi_w)
        search_radius = max(4, int(0.035 * roi_w))
        left_bound = max(boundaries[-1] + max(6, int(0.05 * roi_w)), expected_x - search_radius)
        right_bound = min(roi_w - max(6, int(0.05 * roi_w)), expected_x + search_radius)
        if right_bound > left_bound:
            local_slice = col_profile[left_bound:right_bound]
            split_x = left_bound + int(np.argmin(local_slice))
        else:
            split_x = expected_x
        boundaries.append(split_x)
    boundaries.append(roi_w)

    extracted: List[ExtractedToothRegion] = []
    overlay_bgr = cv2.cvtColor(enhanced_gray, cv2.COLOR_GRAY2BGR)
    cv2.rectangle(overlay_bgr, (rx, ry), (rx2, ry2), (37, 99, 235), 2)  # Primary blue #2563EB (BGR: 235, 99, 37)

    for idx, (fdi_code, symbol, name) in enumerate(MANDIBULAR_LEFT_TEETH):
        x0_work = boundaries[idx]
        x1_work = boundaries[idx + 1]
        if roi.side == "mandibular_right":
            x0_orig = rx + (roi_w - x1_work)
            x1_orig = rx + (roi_w - x0_work)
        else:
            x0_orig = rx + x0_work
            x1_orig = rx + x1_work

        x0_orig = max(rx, min(rx2 - 4, x0_orig))
        x1_orig = max(x0_orig + 4, min(rx2, x1_orig))
        tooth_crop = enhanced_gray[ry:ry2, x0_orig:x1_orig]

        morphology = compute_tooth_morphology_features(tooth_crop)
        bbox_norm = [
            round(x0_orig / w, 4),
            round(ry / h, 4),
            round((x1_orig - x0_orig) / w, 4),
            round((ry2 - ry) / h, 4),
        ]

        # Draw subtle diagnostic bounding box and FDI label
        cv2.rectangle(overlay_bgr, (x0_orig, ry), (x1_orig, ry2), (16, 185, 129), 1)
        label_y = max(16, ry - 6)
        cv2.putText(
            overlay_bgr,
            f"{fdi_code}",
            (x0_orig + 3, label_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            (255, 255, 255),
            1,
            cv2.LINE_AA,
        )

        extracted.append(
            ExtractedToothRegion(
                fdi_code=fdi_code,
                tooth_symbol=symbol,
                tooth_name=name,
                bbox_norm=bbox_norm,
                crop_gray=tooth_crop,
                morphology=morphology,
            )
        )

    return overlay_bgr, extracted


def compute_tooth_morphology_features(tooth_crop: np.ndarray) -> ToothMorphologyFeatures:
    """
    Extract quantitative OpenCV morphometric descriptors from a single tooth ROI crop:
    - Crown intensity (upper 40%)
    - Root intensity (lower 45%)
    - Apical openness / radiolucency gradient (bottom 20% vs mid-root)
    - Pulp chamber dark-valley ratio
    - Otsu-thresholded mineralized area ratio
    - Sobel edge density
    - Vertical mineralized fill height ratio
    """
    th, tw = tooth_crop.shape[:2]
    if th < 8 or tw < 6:
        return ToothMorphologyFeatures(
            crownIntensityMean=0.0,
            rootIntensityMean=0.0,
            apicalGradient=0.0,
            pulpDarkRatio=0.0,
            mineralizedAreaRatio=0.0,
            edgeDensity=0.0,
            verticalFillRatio=0.0,
        )

    norm = tooth_crop.astype(np.float32) / 255.0
    crown_band = norm[: max(2, int(th * 0.40)), :]
    mid_root_band = norm[int(th * 0.40) : max(int(th * 0.40) + 2, int(th * 0.78)), :]
    root_band = norm[int(th * 0.45) :, :]
    apex_band = norm[int(th * 0.78) :, :]

    crown_mean = float(np.mean(crown_band))
    root_mean = float(np.mean(root_band))
    apical_gradient = float(np.mean(mid_root_band) - np.mean(apex_band))

    # Central vertical strip for pulp chamber radiolucency analysis
    center_x0 = max(0, int(tw * 0.30))
    center_x1 = min(tw, max(center_x0 + 1, int(tw * 0.70)))
    center_strip = norm[int(th * 0.25) : max(int(th * 0.25) + 2, int(th * 0.75)), center_x0:center_x1]
    pulp_dark_ratio = float(np.mean(center_strip < np.percentile(norm, 35)))

    # Otsu mineralized tissue segmentation
    _, otsu_mask = cv2.threshold(tooth_crop, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    mineralized_area_ratio = float(np.mean(otsu_mask > 0))

    row_mineral = np.mean(otsu_mask > 0, axis=1)
    active_rows = np.where(row_mineral > 0.20)[0]
    if active_rows.size > 0:
        vertical_fill_ratio = float((active_rows[-1] - active_rows[0] + 1) / th)
    else:
        vertical_fill_ratio = 0.0

    # Sobel edge density
    gx = cv2.Sobel(tooth_crop, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(tooth_crop, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt(gx * gx + gy * gy)
    edge_density = float(np.mean(mag > 45.0))

    return ToothMorphologyFeatures(
        crownIntensityMean=round(crown_mean, 4),
        rootIntensityMean=round(root_mean, 4),
        apicalGradient=round(apical_gradient, 4),
        pulpDarkRatio=round(pulp_dark_ratio, 4),
        mineralizedAreaRatio=round(mineralized_area_ratio, 4),
        edgeDensity=round(edge_density, 4),
        verticalFillRatio=round(vertical_fill_ratio, 4),
    )
