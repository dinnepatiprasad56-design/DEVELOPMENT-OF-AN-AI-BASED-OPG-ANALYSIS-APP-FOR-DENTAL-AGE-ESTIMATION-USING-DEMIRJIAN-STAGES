"""Professional clinical PDF report generator using ReportLab."""

import io
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.services.storage_service import StorageService


PRIMARY_BLUE = colors.HexColor("#2563EB")
DARK_BLUE = colors.HexColor("#1E40AF")
SURFACE_BG = colors.HexColor("#F9FAFB")
BORDER_GRAY = colors.HexColor("#E5E7EB")
TEXT_DARK = colors.HexColor("#111827")
TEXT_MUTED = colors.HexColor("#4B5563")
WARN_AMBER = colors.HexColor("#B45309")
SUCCESS_GREEN = colors.HexColor("#047857")


def _fit_image(image_bytes: Optional[bytes], max_width_mm: float, max_height_mm: float) -> Optional[RLImage]:
    if not image_bytes:
        return None
    try:
        from PIL import Image as PILImage

        pil_img = PILImage.open(io.BytesIO(image_bytes))
        w_px, h_px = pil_img.size
        if w_px <= 0 or h_px <= 0:
            return None
        max_w = max_width_mm * mm
        max_h = max_height_mm * mm
        scale = min(max_w / w_px, max_h / h_px)
        return RLImage(io.BytesIO(image_bytes), width=w_px * scale, height=h_px * scale)
    except Exception:
        return None


def generate_analysis_pdf(result: Dict[str, Any], storage: StorageService) -> bytes:
    """Build a structured diagnostic PDF report for a completed Demirjian OPG analysis."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Demirjian Dental Age Report - {result.get('patientReferenceId', result.get('id'))}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=15,
        leading=19,
        textColor=colors.white,
        fontName="Helvetica-Bold",
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#DBEAFE"),
    )
    section_style = ParagraphStyle(
        "SectionHead",
        parent=styles["Heading2"],
        fontSize=11,
        leading=14,
        textColor=DARK_BLUE,
        spaceBefore=8,
        spaceAfter=4,
        fontName="Helvetica-Bold",
    )
    body_style = ParagraphStyle(
        "BodySmall",
        parent=styles["Normal"],
        fontSize=8.5,
        leading=12,
        textColor=TEXT_DARK,
    )
    muted_style = ParagraphStyle(
        "MutedSmall",
        parent=styles["Normal"],
        fontSize=7.8,
        leading=10.5,
        textColor=TEXT_MUTED,
    )

    elements = []

    # Header Banner
    banner_table = Table(
        [
            [
                Paragraph("AI-Based OPG Analysis — Dental Age Estimation Report", title_style),
            ],
            [
                Paragraph(
                    "Demirjian 7-Tooth Mandibular Assessment Protocol | "
                    "Project by Gandla Nagaraj Chetty Hari (Reg. No: 192311402) | Guide: Dr. P. Kalaivani",
                    subtitle_style,
                )
            ],
        ],
        colWidths=[178 * mm],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), DARK_BLUE),
                ("TOPPADDING", (0, 0), (-1, 0), 9),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 9),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    elements.append(banner_table)
    elements.append(Spacer(1, 5 * mm))

    # Patient & Summary Table
    chron_age = result.get("chronologicalAgeYears")
    chron_str = f"{chron_age:.2f} yrs" if isinstance(chron_age, (int, float)) else "Not recorded"
    est_age = result.get("estimatedDentalAgeYears")
    est_str = f"{est_age:.2f} yrs" if isinstance(est_age, (int, float)) else "Not computable"
    age_diff = result.get("ageDifferenceYears")
    diff_str = f"{age_diff:+.2f} yrs" if isinstance(age_diff, (int, float)) else "N/A"
    conf = result.get("modelConfidence")
    conf_str = f"{conf * 100:.1f}%" if isinstance(conf, (int, float)) else "N/A (DL weights not loaded)"

    meta_rows = [
        ["Patient Reference ID", str(result.get("patientReferenceId", "-")), "Analysis ID", str(result.get("id", "-"))[:18] + "..."],
        ["Patient Label", str(result.get("patientDisplayLabel", "-")), "Biological Sex", str(result.get("patientSex", "-")).capitalize()],
        ["Chronological Age", chron_str, "Analysis Date (UTC)", str(result.get("completedAt") or result.get("createdAt") or "-")[:19].replace("T", " ")],
        ["Estimated Dental Age", est_str, "Demirjian Maturity Score", f"{result.get('totalMaturityScore', 0.0):.2f} / 100.0"],
        ["Age Difference (Est - Chron)", diff_str, "Model Confidence", conf_str],
        ["Methodology", str(result.get("methodology", "demirjian_7_tooth")), "AI / Staging Mode", str(result.get("classificationMethod", "-"))],
    ]
    meta_table = Table(meta_rows, colWidths=[40 * mm, 49 * mm, 42 * mm, 47 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), SURFACE_BG),
                ("BACKGROUND", (2, 0), (2, -1), SURFACE_BG),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                ("FONTNAME", (3, 0), (3, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("TEXTCOLOR", (0, 0), (-1, -1), TEXT_DARK),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(Paragraph("1. Patient & Dental Age Estimation Summary", section_style))
    elements.append(meta_table)
    elements.append(Spacer(1, 4 * mm))

    # Visual Radiograph Section (Original OPG + Annotated Mandibular Overlay)
    orig_bytes = None
    overlay_bytes = None
    orig_path = result.get("originalStoragePath")
    overlay_path = result.get("overlayStoragePath")
    try:
        if orig_path:
            orig_bytes = storage.read_bytes(orig_path)
    except Exception:
        orig_bytes = None
    try:
        if overlay_path:
            overlay_bytes = storage.read_bytes(overlay_path)
    except Exception:
        overlay_bytes = None

    orig_img = _fit_image(orig_bytes, 84, 52)
    overlay_img = _fit_image(overlay_bytes, 84, 52)
    if orig_img or overlay_img:
        elements.append(Paragraph("2. OPG Radiograph & Mandibular Tooth Region Extraction", section_style))
        img_cells = [
            [
                Paragraph("<b>Original OPG Image</b>", muted_style),
                Paragraph("<b>Preprocessed (CLAHE) + Mandibular 7-Tooth ROI</b>", muted_style),
            ],
            [
                orig_img if orig_img else Paragraph("Original image unavailable", muted_style),
                overlay_img if overlay_img else Paragraph("Overlay image unavailable", muted_style),
            ],
        ]
        img_table = Table(img_cells, colWidths=[89 * mm, 89 * mm])
        img_table.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(img_table)
        elements.append(Spacer(1, 4 * mm))

    # Tooth-wise Demirjian Stage Table
    elements.append(Paragraph("3. Mandibular 7-Tooth Demirjian Stage Analysis (FDI 31–37)", section_style))
    tooth_rows = [
        ["FDI", "Symbol", "Tooth Name", "Stage", "Score", "Crown/Root", "Source"],
    ]
    for item in result.get("toothCrops", []):
        morph = item.get("morphology") or {}
        cr_ratio = (
            f"{morph.get('crownIntensityMean', 0):.2f} / {morph.get('rootIntensityMean', 0):.2f}"
        )
        tooth_rows.append(
            [
                str(item.get("fdiCode", "")),
                str(item.get("toothSymbol", "")),
                str(item.get("toothName", "")),
                str(item.get("predictedStage", "-")),
                f"{float(item.get('selfWeightedScore', 0.0)):.1f}",
                cr_ratio,
                str(item.get("stageSource", "-")).replace("_", " "),
            ]
        )

    tooth_table = Table(
        tooth_rows,
        colWidths=[12 * mm, 16 * mm, 52 * mm, 14 * mm, 16 * mm, 24 * mm, 44 * mm],
    )
    tooth_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SURFACE_BG]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
                ("ALIGN", (0, 0), (1, -1), "CENTER"),
                ("ALIGN", (3, 0), (5, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    elements.append(tooth_table)
    elements.append(Spacer(1, 4 * mm))

    if result.get("clinicianNotes"):
        elements.append(Paragraph("4. Clinician Review Notes", section_style))
        elements.append(Paragraph(str(result.get("clinicianNotes")), body_style))
        elements.append(Spacer(1, 3 * mm))

    # Limitations & Disclaimer
    elements.append(Paragraph("5. Limitations & Clinical Review Disclaimer", section_style))
    for lim in result.get("limitations", []):
        elements.append(Paragraph(f"• {lim}", muted_style))
    elements.append(Spacer(1, 2 * mm))
    elements.append(
        Paragraph(
            f"<b>Clinical Disclaimer:</b> {result.get('disclaimer', '')}",
            ParagraphStyle("Disclaimer", parent=muted_style, textColor=WARN_AMBER),
        )
    )
    elements.append(Spacer(1, 2 * mm))
    elements.append(
        Paragraph(
            f"Generated UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} | "
            f"Shared Backend Engine: FastAPI + OpenCV + Demirjian 7-Tooth Scorer",
            muted_style,
        )
    )

    doc.build(elements)
    return buffer.getvalue()
