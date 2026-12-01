"""Demirjian (1973) 7-tooth mandibular dental maturity scoring and sex-specific age conversion."""

from typing import Dict, List, Optional, Tuple

from app.schemas.analysis import DemirjianStage, ToothCode


DEMIRJIAN_STAGE_DESCRIPTIONS: Dict[DemirjianStage, str] = {
    "0": "No radiographically visible calcification.",
    "A": "Initial calcification of cusp tips without fusion.",
    "B": "Fusion of calcified cusp points outlining the occlusal surface.",
    "C": "Enamel formation of crown complete; dentin deposition beginning.",
    "D": "Crown formation complete down to cemento-enamel junction; initial root formation.",
    "E": "Root length remains shorter than crown height; radicular bifurcation visible in molars.",
    "F": "Root length equals or exceeds crown height with funnel-shaped apex.",
    "G": "Root canal walls are parallel, with apical end still partially open.",
    "H": "Apical end completely closed with uniform periodontal ligament space.",
}


# Demirjian, Goldstein, and Tanner (1973) self-weighted scores for 7 left mandibular permanent teeth.
# Keys: FDI codes 31 (I1), 32 (I2), 33 (C), 34 (PM1), 35 (PM2), 36 (M1), 37 (M2).
# Stage H sums to exactly 100.0 for both boys and girls.
BOYS_SELF_WEIGHTED_SCORES: Dict[ToothCode, Dict[DemirjianStage, float]] = {
    "37": {"0": 0.0, "A": 2.1, "B": 3.5, "C": 5.9, "D": 10.1, "E": 12.5, "F": 13.2, "G": 13.6, "H": 15.4},
    "36": {"0": 0.0, "A": 0.0, "B": 0.0, "C": 0.0, "D": 8.0, "E": 9.6, "F": 12.3, "G": 17.0, "H": 19.3},
    "35": {"0": 0.0, "A": 1.7, "B": 3.1, "C": 5.4, "D": 9.7, "E": 12.0, "F": 12.8, "G": 13.2, "H": 14.4},
    "34": {"0": 0.0, "A": 0.0, "B": 0.0, "C": 3.4, "D": 7.0, "E": 11.0, "F": 12.3, "G": 12.7, "H": 13.5},
    "33": {"0": 0.0, "A": 0.0, "B": 0.0, "C": 0.0, "D": 3.5, "E": 7.9, "F": 10.0, "G": 11.0, "H": 11.9},
    "32": {"0": 0.0, "A": 0.0, "B": 0.0, "C": 0.0, "D": 3.2, "E": 5.2, "F": 7.8, "G": 11.7, "H": 13.7},
    "31": {"0": 0.0, "A": 0.0, "B": 0.0, "C": 0.0, "D": 0.0, "E": 1.9, "F": 4.1, "G": 8.2, "H": 11.8},
}

GIRLS_SELF_WEIGHTED_SCORES: Dict[ToothCode, Dict[DemirjianStage, float]] = {
    "37": {"0": 0.0, "A": 2.7, "B": 3.9, "C": 6.9, "D": 11.1, "E": 13.5, "F": 14.2, "G": 14.5, "H": 15.6},
    "36": {"0": 0.0, "A": 0.0, "B": 0.0, "C": 0.0, "D": 4.5, "E": 6.2, "F": 9.0, "G": 14.0, "H": 16.2},
    "35": {"0": 0.0, "A": 1.8, "B": 3.4, "C": 6.5, "D": 10.6, "E": 12.7, "F": 13.5, "G": 13.8, "H": 14.6},
    "34": {"0": 0.0, "A": 0.0, "B": 0.0, "C": 3.7, "D": 7.5, "E": 11.8, "F": 13.1, "G": 13.4, "H": 14.1},
    "33": {"0": 0.0, "A": 0.0, "B": 0.0, "C": 0.0, "D": 3.8, "E": 7.3, "F": 10.3, "G": 11.6, "H": 12.4},
    "32": {"0": 0.0, "A": 0.0, "B": 0.0, "C": 0.0, "D": 3.2, "E": 5.6, "F": 8.0, "G": 12.2, "H": 14.2},
    "31": {"0": 0.0, "A": 0.0, "B": 0.0, "C": 0.0, "D": 0.0, "E": 2.4, "F": 5.1, "G": 9.3, "H": 12.9},
}


# Monotonic 50th-percentile Demirjian (1973/1976) Maturity Score -> Dental Age (years) curves.
# Ordered pairs: (maturity_score, dental_age_years).
BOYS_MATURITY_CURVE: List[Tuple[float, float]] = [
    (12.4, 3.0),
    (12.9, 3.1),
    (13.5, 3.2),
    (14.0, 3.3),
    (14.5, 3.4),
    (15.0, 3.5),
    (18.2, 4.0),
    (26.0, 5.0),
    (33.6, 6.0),
    (46.7, 7.0),
    (48.3, 7.1),
    (50.0, 7.2),
    (52.0, 7.3),
    (54.3, 7.4),
    (56.8, 7.5),
    (71.6, 8.0),
    (83.6, 9.0),
    (89.0, 10.0),
    (92.0, 11.0),
    (92.2, 11.1),
    (92.5, 11.2),
    (92.7, 11.3),
    (92.9, 11.4),
    (93.1, 11.5),
    (94.0, 12.0),
    (94.8, 13.0),
    (96.5, 14.0),
    (97.6, 15.0),
    (98.4, 16.0),
]

GIRLS_MATURITY_CURVE: List[Tuple[float, float]] = [
    (13.7, 3.0),
    (14.4, 3.1),
    (15.1, 3.2),
    (15.8, 3.3),
    (16.6, 3.4),
    (19.5, 4.0),
    (28.0, 5.0),
    (38.0, 6.0),
    (51.0, 7.0),
    (52.9, 7.1),
    (55.5, 7.2),
    (57.8, 7.3),
    (60.0, 7.4),
    (71.0, 8.0),
    (83.0, 9.0),
    (89.5, 10.0),
    (94.5, 11.0),
    (94.7, 11.1),
    (94.9, 11.2),
    (95.1, 11.3),
    (95.6, 12.0),
    (97.0, 13.0),
    (98.2, 14.0),
    (99.2, 15.0),
    (100.0, 16.0),
]


def _interpolate_age(score: float, curve: List[Tuple[float, float]]) -> Tuple[Optional[float], str]:
    min_score, min_age = curve[0]
    max_score, max_age = curve[-1]

    if score <= 0.0:
        return None, "Insufficient calcification (<3.0 years)"
    if score < min_score:
        return min_age, f"< {min_age:.1f} years (below standard lower bound)"
    if score >= max_score:
        return max_age, f">= {max_age:.1f} years (mature dentition plateau)"

    for idx in range(len(curve) - 1):
        s0, a0 = curve[idx]
        s1, a1 = curve[idx + 1]
        if s0 <= score <= s1:
            if s1 == s0:
                age = a0
            else:
                age = a0 + ((score - s0) / (s1 - s0)) * (a1 - a0)
            age_round = round(age, 2)
            return age_round, f"{max(min_age, age_round - 0.5):.1f} - {min(max_age, age_round + 0.5):.1f} years"

    return max_age, f">= {max_age:.1f} years"


def compute_demirjian_assessment(
    sex: str,
    tooth_stages: Dict[ToothCode, DemirjianStage],
) -> Tuple[float, Optional[float], Optional[str], Dict[ToothCode, float]]:
    """
    Calculate sex-specific Demirjian 7-tooth maturity score and convert to dental age.

    Returns (total_maturity_score, estimated_dental_age_years, age_range_str, per_tooth_scores).
    """
    normalized_sex = sex.strip().lower()
    if normalized_sex not in {"male", "female"}:
        raise ValueError(f"Unsupported biological sex '{sex}'. Expected 'male' or 'female'.")

    score_table = BOYS_SELF_WEIGHTED_SCORES if normalized_sex == "male" else GIRLS_SELF_WEIGHTED_SCORES
    curve = BOYS_MATURITY_CURVE if normalized_sex == "male" else GIRLS_MATURITY_CURVE

    per_tooth_scores: Dict[ToothCode, float] = {}
    for code, stage_map in score_table.items():
        stage = tooth_stages.get(code, "0")
        per_tooth_scores[code] = round(float(stage_map.get(stage, 0.0)), 2)

    total_score = round(sum(per_tooth_scores.values()), 2)
    est_age, age_range = _interpolate_age(total_score, curve)
    return total_score, est_age, age_range, per_tooth_scores
