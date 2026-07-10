from dataclasses import dataclass
from typing import Any


@dataclass
class DealInput:
    deal_size: float
    equipment_segment: str
    credit_band: str


def recommend_deal_structure(deal_input: DealInput) -> dict[str, Any]:
    size = float(deal_input.deal_size)
    segment = deal_input.equipment_segment
    credit_band = deal_input.credit_band

    segment_adjustment = {
        "Construction": 6,
        "Specialty Vehicles": 9,
        "Manufacturing": 5,
        "Municipal Equipment": 4,
    }.get(segment, 3)

    credit_adjustment = {
        "620-659": -11,
        "660-679": -7,
        "680-719": -2,
        "720-759": 4,
        "760+": 8,
    }.get(credit_band, 0)

    size_adjustment = min(12, max(-6, (size / 500_000) * 6 - 6))
    approval_probability = int(round(60 + segment_adjustment + credit_adjustment + size_adjustment))
    approval_probability = max(45, min(96, approval_probability))

    if approval_probability >= 82:
        structure = "Senior secured structure with 12-month amortization"
        rate_floor, rate_ceiling = 6.8, 8.4
    elif approval_probability >= 68:
        structure = "Structured term with collateral reserve and tighter covenants"
        rate_floor, rate_ceiling = 8.1, 10.2
    else:
        structure = "Conservative structure with higher down payment and shorter tenor"
        rate_floor, rate_ceiling = 9.7, 12.3

    if size >= 1_500_000:
        structure = structure.replace("12-month amortization", "24-month amortization")

    expected_margin = round(max(2.4, min(5.8, 3.2 + (100 - approval_probability) / 35)), 1)
    if credit_band in {"620-659", "660-679"}:
        expected_margin += 0.6

    risk_notes = (
        f"Underwriting posture remains {('stable' if approval_probability >= 75 else 'cautious')} for {segment.lower()} deals "
        f"under the {credit_band} band. The proposed structure emphasizes collateral quality and covenant discipline."
    )

    return {
        "recommended_structure": structure,
        "approval_probability_pct": approval_probability,
        "recommended_rate_pct": round((rate_floor + rate_ceiling) / 2, 1),
        "rate_range": f"{rate_floor:.1f}% - {rate_ceiling:.1f}%",
        "expected_margin": f"{expected_margin:.1f}%",
        "risk_notes": risk_notes,
        "human_review_required": approval_probability < 80,
    }
