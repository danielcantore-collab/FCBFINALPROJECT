"""
Retention & Working Capital Opportunity Model.

retention_opportunity_score =
      30% working_capital_fit_score
    + 25% replacement_timing_score   (higher when replacement window is sooner)
    + 20% payment_behavior_score
    + 15% churn_risk_score           (higher risk -> higher urgency, but flagged for careful messaging)
    + 10% relationship_recency_score (based on months_since_funding)
"""
import pandas as pd

retention = pd.read_csv("/home/claude/project/retention_accounts.csv")


def normalize(series, invert=False):
    lo, hi = series.min(), series.max()
    if hi == lo:
        norm = series * 0 + 50
    else:
        norm = (series - lo) / (hi - lo) * 100
    return 100 - norm if invert else norm


# replacement_timing_score: higher when estimated_replacement_window_days is LOWER
retention["replacement_timing_score"] = normalize(retention["estimated_replacement_window_days"], invert=True)

# relationship_recency_score: newer relationships (lower months_since_funding) are
# not necessarily "recency" in the classic sense here — for retention/x-sell timing,
# accounts with more months on file (deeper track record) score higher on recency-of-relationship trust,
# but very old accounts nearing lifecycle end are already captured by replacement_timing.
# We treat mid-to-long tenure as building trust, normalized 0-100.
retention["relationship_recency_score"] = normalize(retention["months_since_funding"])

retention["norm_working_capital_fit"] = normalize(retention["working_capital_fit_score"])
retention["norm_payment_behavior"] = normalize(retention["payment_behavior_score"])
retention["norm_churn_risk"] = normalize(retention["churn_risk_score"])

retention["retention_opportunity_score"] = (
    0.30 * retention["norm_working_capital_fit"]
    + 0.25 * retention["replacement_timing_score"]
    + 0.20 * retention["norm_payment_behavior"]
    + 0.15 * retention["norm_churn_risk"]
    + 0.10 * retention["relationship_recency_score"]
).round(1)

# Flag high-churn-risk accounts for careful, retention-focused messaging rather than
# a hard-sell cross-sell approach.
retention["messaging_mode"] = retention["churn_risk_score"].apply(
    lambda x: "Retention-focused (soft touch)" if x >= 45 else "Growth / cross-sell"
)

ranked = retention.sort_values("retention_opportunity_score", ascending=False).reset_index(drop=True)
ranked["rank"] = ranked.index + 1

top30 = ranked.head(30).copy()


def suggested_timing(row):
    if row["estimated_replacement_window_days"] <= 60:
        return "Immediate (within 2 weeks)"
    elif row["estimated_replacement_window_days"] <= 120:
        return "Near-term (within 30-45 days)"
    else:
        return "Planned outreach (next quarter)"


top30["suggested_outreach_timing"] = top30.apply(suggested_timing, axis=1)


def draft_email(row):
    if row["messaging_mode"] == "Retention-focused (soft touch)":
        return (
            f"Subject: Checking in on your {row['industry']} equipment plans\n\n"
            f"Hi {row['customer_name']} team,\n\n"
            f"It's been {row['months_since_funding']} months since we set up your "
            f"{row['current_product']}, and we wanted to check in. We know equipment needs "
            f"change, and we're here to make sure your financing keeps working for you — "
            f"whether that's adjusting terms or exploring what's next.\n\n"
            f"Would you be open to a quick call with your relationship manager in the next "
            f"couple of weeks?\n\n"
            f"Best,\nYour Equipment Finance Team\n\n"
            f"[Draft only — requires relationship manager review before sending.]"
        )
    else:
        return (
            f"Subject: A next step for {row['customer_name']}\n\n"
            f"Hi {row['customer_name']} team,\n\n"
            f"Based on your equipment usage, it looks like {row['next_need_prediction'].lower()} "
            f"may be coming up. We'd love to talk through options like {row['recommended_offer'].lower()} "
            f"to help you stay ahead of it.\n\n"
            f"Let us know a good time to connect.\n\n"
            f"Best,\nYour Equipment Finance Team\n\n"
            f"[Draft only — requires relationship manager review before sending.]"
        )


top30["draft_email"] = top30.apply(draft_email, axis=1)


def rm_notes(row):
    notes = []
    if row["churn_risk_score"] >= 45:
        notes.append("Elevated churn risk — lead with relationship, not a sales pitch.")
    if row["payment_behavior_score"] < 60:
        notes.append("Payment behavior below average — confirm account standing before offering new credit.")
    if row["estimated_replacement_window_days"] <= 60:
        notes.append("Equipment replacement window is imminent — high timing relevance.")
    if not notes:
        notes.append("Healthy account — good candidate for proactive cross-sell.")
    return " ".join(notes)


top30["relationship_manager_notes"] = top30.apply(rm_notes, axis=1)

output_cols = [
    "rank", "customer_id", "customer_name", "industry", "retention_opportunity_score",
    "messaging_mode", "recommended_offer", "suggested_outreach_timing",
    "relationship_manager_notes", "draft_email",
]
top30[output_cols].to_csv("/home/claude/project/top30_retention_outreach.csv", index=False)
ranked.to_csv("/home/claude/project/ranked_retention_accounts.csv", index=False)

print(top30[["rank", "customer_id", "customer_name", "industry", "retention_opportunity_score",
             "messaging_mode", "recommended_offer", "suggested_outreach_timing"]].to_string(index=False))
print("\nSaved top30_retention_outreach.csv and ranked_retention_accounts.csv")
