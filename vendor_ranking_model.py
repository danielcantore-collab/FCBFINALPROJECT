"""
Explainable vendor acquisition scoring model.

Formula:
Vendor Priority Score =
      25% relationship_fit_score
    + 20% estimated_monthly_applications  (normalized 0-100)
    + 15% avg_equipment_ticket            (normalized 0-100)
    + 15% growth_rate_pct                 (normalized 0-100)
    + 10% digital_maturity_score
    + 10% financing_whitespace  (= 100 - existing_finance_coverage_pct)
    -  5% vendor_risk_score
"""
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

vendors = pd.read_csv("/home/claude/project/vendors.csv")


def normalize(series):
    """Min-max normalize a series to 0-100."""
    lo, hi = series.min(), series.max()
    if hi == lo:
        return series * 0 + 50
    return (series - lo) / (hi - lo) * 100


# --- Normalize numeric inputs ------------------------------------------------
vendors["norm_relationship_fit"] = normalize(vendors["relationship_fit_score"])
vendors["norm_applications"] = normalize(vendors["estimated_monthly_applications"])
vendors["norm_avg_ticket"] = normalize(vendors["avg_equipment_ticket"])
vendors["norm_growth"] = normalize(vendors["growth_rate_pct"])
vendors["norm_digital_maturity"] = normalize(vendors["digital_maturity_score"])
vendors["financing_whitespace"] = 100 - vendors["existing_finance_coverage_pct"]
vendors["norm_whitespace"] = normalize(vendors["financing_whitespace"])
vendors["norm_vendor_risk"] = normalize(vendors["vendor_risk_score"])

# --- Weighted score -----------------------------------------------------------
WEIGHTS = {
    "norm_relationship_fit": 0.25,
    "norm_applications": 0.20,
    "norm_avg_ticket": 0.15,
    "norm_growth": 0.15,
    "norm_digital_maturity": 0.10,
    "norm_whitespace": 0.10,
    "norm_vendor_risk": -0.05,
}

vendors["computed_priority_score"] = sum(vendors[col] * w for col, w in WEIGHTS.items())
vendors["computed_priority_score"] = vendors["computed_priority_score"].round(1)

ranked = vendors.sort_values("computed_priority_score", ascending=False).reset_index(drop=True)
ranked["rank"] = ranked.index + 1


# --- Per-vendor explanation ----------------------------------------------------
def explain(row):
    contributions = {
        "Relationship fit": row["norm_relationship_fit"] * 0.25,
        "Application volume": row["norm_applications"] * 0.20,
        "Avg ticket size": row["norm_avg_ticket"] * 0.15,
        "Growth rate": row["norm_growth"] * 0.15,
        "Digital maturity": row["norm_digital_maturity"] * 0.10,
        "Financing whitespace": row["norm_whitespace"] * 0.10,
        "Vendor risk (penalty)": -row["norm_vendor_risk"] * 0.05,
    }
    top_driver = max(contributions, key=contributions.get)
    top_drag = min(contributions, key=contributions.get)
    return (f"Score driven mainly by {top_driver} (+{contributions[top_driver]:.1f} pts); "
            f"weakest factor is {top_drag} ({contributions[top_drag]:.1f} pts).")


ranked["score_explanation"] = ranked.apply(explain, axis=1)

top25 = ranked.head(25)

output_cols = [
    "rank", "vendor_id", "vendor_name", "equipment_segment", "region",
    "computed_priority_score", "vendor_priority_score", "score_explanation",
]
print(top25[output_cols].to_string(index=False))

# --- Chart by equipment segment ------------------------------------------------
segment_avg = ranked.groupby("equipment_segment")["computed_priority_score"].mean().sort_values(ascending=False)

fig, ax = plt.subplots(figsize=(9, 5))
bars = ax.bar(segment_avg.index, segment_avg.values, color="#0D9488")
ax.set_title("Average Vendor Priority Score by Equipment Segment", fontsize=13, fontweight="bold")
ax.set_ylabel("Avg. Priority Score (0-100)")
ax.set_xticklabels(segment_avg.index, rotation=30, ha="right")
for bar in bars:
    h = bar.get_height()
    ax.annotate(f"{h:.1f}", (bar.get_x() + bar.get_width() / 2, h), ha="center", va="bottom", fontsize=9)
plt.tight_layout()
plt.savefig("/home/claude/project/vendor_score_by_segment.png", dpi=150)
plt.close()

# --- Export ---------------------------------------------------------------------
ranked.to_csv("/home/claude/project/ranked_vendors.csv", index=False)
print("\nSaved ranked_vendors.csv and vendor_score_by_segment.png")
