from random import Random


DEFAULT_BULLETS = [
    "Fed policy commentary is keeping spread volatility elevated, but equipment finance originations remain resilient as bank balance sheets stabilize.",
    "Transportation and construction operators are leaning into replacement cycles as utilization reports edge higher across major corridor markets.",
    "Medical equipment demand is holding firm as hospitals refresh imaging fleets and expand outpatient capacity with selective capex spending.",
    "Commodity price easing is improving working capital visibility for industrial borrowers, though selective caution remains around margin compression.",
    "Supply chain normalization is shortening lead times for specialty equipment orders, supporting faster funding conversion for well-prepared vendors.",
    "A recent default event in a regional logistics cohort has widened credit spreads modestly, prompting more disciplined underwriting posture.",
    "New regulatory guidance around residual value reporting is increasing the need for stronger documentation and borrower transparency in asset-backed structures.",
    "Cross-border FX swings are creating additional planning complexity for import-heavy equipment manufacturers and their financing partners.",
    "Several mid-market OEMs are accelerating digital financing adoption, improving conversion and reducing friction in the vendor channel.",
    "Portfolio monitoring remains constructive, with credit migration contained and early-stage delinquencies still below prior-year stress levels.",
]


def generate_market_pulse_bullets(count: int = 10) -> list[str]:
    """Return a stable list of synthetic market news bullets for the demo UI."""
    if count <= 0:
        return []
    rng = Random(42)
    bullets = list(DEFAULT_BULLETS)
    rng.shuffle(bullets)
    return bullets[:count]
