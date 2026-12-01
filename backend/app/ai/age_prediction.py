"""Demirjian dental age prediction wrapper delegating strictly to the Demirjian scoring service."""

from typing import Dict, Optional, Tuple

from app.schemas.analysis import DemirjianStage, ToothCode
from app.services.demirjian_service import compute_demirjian_assessment


def estimate_dental_age(
    sex: str,
    tooth_stages: Dict[ToothCode, DemirjianStage],
) -> Tuple[float, Optional[float], Optional[str], Dict[ToothCode, float]]:
    """Compute exact sex-specific Demirjian maturity score and dental age estimate."""
    return compute_demirjian_assessment(sex=sex, tooth_stages=tooth_stages)
