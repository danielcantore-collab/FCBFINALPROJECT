"""
Synthetic dataset generator for the Al-Powered Vendor-to-Deal Intelligence Platform.
All data is fully synthetic. No real vendors, customers, contacts, or financial
records are used or referenced.
"""
import numpy as np
import pandas as pd
from datetime import date, timedelta

rng = np.random.default_rng(42)

# ---------------------------------------------------------------------------
# Reference lists
# ---------------------------------------------------------------------------
SEGMENTS = [
    "Specialty Vehicles", "Transportation", "Construction", "Municipal Equipment",
    "Warehouse Automation", "Material Handling", "Medical Equipment", "Manufacturing",
]
REGIONS = ["Northeast", "Southeast", "Midwest", "Southwest", "West"]
STATES_BY_REGION = {
    "Northeast": ["MA", "NY", "NJ", "CT", "PA"],
    "Southeast": ["FL", "GA", "NC", "SC", "VA"],
    "Midwest": ["OH", "IL", "MI", "WI", "IN"],
    "Southwest": ["TX", "AZ", "NM", "OK"],
    "West": ["CA", "WA", "OR", "CO"],
}
CUSTOMER_BASE_TYPES = ["SMB", "Municipal", "Middle Market"]
CREDIT_BANDS = ["620-659", "660-679", "680-719", "720-759", "760+"]
STRUCTURES = ["FMV Lease", "$1 Buyout", "Loan", "Working Capital"]
TITLES = ["VP Sales", "Sales Director", "Owner", "General Manager", "Finance Manager", "CEO"]
CHANNELS = ["Email", "Phone", "In-Person"]
REL_STAGES = ["New Prospect", "Warm", "Negotiating", "Active"]
FIRST_NAMES = ["Jamie", "Alex", "Morgan", "Taylor", "Jordan", "Casey", "Riley", "Sam",
               "Drew", "Cameron", "Reese", "Quinn", "Avery", "Parker", "Hayden", "Rowan"]
LAST_NAMES = ["Carter", "Bennett", "Foster", "Coleman", "Hayes", "Mitchell", "Reyes",
              "Sullivan", "Price", "Nguyen", "Patel", "Kramer", "Ellis", "Warren", "Doyle"]
VENDOR_NAME_PARTS_1 = ["NorthStar", "Summit", "Ironclad", "BlueRidge", "Atlas", "Meridian",
                       "Cascade", "Granite", "Pioneer", "Vanguard", "Redwood", "Horizon",
                       "Anchor", "Keystone", "Sterling", "Frontier", "Beacon", "Union"]
VENDOR_NAME_PARTS_2 = {
    "Specialty Vehicles": ["Specialty Vehicles", "Fleet Solutions", "Custom Vehicles"],
    "Transportation": ["Transport Group", "Logistics Fleet", "Freight Systems"],
    "Construction": ["Construction Equip.", "Site Solutions", "Builders Supply"],
    "Municipal Equipment": ["Municipal Systems", "Public Works Supply", "Civic Equipment"],
    "Warehouse Automation": ["Automation Systems", "Robotics Solutions", "Warehouse Tech"],
    "Material Handling": ["Material Handling Co.", "Lift Systems", "Handling Solutions"],
    "Medical Equipment": ["Medical Systems", "Health Equipment", "Diagnostic Supply"],
    "Manufacturing": ["Manufacturing Group", "Industrial Systems", "Fabrication Co."],
}
PAIN_POINTS = [
    "Customers abandon purchases due to cash-flow limitations",
    "Sales cycle slows down waiting on financing approval",
    "Limited visibility into financing application status",
    "Customers ask for flexible terms we cannot offer in-house",
    "Competitors' financing partners respond faster",
    "No co-branded marketing materials for financing offers",
]
EMAIL_ANGLES = [
    "Help close more deals with fast financing options",
    "Introduce real-time application status tracking",
    "Offer a co-branded financing page to boost conversion",
    "Highlight FMV lease and $1 buyout flexibility",
    "Share working capital options for repeat customers",
]
PLAYS = [
    "Co-branded financing page", "Dedicated vendor dashboard rollout",
    "Working capital cross-sell", "Digital application onboarding",
    "Competitive displacement outreach",
]
NEXT_ACTIONS_VENDOR = [
    "Send vendor partnership pitch", "Schedule discovery call",
    "Share ROI case study", "Introduce relationship manager",
]
EQUIPMENT_DESC = {
    "Specialty Vehicles": ["utility bucket truck", "mobile command vehicle", "custom trailer"],
    "Transportation": ["semi-tractor", "refrigerated trailer", "delivery van fleet"],
    "Construction": ["excavator", "skid steer loader", "concrete mixer truck"],
    "Municipal Equipment": ["street sweeper", "snow plow truck", "waste collection truck"],
    "Warehouse Automation": ["automated guided vehicle", "conveyor system", "robotic picker"],
    "Material Handling": ["forklift", "reach truck", "pallet jack fleet"],
    "Medical Equipment": ["MRI machine", "mobile diagnostic unit", "surgical equipment"],
    "Manufacturing": ["CNC machine", "industrial press", "packaging line"],
}
RISK_NOTES = [
    "Strong collateral, moderate cyclicality", "Stable revenue history, low volatility",
    "New entity, limited operating history", "High collateral strength, low industry risk",
    "Moderate leverage, adequate cash flow", "Seasonal revenue pattern noted",
]
CUSTOMER_NAME_PARTS = ["Seacoast", "Lakeside", "Cornerstone", "Timberline", "Harborview",
                       "Ridgeline", "Prairie", "Coastal", "Highland", "Riverside"]
NEXT_NEED = [
    "Trailer expansion", "Fleet replacement cycle", "Second location equipment",
    "Warehouse automation upgrade", "Seasonal equipment add-on", "Vehicle refresh",
]
RETENTION_OFFERS = [
    "Working capital + trailer financing", "Equipment refresh loan",
    "Working capital line increase", "Repeat equipment lease renewal",
]
RETENTION_ACTIONS = [
    "Relationship manager call within 14 days", "Send renewal offer email",
    "Schedule equipment lifecycle review", "Flag for proactive outreach",
]

today = date(2026, 7, 1)

# ---------------------------------------------------------------------------
# 1. vendors.csv
# ---------------------------------------------------------------------------
n_vendors = 100
vendor_ids = [f"V-{1001 + i}" for i in range(n_vendors)]
vendor_rows = []
for i, vid in enumerate(vendor_ids):
    segment = rng.choice(SEGMENTS)
    region = rng.choice(REGIONS)
    state = rng.choice(STATES_BY_REGION[region])
    name = f"{rng.choice(VENDOR_NAME_PARTS_1)} {rng.choice(VENDOR_NAME_PARTS_2[segment])}"

    annual_equipment_sales = int(rng.uniform(2_000_000, 90_000_000))
    estimated_units_sold_yearly = int(rng.uniform(20, 600))
    avg_equipment_ticket = int(annual_equipment_sales / max(estimated_units_sold_yearly, 1) * rng.uniform(0.7, 1.1))
    growth_rate_pct = round(rng.uniform(-5, 35), 1)
    digital_maturity_score = int(rng.uniform(15, 99))
    current_financing_partner_known = bool(rng.random() < 0.55)
    existing_finance_coverage_pct = int(rng.uniform(5, 95))
    website_has_financing_page = bool(rng.random() < 0.4)
    linkedin_employee_count = int(rng.uniform(8, 900))
    years_in_business = int(rng.uniform(2, 60))
    customer_base_type = rng.choice(CUSTOMER_BASE_TYPES, p=[0.55, 0.15, 0.30])
    estimated_monthly_applications = int(rng.uniform(3, 80))
    expected_approval_rate_pct = int(rng.uniform(45, 92))
    expected_yield_pct = round(rng.uniform(5.5, 11.5), 2)
    vendor_risk_score = int(rng.uniform(5, 80))
    relationship_fit_score = int(rng.uniform(20, 99))

    financing_whitespace = 100 - existing_finance_coverage_pct
    vendor_priority_score = round(
        0.25 * relationship_fit_score
        + 0.20 * min(estimated_monthly_applications, 100)
        + 0.15 * min(avg_equipment_ticket / 3000, 100)
        + 0.15 * min(max(growth_rate_pct, 0) * 3, 100)
        + 0.10 * digital_maturity_score
        + 0.10 * financing_whitespace
        - 0.05 * vendor_risk_score,
        1,
    )
    vendor_priority_score = float(np.clip(vendor_priority_score, 0, 100))

    recommended_play = rng.choice(PLAYS)
    next_best_action = rng.choice(NEXT_ACTIONS_VENDOR)

    vendor_rows.append(dict(
        vendor_id=vid, vendor_name=name, equipment_segment=segment, region=region, state=state,
        annual_equipment_sales=annual_equipment_sales, estimated_units_sold_yearly=estimated_units_sold_yearly,
        avg_equipment_ticket=avg_equipment_ticket, growth_rate_pct=growth_rate_pct,
        digital_maturity_score=digital_maturity_score,
        current_financing_partner_known=current_financing_partner_known,
        existing_finance_coverage_pct=existing_finance_coverage_pct,
        website_has_financing_page=website_has_financing_page,
        linkedin_employee_count=linkedin_employee_count, years_in_business=years_in_business,
        customer_base_type=customer_base_type, estimated_monthly_applications=estimated_monthly_applications,
        expected_approval_rate_pct=expected_approval_rate_pct, expected_yield_pct=expected_yield_pct,
        vendor_risk_score=vendor_risk_score, relationship_fit_score=relationship_fit_score,
        vendor_priority_score=vendor_priority_score, recommended_play=recommended_play,
        next_best_action=next_best_action,
    ))

vendors = pd.DataFrame(vendor_rows)
vendors.to_csv("/home/claude/project/vendors.csv", index=False)

# ---------------------------------------------------------------------------
# 2. vendor_contacts.csv
# ---------------------------------------------------------------------------
contact_rows = []
contact_counter = 9001
for vid in vendor_ids:
    n_contacts = rng.integers(1, 4)
    for _ in range(n_contacts):
        cname = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        days_ago = int(rng.integers(0, 120))
        last_touch = today - timedelta(days=days_ago)
        contact_rows.append(dict(
            contact_id=f"C-{contact_counter}", vendor_id=vid, contact_name=cname,
            title=rng.choice(TITLES), email=f"synthetic{contact_counter}@example.com",
            phone=f"555-{rng.integers(1000, 9999)}", preferred_channel=rng.choice(CHANNELS),
            last_touch_date=last_touch.isoformat(), relationship_stage=rng.choice(REL_STAGES),
            pain_point=rng.choice(PAIN_POINTS), suggested_email_angle=rng.choice(EMAIL_ANGLES),
        ))
        contact_counter += 1

vendor_contacts = pd.DataFrame(contact_rows)
vendor_contacts.to_csv("/home/claude/project/vendor_contacts.csv", index=False)

# ---------------------------------------------------------------------------
# 3. deals.csv
# ---------------------------------------------------------------------------
n_deals = 500
deal_rows = []
customer_ids_used = []
for i in range(n_deals):
    vid = rng.choice(vendor_ids)
    vendor_row = vendors.loc[vendors.vendor_id == vid].iloc[0]
    segment = vendor_row.equipment_segment
    cust_id = f"CU-{7001 + i}"
    customer_ids_used.append(cust_id)

    deal_size = int(rng.uniform(15000, 2_500_000))
    credit_band = rng.choice(CREDIT_BANDS)
    time_in_business = int(rng.uniform(1, 45))
    annual_revenue = int(rng.uniform(300_000, 60_000_000))
    industry_risk_score = int(rng.uniform(10, 85))
    collateral_strength_score = int(rng.uniform(20, 98))
    requested_term = int(rng.choice([24, 36, 48, 60, 72, 84]))

    credit_mid = {"620-659": 640, "660-679": 670, "680-719": 700, "720-759": 740, "760+": 780}[credit_band]
    approval_probability = (
        30
        + 0.25 * collateral_strength_score
        - 0.20 * industry_risk_score
        + 0.05 * (credit_mid - 620)
        + 0.3 * min(time_in_business, 20)
        - (deal_size / 100000)
    )
    approval_probability = float(np.clip(approval_probability, 5, 97))

    if vendor_row.customer_base_type == "Municipal":
        structure = rng.choice(["Loan", "Working Capital"], p=[0.7, 0.3])
    elif collateral_strength_score > 70:
        structure = rng.choice(["FMV Lease", "$1 Buyout"], p=[0.5, 0.5])
    else:
        structure = rng.choice(STRUCTURES)

    recommended_rate = round(6.0 + (100 - collateral_strength_score) * 0.03 + industry_risk_score * 0.02, 2)
    expected_margin = int(deal_size * rng.uniform(0.03, 0.11))
    human_review_required = bool(deal_size > 500_000 or time_in_business < 3 or industry_risk_score > 65)

    deal_rows.append(dict(
        deal_id=f"D-{5001 + i}", vendor_id=vid, customer_id=cust_id, equipment_segment=segment,
        equipment_description=rng.choice(EQUIPMENT_DESC[segment]), deal_size=deal_size,
        customer_credit_score_band=credit_band, time_in_business_years=time_in_business,
        annual_revenue=annual_revenue, industry_risk_score=industry_risk_score,
        collateral_strength_score=collateral_strength_score, requested_term_months=requested_term,
        recommended_structure=structure, approval_probability_pct=round(approval_probability, 1),
        recommended_rate_pct=recommended_rate, expected_margin=expected_margin,
        risk_notes=rng.choice(RISK_NOTES), human_review_required=human_review_required,
    ))

deals = pd.DataFrame(deal_rows)
deals.to_csv("/home/claude/project/deals.csv", index=False)

# ---------------------------------------------------------------------------
# 4. retention_accounts.csv
# ---------------------------------------------------------------------------
n_retention = 300
retention_source = deals.sample(n=n_retention, replace=False, random_state=42).reset_index(drop=True)
retention_rows = []
for i, row in retention_source.iterrows():
    months_since_funding = int(rng.uniform(3, 48))
    equipment_lifecycle_months = int(rng.choice([36, 48, 60, 72, 84]))
    remaining_lifecycle = max(equipment_lifecycle_months - months_since_funding, 1)
    estimated_replacement_window_days = int(remaining_lifecycle * 30 * rng.uniform(0.6, 1.1))
    payment_behavior_score = int(rng.uniform(40, 99))
    remaining_balance = int(row.deal_size * max(0.1, 1 - months_since_funding / equipment_lifecycle_months))
    working_capital_fit_score = int(rng.uniform(20, 95))
    churn_risk_score = int(rng.uniform(3, 70))

    vendor_row = vendors.loc[vendors.vendor_id == row.vendor_id].iloc[0]

    retention_rows.append(dict(
        customer_id=row.customer_id, customer_name=f"{rng.choice(CUSTOMER_NAME_PARTS)} "
                    f"{rng.choice(['Logistics','Group','Services','Industries','Partners','Enterprises'])}",
        current_product=rng.choice(["Equipment Loan", "FMV Lease", "$1 Buyout", "Working Capital"]),
        original_vendor_id=row.vendor_id, industry=row.equipment_segment,
        original_deal_date=(today - timedelta(days=months_since_funding * 30)).isoformat(),
        months_since_funding=months_since_funding, payment_behavior_score=payment_behavior_score,
        remaining_balance=remaining_balance, equipment_lifecycle_months=equipment_lifecycle_months,
        estimated_replacement_window_days=estimated_replacement_window_days,
        working_capital_fit_score=working_capital_fit_score, churn_risk_score=churn_risk_score,
        next_need_prediction=rng.choice(NEXT_NEED), recommended_offer=rng.choice(RETENTION_OFFERS),
        next_best_action=rng.choice(RETENTION_ACTIONS),
    ))

retention_accounts = pd.DataFrame(retention_rows)
retention_accounts.to_csv("/home/claude/project/retention_accounts.csv", index=False)

print("vendors:", vendors.shape)
print("vendor_contacts:", vendor_contacts.shape)
print("deals:", deals.shape)
print("retention_accounts:", retention_accounts.shape)
