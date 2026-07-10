from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
OUT_DIR = BASE_DIR / "data" / "procurement"
RNG = np.random.default_rng(20260707)


COUNTRIES = [
    ("US", "United States", "North America"),
    ("CA", "Canada", "North America"),
    ("MX", "Mexico", "North America"),
    ("DE", "Germany", "Europe"),
    ("FR", "France", "Europe"),
    ("GB", "United Kingdom", "Europe"),
    ("NL", "Netherlands", "Europe"),
    ("PL", "Poland", "Europe"),
    ("IN", "India", "APAC"),
    ("JP", "Japan", "APAC"),
    ("CN", "China", "APAC"),
    ("KR", "South Korea", "APAC"),
    ("SG", "Singapore", "APAC"),
    ("BR", "Brazil", "LATAM"),
    ("CL", "Chile", "LATAM"),
    ("ZA", "South Africa", "MEA"),
    ("AE", "United Arab Emirates", "MEA"),
    ("AU", "Australia", "APAC"),
]

INDUSTRIES = [
    "Industrial Manufacturing",
    "Electronics",
    "Logistics",
    "Chemicals",
    "Professional Services",
    "Cloud & Software",
    "Facilities",
    "Metals & Mining",
    "Packaging",
    "Medical Supplies",
    "Energy Services",
    "Telecommunications",
]

ROOT_CATEGORIES = {
    "Direct Materials": ["Metals", "Electronics", "Chemicals", "Packaging", "Medical Components"],
    "Logistics": ["Parcel", "Freight", "Warehousing", "Fleet", "Customs Brokerage"],
    "Technology": ["Cloud", "Software", "Cybersecurity", "Data Platforms", "Devices"],
    "Facilities": ["Maintenance", "Utilities", "Security", "Construction", "Janitorial"],
    "Professional Services": ["Consulting", "Legal", "Finance", "Engineering", "Temp Labor"],
    "MRO": ["Spare Parts", "Tools", "Industrial Supplies", "Safety", "Calibration"],
}

BUSINESS_UNITS = [
    "Corporate",
    "Manufacturing East",
    "Manufacturing West",
    "Global Supply Chain",
    "Digital",
    "Commercial",
    "R&D",
    "Finance",
    "Operations",
    "Field Services",
    "Healthcare Products",
    "Energy Systems",
]

RISK_TYPES = ["Operational", "Financial", "Compliance", "Cyber", "Geopolitical", "ESG"]
SEVERITIES = ["Low", "Medium", "High", "Critical"]


def _choice(values: list[str], size: int, p: list[float] | None = None) -> np.ndarray:
    return RNG.choice(values, size=size, replace=True, p=p)


def _date_range(start: str = "2022-01-01", end: str = "2026-06-30") -> pd.DatetimeIndex:
    return pd.date_range(start, end, freq="D")


def build_dimensions() -> dict[str, pd.DataFrame]:
    countries = pd.DataFrame(COUNTRIES, columns=["country_id", "country_name", "region"])
    industries = pd.DataFrame({"industry_id": [f"IND-{i:03d}" for i in range(1, len(INDUSTRIES) + 1)], "industry_name": INDUSTRIES})

    cat_rows = []
    counter = 1
    for root, children in ROOT_CATEGORIES.items():
        root_id = f"CAT-{counter:03d}"
        cat_rows.append({"category_id": root_id, "parent_category_id": "", "category_name": root, "category_level": 1, "category_path": root})
        counter += 1
        for child in children:
            child_id = f"CAT-{counter:03d}"
            cat_rows.append(
                {
                    "category_id": child_id,
                    "parent_category_id": root_id,
                    "category_name": child,
                    "category_level": 2,
                    "category_path": f"{root} > {child}",
                }
            )
            counter += 1
    categories = pd.DataFrame(cat_rows)

    business_units = pd.DataFrame(
        {
            "business_unit_id": [f"BU-{i:03d}" for i in range(1, len(BUSINESS_UNITS) + 1)],
            "business_unit_name": BUSINESS_UNITS,
            "executive_owner": [f"Executive {chr(64 + ((i - 1) % 12) + 1)}" for i in range(1, len(BUSINESS_UNITS) + 1)],
        }
    )

    stakeholders = pd.DataFrame(
        {
            "stakeholder_id": [f"STK-{i:04d}" for i in range(1, 121)],
            "stakeholder_name": [f"Stakeholder {i:03d}" for i in range(1, 121)],
            "role": _choice(["Category Manager", "Risk Lead", "Procurement Director", "Finance Partner", "Business Owner"], 120),
            "business_unit_id": _choice(business_units["business_unit_id"].tolist(), 120),
        }
    )
    return {
        "countries": countries,
        "industries": industries,
        "category_hierarchy": categories,
        "business_units": business_units,
        "stakeholders": stakeholders,
    }


def build_vendors(dims: dict[str, pd.DataFrame], n: int = 320) -> tuple[pd.DataFrame, pd.DataFrame]:
    country_ids = dims["countries"]["country_id"].tolist()
    industry_ids = dims["industries"]["industry_id"].tolist()
    category_ids = dims["category_hierarchy"].query("category_level == 2")["category_id"].tolist()
    vendors = pd.DataFrame(
        {
            "vendor_id": [f"VND-{i:05d}" for i in range(1, n + 1)],
            "vendor_name": [f"{prefix} {suffix}" for prefix, suffix in zip(_choice(["Apex", "Nexus", "Vertex", "Summit", "Quantum", "Atlas", "Pioneer", "Helix", "Meridian", "Northstar", "Sterling", "BlueRock"], n), _choice(["Systems", "Logistics", "Materials", "Services", "Technologies", "Industries", "Supply", "Global", "Partners", "Manufacturing"], n))],
            "industry_id": _choice(industry_ids, n),
            "primary_category_id": _choice(category_ids, n),
            "hq_country_id": _choice(country_ids, n, p=[0.30, 0.05, 0.05, 0.08, 0.04, 0.06, 0.03, 0.03, 0.07, 0.04, 0.08, 0.03, 0.03, 0.03, 0.01, 0.02, 0.01, 0.04]),
            "tier": _choice(["Strategic", "Preferred", "Approved", "Tail"], n, p=[0.12, 0.24, 0.44, 0.20]),
            "criticality": _choice(["Low", "Medium", "High", "Mission Critical"], n, p=[0.18, 0.42, 0.30, 0.10]),
            "onboarded_date": pd.to_datetime("2015-01-01") + pd.to_timedelta(RNG.integers(0, 3300, n), unit="D"),
            "employee_count": RNG.lognormal(mean=7.2, sigma=1.0, size=n).astype(int).clip(45, 85000),
            "annual_revenue_usd": RNG.lognormal(mean=18.1, sigma=1.1, size=n).clip(8_000_000, 15_000_000_000),
            "financial_health_score": RNG.normal(72, 14, n).clip(15, 98).round(1),
            "cyber_risk_score": RNG.normal(43, 20, n).clip(5, 98).round(1),
            "esg_score": RNG.normal(68, 15, n).clip(10, 97).round(1),
            "base_risk_score": RNG.normal(48, 18, n).clip(5, 96).round(1),
        }
    )
    vendors["overall_risk_score"] = (
        vendors["base_risk_score"] * 0.38
        + (100 - vendors["financial_health_score"]) * 0.23
        + vendors["cyber_risk_score"] * 0.24
        + (100 - vendors["esg_score"]) * 0.15
    ).round(1)

    loc_rows = []
    for _, vendor in vendors.iterrows():
        loc_count = int(RNG.integers(1, 5))
        for j in range(loc_count):
            country = vendor["hq_country_id"] if j == 0 else RNG.choice(country_ids)
            loc_rows.append(
                {
                    "location_id": f"LOC-{len(loc_rows) + 1:06d}",
                    "vendor_id": vendor["vendor_id"],
                    "country_id": country,
                    "location_type": "HQ" if j == 0 else RNG.choice(["Factory", "Warehouse", "Sales Office", "Service Center"]),
                    "city": f"City {RNG.integers(1, 240):03d}",
                    "is_critical_site": bool(RNG.random() < 0.18),
                }
            )
    locations = pd.DataFrame(loc_rows)
    return vendors, locations


def build_contracts(vendors: pd.DataFrame, dims: dict[str, pd.DataFrame], n: int = 950) -> pd.DataFrame:
    vendor_ids = vendors["vendor_id"].tolist()
    categories = dims["category_hierarchy"].query("category_level == 2")["category_id"].tolist()
    bu_ids = dims["business_units"]["business_unit_id"].tolist()
    stk_ids = dims["stakeholders"]["stakeholder_id"].tolist()
    start_dates = pd.to_datetime("2021-01-01") + pd.to_timedelta(RNG.integers(0, 1500, n), unit="D")
    terms = RNG.choice([12, 24, 36, 48, 60], size=n, p=[0.18, 0.28, 0.31, 0.15, 0.08])
    contracts = pd.DataFrame(
        {
            "contract_id": [f"CTR-{i:06d}" for i in range(1, n + 1)],
            "vendor_id": _choice(vendor_ids, n),
            "category_id": _choice(categories, n),
            "business_unit_id": _choice(bu_ids, n),
            "owner_stakeholder_id": _choice(stk_ids, n),
            "contract_type": _choice(["MSA", "SOW", "Rate Card", "Framework", "Subscription", "Managed Service"], n),
            "start_date": start_dates,
            "term_months": terms,
            "annual_contract_value": RNG.lognormal(mean=13.4, sigma=1.05, size=n).clip(50_000, 18_000_000),
            "auto_renew": RNG.random(n) < 0.42,
            "sla_tier": _choice(["Bronze", "Silver", "Gold", "Platinum"], n, p=[0.18, 0.34, 0.33, 0.15]),
        }
    )
    contracts["end_date"] = contracts["start_date"] + pd.to_timedelta((contracts["term_months"] * 30).astype(int), unit="D")
    contracts["renewal_window_days"] = (contracts["end_date"] - pd.Timestamp("2026-07-01")).dt.days
    return contracts


def build_purchase_orders(contracts: pd.DataFrame, n: int = 25_000) -> pd.DataFrame:
    contract_ids = contracts["contract_id"].tolist()
    contract_lookup = contracts.set_index("contract_id")
    dates = RNG.choice(_date_range(), n)
    po_contracts = _choice(contract_ids, n)
    rows = pd.DataFrame(
        {
            "po_id": [f"PO-{i:08d}" for i in range(1, n + 1)],
            "contract_id": po_contracts,
            "po_date": pd.to_datetime(dates),
            "po_status": _choice(["Open", "Partially Invoiced", "Closed", "On Hold"], n, p=[0.16, 0.22, 0.57, 0.05]),
            "payment_terms_days": RNG.choice([30, 45, 60, 75, 90], n, p=[0.35, 0.20, 0.30, 0.08, 0.07]),
            "line_count": RNG.integers(1, 9, n),
        }
    )
    rows["vendor_id"] = rows["contract_id"].map(contract_lookup["vendor_id"])
    rows["category_id"] = rows["contract_id"].map(contract_lookup["category_id"])
    rows["business_unit_id"] = rows["contract_id"].map(contract_lookup["business_unit_id"])
    rows["po_amount"] = RNG.lognormal(mean=10.45, sigma=1.1, size=n).clip(1_500, 2_800_000)
    return rows


def build_invoices(pos: pd.DataFrame, n: int = 45_000) -> pd.DataFrame:
    po_ids = pos["po_id"].tolist()
    po_lookup = pos.set_index("po_id")
    invoice_pos = _choice(po_ids, n)
    po_dates = pd.to_datetime(pd.Series(invoice_pos).map(po_lookup["po_date"]).to_numpy())
    invoice_dates = po_dates + pd.to_timedelta(RNG.integers(3, 95, n), unit="D")
    invoices = pd.DataFrame(
        {
            "invoice_id": [f"INV-{i:08d}" for i in range(1, n + 1)],
            "po_id": invoice_pos,
            "invoice_date": invoice_dates,
            "invoice_status": _choice(["Approved", "Paid", "Exception", "Disputed", "Pending"], n, p=[0.18, 0.58, 0.08, 0.04, 0.12]),
            "days_late": RNG.choice([0, 0, 0, 0, 5, 12, 25, 45, 80], n),
        }
    )
    invoices["vendor_id"] = invoices["po_id"].map(po_lookup["vendor_id"])
    invoices["category_id"] = invoices["po_id"].map(po_lookup["category_id"])
    invoices["business_unit_id"] = invoices["po_id"].map(po_lookup["business_unit_id"])
    invoices["invoice_amount"] = (invoices["po_id"].map(po_lookup["po_amount"]).to_numpy() * RNG.uniform(0.25, 1.08, n)).clip(500, 2_900_000)
    invoices["paid_date"] = invoices["invoice_date"] + pd.to_timedelta(RNG.integers(10, 90, n) + invoices["days_late"], unit="D")
    invoices["exception_flag"] = invoices["invoice_status"].isin(["Exception", "Disputed"]) | (invoices["days_late"] >= 45)
    return invoices


def build_spend_transactions(invoices: pd.DataFrame, n: int = 80_000) -> pd.DataFrame:
    inv_ids = invoices["invoice_id"].tolist()
    inv_lookup = invoices.set_index("invoice_id")
    tx_invoices = _choice(inv_ids, n)
    spend = pd.DataFrame(
        {
            "transaction_id": [f"TXN-{i:09d}" for i in range(1, n + 1)],
            "invoice_id": tx_invoices,
            "transaction_date": pd.to_datetime(pd.Series(tx_invoices).map(inv_lookup["invoice_date"]).to_numpy()) + pd.to_timedelta(RNG.integers(0, 18, n), unit="D"),
            "gl_account": _choice(["5100 Materials", "5200 Logistics", "5300 Services", "5400 Technology", "5500 Facilities", "5600 MRO"], n),
            "currency": _choice(["USD", "EUR", "GBP", "CAD", "MXN", "JPY"], n, p=[0.62, 0.15, 0.07, 0.06, 0.05, 0.05]),
            "maverick_spend_flag": RNG.random(n) < 0.065,
        }
    )
    spend["vendor_id"] = spend["invoice_id"].map(inv_lookup["vendor_id"])
    spend["category_id"] = spend["invoice_id"].map(inv_lookup["category_id"])
    spend["business_unit_id"] = spend["invoice_id"].map(inv_lookup["business_unit_id"])
    spend["spend_amount_usd"] = (spend["invoice_id"].map(inv_lookup["invoice_amount"]).to_numpy() * RNG.uniform(0.08, 0.55, n)).clip(100, 1_100_000)
    return spend


def build_risk_sidecars(vendors: pd.DataFrame) -> dict[str, pd.DataFrame]:
    vendor_ids = vendors["vendor_id"].tolist()
    event_count = 2600
    risk = pd.DataFrame(
        {
            "risk_event_id": [f"RISK-{i:07d}" for i in range(1, event_count + 1)],
            "vendor_id": _choice(vendor_ids, event_count),
            "event_date": RNG.choice(_date_range("2022-01-01", "2026-06-30"), event_count),
            "risk_type": _choice(RISK_TYPES, event_count),
            "severity": _choice(SEVERITIES, event_count, p=[0.42, 0.34, 0.18, 0.06]),
            "status": _choice(["Open", "Monitoring", "Mitigated", "Closed"], event_count, p=[0.18, 0.27, 0.25, 0.30]),
        }
    )
    severity_map = {"Low": 20, "Medium": 45, "High": 72, "Critical": 92}
    risk["risk_score_impact"] = risk["severity"].map(severity_map) + RNG.normal(0, 6, event_count)
    risk["description"] = risk["risk_type"] + " event - " + risk["severity"] + " severity"

    cyber_count = 900
    cyber = pd.DataFrame(
        {
            "cyber_incident_id": [f"CYB-{i:07d}" for i in range(1, cyber_count + 1)],
            "vendor_id": _choice(vendor_ids, cyber_count),
            "incident_date": RNG.choice(_date_range("2022-01-01", "2026-06-30"), cyber_count),
            "incident_type": _choice(["Phishing", "Ransomware", "Data Exposure", "Third-Party Breach", "Vulnerability", "Access Control"], cyber_count),
            "severity": _choice(SEVERITIES, cyber_count, p=[0.36, 0.38, 0.20, 0.06]),
            "days_to_resolve": RNG.integers(1, 95, cyber_count),
        }
    )
    cyber["material_impact"] = (cyber["severity"].isin(["High", "Critical"])) & (cyber["days_to_resolve"] > 20)

    compliance_count = 1400
    compliance = pd.DataFrame(
        {
            "finding_id": [f"CMP-{i:07d}" for i in range(1, compliance_count + 1)],
            "vendor_id": _choice(vendor_ids, compliance_count),
            "finding_date": RNG.choice(_date_range("2022-01-01", "2026-06-30"), compliance_count),
            "finding_type": _choice(["SOC2 Gap", "Insurance Expired", "Policy Exception", "Sanctions Review", "Data Processing Addendum", "Audit Finding"], compliance_count),
            "severity": _choice(SEVERITIES, compliance_count, p=[0.44, 0.34, 0.17, 0.05]),
            "open_flag": RNG.random(compliance_count) < 0.38,
        }
    )

    months = pd.date_range("2022-01-01", "2026-06-01", freq="MS")
    perf_rows = []
    fin_rows = []
    esg_rows = []
    for vendor in vendor_ids:
        base_vendor = vendors.loc[vendors["vendor_id"] == vendor].iloc[0]
        for month in months:
            perf_rows.append(
                {
                    "vendor_id": vendor,
                    "month": month,
                    "on_time_delivery_pct": np.clip(RNG.normal(90 - base_vendor["overall_risk_score"] / 20, 7), 45, 99.8),
                    "quality_ppm": np.clip(RNG.lognormal(5.1 + base_vendor["overall_risk_score"] / 150, 0.55), 10, 2800),
                    "sla_attainment_pct": np.clip(RNG.normal(92 - base_vendor["overall_risk_score"] / 18, 6), 55, 100),
                }
            )
            esg_rows.append(
                {
                    "vendor_id": vendor,
                    "month": month,
                    "environment_score": np.clip(RNG.normal(base_vendor["esg_score"], 7), 5, 100),
                    "labor_score": np.clip(RNG.normal(base_vendor["esg_score"], 9), 5, 100),
                    "governance_score": np.clip(RNG.normal(base_vendor["esg_score"], 8), 5, 100),
                }
            )
        for quarter in pd.date_range("2022-03-31", "2026-06-30", freq="Q"):
            revenue = base_vendor["annual_revenue_usd"] / 4 * RNG.uniform(0.78, 1.24)
            debt = revenue * RNG.uniform(0.15, 1.1)
            cash = revenue * RNG.uniform(0.04, 0.45)
            fin_rows.append(
                {
                    "vendor_id": vendor,
                    "quarter_end": quarter,
                    "revenue_usd": revenue,
                    "ebitda_margin_pct": np.clip(RNG.normal(14, 7), -8, 38),
                    "debt_to_ebitda": np.clip(debt / max(revenue * 0.14, 1), 0.1, 9.5),
                    "cash_ratio": np.clip(cash / max(debt, 1), 0.02, 3.5),
                }
            )

    news_count = 1600
    news = pd.DataFrame(
        {
            "news_event_id": [f"NEWS-{i:07d}" for i in range(1, news_count + 1)],
            "vendor_id": _choice(vendor_ids, news_count),
            "event_date": RNG.choice(_date_range("2022-01-01", "2026-06-30"), news_count),
            "headline": _choice(["Capacity expansion", "Labor disruption", "Leadership change", "Regulatory review", "Cyber disclosure", "New sustainability target", "Credit outlook change", "Plant outage"], news_count),
            "sentiment": _choice(["Positive", "Neutral", "Negative"], news_count, p=[0.28, 0.46, 0.26]),
        }
    )

    return {
        "risk_events": risk,
        "cyber_incidents": cyber,
        "compliance_findings": compliance,
        "performance_kpis": pd.DataFrame(perf_rows),
        "delivery_metrics": pd.DataFrame(perf_rows)[["vendor_id", "month", "on_time_delivery_pct", "quality_ppm"]],
        "esg_scores": pd.DataFrame(esg_rows),
        "financial_statements": pd.DataFrame(fin_rows),
        "news_events": news,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dims = build_dimensions()
    vendors, locations = build_vendors(dims)
    contracts = build_contracts(vendors, dims)
    pos = build_purchase_orders(contracts)
    invoices = build_invoices(pos)
    spend = build_spend_transactions(invoices)
    sidecars = build_risk_sidecars(vendors)

    tables = {
        **dims,
        "vendor_master": vendors,
        "supplier_locations": locations,
        "contracts": contracts,
        "purchase_orders": pos,
        "invoices": invoices,
        "spend_transactions": spend,
        **sidecars,
    }
    for name, df in tables.items():
        df.to_csv(OUT_DIR / f"{name}.csv", index=False)
        print(f"{name}.csv {len(df):,} rows x {len(df.columns)} cols")


if __name__ == "__main__":
    main()
