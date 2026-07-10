# AI-Powered Vendor-to-Deal Intelligence Platform — Data & Model Package

## Contents

| File | Description |
|---|---|
| `vendors.csv` | 100 synthetic equipment vendors with acquisition scoring inputs |
| `vendor_contacts.csv` | 208 synthetic contacts (1-3 per vendor) for relationship/email automation |
| `deals.csv` | 500 synthetic historical deals linked to vendors |
| `retention_accounts.csv` | 300 synthetic retention/working-capital accounts linked to prior deals |
| `ranked_vendors.csv` | Output of the vendor ranking model, all 100 vendors scored and ranked |
| `vendor_score_by_segment.png` | Chart: average vendor priority score by equipment segment |
| `top30_retention_outreach.csv` | Top 30 retention/cross-sell outreach list with draft emails |
| `ranked_retention_accounts.csv` | All 300 retention accounts scored and ranked |
| `generate_data.py` | Script that generates the four synthetic datasets |
| `vendor_ranking_model.py` | Vendor acquisition scoring model |
| `deal_structuring_simulator.py` | Deal structuring simulator with `recommend_deal_structure()` |
| `retention_model.py` | Retention & working capital opportunity model |
| `email_agent_spec.md` | Bank-safe AI email drafting assistant design spec |

**All data is 100% synthetic.** No real customer PII, tax IDs, account numbers,
credit files, private emails, or confidential bank data were used or referenced
anywhere in this package.

---

## Data Dictionary

### vendors.csv
| Column | Type | Example | Why It Matters |
|---|---|---|---|
| vendor_id | string | V-1001 | Unique vendor key |
| vendor_name | string | NorthStar Specialty Vehicles | Prospect name |
| equipment_segment | category | Specialty Vehicles | Main industry vertical |
| region | category | Northeast | Territory strategy |
| state | string | MA | Local targeting |
| annual_equipment_sales | number | 42,000,000 | Proxy for financing potential |
| estimated_units_sold_yearly | number | 225 | Deal flow proxy |
| avg_equipment_ticket | number | 185,000 | Expected financing size |
| growth_rate_pct | number | 18 | Growth signal |
| digital_maturity_score | number 0-100 | 84 | Fit for digital applications |
| current_financing_partner_known | boolean | TRUE | Competitive displacement signal |
| existing_finance_coverage_pct | number 0-100 | 42 | Measures whitespace |
| website_has_financing_page | boolean | FALSE | Outreach angle |
| linkedin_employee_count | number | 85 | Company scale proxy |
| years_in_business | number | 17 | Stability |
| customer_base_type | category | SMB / Municipal / Middle Market | Risk and product fit |
| estimated_monthly_applications | number | 31 | Volume forecast |
| expected_approval_rate_pct | number | 71 | Credit quality estimate |
| expected_yield_pct | number | 8.2 | Revenue proxy |
| vendor_risk_score | number 0-100 | 38 | Lower is better |
| relationship_fit_score | number 0-100 | 92 | Strategic fit |
| vendor_priority_score | number 0-100 | 91 | Reference score (see formula) |
| recommended_play | text | Co-branded financing page | Sales recommendation |
| next_best_action | text | Send vendor partnership pitch | Workflow output |

### vendor_contacts.csv
`contact_id, vendor_id, contact_name, title, email, phone, preferred_channel,
last_touch_date, relationship_stage, pain_point, suggested_email_angle`

### deals.csv
`deal_id, vendor_id, customer_id, equipment_segment, equipment_description,
deal_size, customer_credit_score_band, time_in_business_years, annual_revenue,
industry_risk_score, collateral_strength_score, requested_term_months,
recommended_structure, approval_probability_pct, recommended_rate_pct,
expected_margin, risk_notes, human_review_required`

### retention_accounts.csv
`customer_id, customer_name, current_product, original_vendor_id, industry,
original_deal_date, months_since_funding, payment_behavior_score,
remaining_balance, equipment_lifecycle_months, estimated_replacement_window_days,
working_capital_fit_score, churn_risk_score, next_need_prediction,
recommended_offer, next_best_action`

---

## Assumptions

1. All financial figures, names, and contact details are synthetic and
   randomly generated; any resemblance to real entities is coincidental.
2. `deals.csv` and `retention_accounts.csv` are linked by `vendor_id` /
   `customer_id` so the three workflows (vendor acquisition → deal structuring
   → retention) can be demonstrated end-to-end on a shared dataset.
3. Scoring formulas are intentionally simple, transparent weighted sums —
   not black-box ML — so business stakeholders can audit and trust the logic.
4. All model outputs (approval probability, rate ranges, structures) are
   **decision-support estimates**, not offers, and require human credit/
   compliance review before use with a real customer.
5. `retention_accounts.csv` is sampled from a subset of `deals.csv` to reflect
   accounts that have moved from "new deal" to "existing customer" status.

---

## Scoring Formulas

**Vendor Priority Score**
```
25% Relationship Fit
+ 20% Estimated Application Volume
+ 15% Average Ticket Size
+ 15% Growth Rate
+ 10% Digital Maturity
+ 10% Financing Whitespace (100 - existing_finance_coverage_pct)
-  5% Vendor Risk
```

**Retention Opportunity Score**
```
30% Working Capital Fit
+ 25% Replacement Timing (higher when replacement window is sooner)
+ 20% Payment Behavior
+ 15% Churn Risk (raises urgency, but triggers soft-touch messaging)
+ 10% Relationship Recency
```

Both formulas use min-max normalization (0-100) on each input before applying
weights, so no single raw-scale field can dominate the score.

---

## Sample Rows

See `vendors.csv`, `vendor_contacts.csv`, `deals.csv`, and
`retention_accounts.csv` directly, or run:
```bash
python3 -c "import pandas as pd; print(pd.read_csv('vendors.csv').head(10))"
```
