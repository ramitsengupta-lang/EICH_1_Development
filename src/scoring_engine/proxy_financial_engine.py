"""
EICH SYSTEM
Proxy Financial Engine

Purpose
-------
Compute Financial Strength Score (F) using operational proxies
when audited financial statements are unavailable.

Proxy Model Components
----------------------
1. Demand Score
2. Accreditation Score
3. Scale Score

Formula
-------
F_proxy =
 (Demand Score × 0.40)
+ (Accreditation Score × 0.30)
+ (Scale Score × 0.30)
"""


def compute_demand_score(sanctioned_intake: int, actual_enrollment: int) -> float:
    """
    Compute demand score based on occupancy rate.
    """

    if not sanctioned_intake or sanctioned_intake <= 0:
        return 40.0

    occupancy = actual_enrollment / sanctioned_intake

    # Clamp to maximum of 1
    occupancy = min(occupancy, 1)

    return round(occupancy * 100, 2)


def compute_accreditation_score(naac_grade: str) -> int:
    """
    Convert NAAC grade to accreditation score.
    """

    mapping = {
        "A++": 95,
        "A+": 90,
        "A": 80,
        "B++": 70,
        "B+": 60
    }

    if not naac_grade:
        return 50

    return mapping.get(naac_grade.strip(), 50)


def compute_scale_score(sanctioned_intake: int) -> int:
    """
    Compute scale score based on institutional intake capacity.
    """

    if not sanctioned_intake:
        return 40

    if sanctioned_intake < 300:
        return 40

    if sanctioned_intake < 800:
        return 60

    if sanctioned_intake < 2000:
        return 75

    if sanctioned_intake < 5000:
        return 85

    return 95


def compute_proxy_financial_score(data: dict) -> dict:
    """
    Main proxy scoring function.

    Returns
    -------
    {
        proxy_score,
        demand_score,
        accreditation_score,
        scale_score
    }
    """

    profile = data.get("institution_profile", {})

    sanctioned_intake = profile.get("sanctioned_intake_total", 0)
    actual_enrollment = profile.get("actual_enrollment", sanctioned_intake)
    naac_grade = profile.get("naac_grade")

    demand_score = compute_demand_score(
        sanctioned_intake,
        actual_enrollment
    )

    accreditation_score = compute_accreditation_score(
        naac_grade
    )

    scale_score = compute_scale_score(
        sanctioned_intake
    )

    proxy_score = (
        (demand_score * 0.40)
        + (accreditation_score * 0.30)
        + (scale_score * 0.30)
    )

    return {
        "proxy_score": round(proxy_score, 2),
        "demand_score": demand_score,
        "accreditation_score": accreditation_score,
        "scale_score": scale_score
    }