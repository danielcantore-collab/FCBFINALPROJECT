# pyright: reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownParameterType=false
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any, Optional

import altair as alt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from components.procurement_dashboards import render_procurement_analytics_page


from components.deal_summary import render_deal_summary
from components.outreach_email import render_outreach_email_page
from components.retention import render_retention_page
from components.retention_outreach import render_outreach_studio, render_retention_working_capital
from components.ui_helpers import render_kpi_card, render_page_header
from components.vendor_intelligence import render_vendor_intelligence
from components.walkthrough import show_walkthrough
from components.working_capital import render_working_capital_page
from deal_structuring_simulator import DealInput, recommend_deal_structure
from market_news import generate_market_pulse_bullets
from utils.saved_deals import load_saved_deals, save_deal

st.set_page_config(page_title="Equipment Finance Platform", layout="wide")
BASE_DIR = Path(__file__).resolve().parent

CUSTOM_CSS = """
<style>
:root { color-scheme: light; }
html, body, [data-testid="stAppViewContainer"] {
  background: #f5f7fa;
  color: #111827;
}
[data-testid="stHeader"] {
  background: rgba(255, 255, 255, 0.8);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid #e5e7eb;
}
section[data-testid="stSidebar"] {
  background: #0f172a;
  color: #f8fafc;
  border-right: 1px solid #1e293b;
}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] .stMarkdown,
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"],
section[data-testid="stSidebar"] .st-emotion-cache-1r6slb0,
section[data-testid="stSidebar"] .st-emotion-cache-1wmy9hl {
  color: #f8fafc;
}
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
section[data-testid="stSidebar"] small {
  color: #cbd5e1;
}
section[data-testid="stSidebar"] input,
section[data-testid="stSidebar"] textarea,
section[data-testid="stSidebar"] [data-baseweb="select"] * {
  color: #111827;
}
section[data-testid="stSidebar"] .stRadio label p,
section[data-testid="stSidebar"] .stCheckbox label p {
  color: #f8fafc;
}
input, textarea, [data-baseweb="input"] input, [data-baseweb="textarea"] textarea {
  background: #ffffff;
  color: #111827;
}
div[data-testid="stMetric"] {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 14px 16px;
  box-shadow: 0 8px 20px rgba(15, 23, 42, 0.04);
}
div[data-testid="stMetricLabel"] { color: #64748b; font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.08em; }
div[data-testid="stMetricValue"] { color: #111827; font-size: 1.15rem; font-weight: 700; }
div[data-testid="stDataFrame"] {
  border: 1px solid #e5e7eb;
  border-radius: 14px;
  overflow: hidden;
  box-shadow: 0 8px 20px rgba(15, 23, 42, 0.04);
}
div[data-testid="stDataFrame"] th { background: #f8fafc; color: #334155; }
div[data-testid="stDataFrame"] td { background: #ffffff; color: #0f172a; }
.stButton > button, .stDownloadButton > button {
  border-radius: 999px;
  border: 1px solid #d97706;
  background: linear-gradient(90deg, #d97706 0%, #f59e0b 100%);
  color: #fff;
  font-weight: 600;
  padding: 0.58rem 1rem;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: #b45309;
  box-shadow: 0 8px 18px rgba(217, 119, 6, 0.16);
}
.page-header { margin-bottom: 1rem; }
.page-title { font-size: 1.55rem; font-weight: 700; color: #0f172a; line-height: 1.2; }
.page-subtitle { font-size: 0.95rem; color: #64748b; margin-top: 0.25rem; }
.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  align-self: flex-start;
  padding: 0.48rem 0.7rem;
  border-radius: 999px;
  background: #eff6ff;
  color: #1d4ed8;
  font-size: 0.8rem;
  font-weight: 600;
  float: right;
}
.status-dot {
  width: 8px; height: 8px; border-radius: 50%; background: #16a34a; display: inline-block;
}
.kpi-card {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 1rem 1.05rem;
  box-shadow: 0 8px 18px rgba(15, 23, 42, 0.04);
  margin-bottom: 0.85rem;
}
.kpi-card.blue { border-left: 4px solid #1d4ed8; }
.kpi-card.amber { border-left: 4px solid #d97706; }
.kpi-card.green { border-left: 4px solid #16a34a; }
.kpi-card.red { border-left: 4px solid #dc2626; }
.kpi-label { font-size: 0.72rem; color: #64748b; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 0.25rem; }
.kpi-value { font-size: 1.3rem; font-weight: 700; color: #111827; }
.kpi-detail { margin-top: 0.28rem; font-size: 0.84rem; color: #475569; }
.card {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 1rem 1.05rem;
  box-shadow: 0 8px 20px rgba(15, 23, 42, 0.04);
}
.section-heading {
  font-size: 0.86rem; font-weight: 700; color: #334155; text-transform: uppercase; letter-spacing: 0.08em; margin: 0.6rem 0 0.45rem;
}
.badge {
  display: inline-block;
  padding: 0.3rem 0.6rem;
  border-radius: 999px;
  font-size: 0.74rem;
  font-weight: 600;
  background: #eff6ff;
  color: #1d4ed8;
}
.badge.positive { background: #ecfdf3; color: #16a34a; }
.badge.risk { background: #fef2f2; color: #dc2626; }
.badge.amber { background: #fffbeb; color: #b45309; }
.audit-shell {
  background: #111827; color: #f8fafc; border-radius: 12px; padding: 0.8rem 0.9rem; font-family: monospace; font-size: 0.78rem; line-height: 1.45; max-height: 260px; overflow-y: auto;
}
.walkthrough-overlay { margin-bottom: 1rem; }
.walkthrough-card { background: #ffffff; color: #111827; border: 1px solid #e5e7eb; border-radius: 16px; padding: 1rem 1.05rem; box-shadow: 0 8px 20px rgba(15, 23, 42, 0.04); }
.sidebar-brand {
  background: #111827;
  border: 1px solid #334155;
  border-radius: 16px;
  padding: 0.8rem 0.9rem;
  margin-bottom: 0.7rem;
}
.market-news-card {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 1rem 1.05rem;
  box-shadow: 0 8px 20px rgba(15, 23, 42, 0.04);
}
.market-news-list {
  margin: 0.6rem 0 0;
  padding-left: 1.15rem;
  color: #334155;
}
.market-news-list li {
  margin: 0.45rem 0;
  line-height: 1.45;
}
.disclaimer-card {
  background: #fff7ed;
  border: 1px solid #fed7aa;
  border-left: 4px solid #d97706;
  border-radius: 14px;
  color: #7c2d12;
  font-size: 0.88rem;
  line-height: 1.45;
  padding: 0.72rem 0.9rem;
  margin: 0 0 1rem;
}
.formula-list {
  color: #334155;
  line-height: 1.55;
  margin: 0.35rem 0 0;
  padding-left: 1.1rem;
}
.proxy-note {
  color: #64748b;
  font-size: 0.82rem;
  line-height: 1.45;
  margin: 0.15rem 0 0.75rem;
}
.insight-card {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 14px;
  padding: 0.8rem 0.9rem;
  color: #334155;
  line-height: 1.45;
  margin-bottom: 0.75rem;
}
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

ENTERPRISE_CSS = """
<style>
html, body, [data-testid="stAppViewContainer"] {
  background:
    radial-gradient(circle at 18% 0%, rgba(47, 109, 246, 0.18), transparent 28%),
    linear-gradient(135deg, #0b0f19 0%, #111827 55%, #0f172a 100%);
}
[data-testid="stHeader"] {
  background: rgba(11, 15, 25, 0.78);
  border-bottom: 1px solid rgba(148, 163, 184, 0.22);
}
.block-container {
  padding-top: 1.55rem;
  padding-bottom: 3rem;
  max-width: 1480px;
}
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0b0f19 0%, #111827 100%);
  border-right: 1px solid rgba(148, 163, 184, 0.18);
}
.sidebar-brand {
  background: linear-gradient(135deg, rgba(47,109,246,0.18), rgba(32,201,151,0.08));
  border: 1px solid rgba(148, 163, 184, 0.24);
  box-shadow: 0 18px 38px rgba(0, 0, 0, 0.22);
}
.page-header {
  background: rgba(255,255,255,0.94);
  border: 1px solid rgba(226, 232, 240, 0.9);
  border-radius: 18px;
  padding: 1.05rem 1.15rem;
  box-shadow: 0 18px 40px rgba(2, 6, 23, 0.18);
}
.page-title {
  font-size: 1.72rem;
  color: #0b1220;
}
.page-subtitle { color: #475569; }
.status-pill {
  background: rgba(239, 246, 255, 0.96);
  border: 1px solid #bfdbfe;
  color: #1d4ed8;
  box-shadow: 0 12px 26px rgba(29, 78, 216, 0.14);
}
.kpi-card, .card, .market-news-card, div[data-testid="stMetric"], .walkthrough-card, .insight-card {
  background: rgba(255,255,255,0.96);
  border-color: rgba(226,232,240,0.92);
  box-shadow: 0 18px 42px rgba(2, 6, 23, 0.18);
}
.kpi-card {
  min-height: 118px;
}
.kpi-card:hover, .card:hover {
  transform: translateY(-1px);
  box-shadow: 0 22px 48px rgba(2, 6, 23, 0.22);
}
.section-heading {
  color: #dbeafe;
  margin-top: 1rem;
}
.proxy-note {
  color: #cbd5e1;
  background: rgba(15, 23, 42, 0.64);
  border: 1px solid rgba(148, 163, 184, 0.22);
  border-radius: 14px;
  padding: 0.72rem 0.85rem;
}
.disclaimer-card {
  background: rgba(255, 247, 237, 0.96);
  box-shadow: 0 14px 34px rgba(124, 45, 18, 0.12);
}
div[data-testid="stDataFrame"] {
  border-radius: 16px;
  box-shadow: 0 18px 42px rgba(2, 6, 23, 0.16);
}
.stTabs [data-baseweb="tab-list"] {
  gap: 0.45rem;
  background: rgba(15, 23, 42, 0.52);
  border: 1px solid rgba(148, 163, 184, 0.18);
  border-radius: 999px;
  padding: 0.35rem;
}
.stTabs [data-baseweb="tab"] {
  border-radius: 999px;
  color: #cbd5e1;
  font-weight: 650;
}
.stTabs [aria-selected="true"] {
  background: #ffffff;
  color: #111827;
}
[data-testid="stWidgetLabel"] p,
.stMultiSelect label p,
.stSelectbox label p,
.stSlider label p,
.stRadio label p {
  color: #e5e7eb;
  font-weight: 650;
}
[data-baseweb="select"] > div,
[data-baseweb="input"] > div,
[data-baseweb="textarea"] {
  border-radius: 12px;
}
.audit-shell {
  background: rgba(2, 6, 23, 0.78);
  border: 1px solid rgba(148, 163, 184, 0.18);
}
</style>
"""

st.markdown(ENTERPRISE_CSS, unsafe_allow_html=True)

if "benchmark_scenarios" not in st.session_state:
    st.session_state.benchmark_scenarios = []
if "audit_log" not in st.session_state:
    st.session_state.audit_log = [
        "[14:02:01] SYSTEM: SEC-3 compliance sweep cleared.",
        "[14:03:14] SYSTEM: Vendor pipeline snapshot synchronized.",
        "[14:05:22] SYSTEM: Underwriting workspace online.",
    ]
if "current_page" not in st.session_state:
    st.session_state.current_page = "Home"
elif st.session_state.current_page == "Command Center":
    st.session_state.current_page = "Home"
if "delta_analysis" not in st.session_state:
    st.session_state.delta_analysis = None
if "construction_signal" not in st.session_state:
    st.session_state.construction_signal = False
if "industrial_signal" not in st.session_state:
    st.session_state.industrial_signal = False
if "specialty_signal" not in st.session_state:
    st.session_state.specialty_signal = False
if "zoning_signal" not in st.session_state:
    st.session_state.zoning_signal = False
if "focus_region" not in st.session_state:
    st.session_state.focus_region = "National"
if "focus_segment" not in st.session_state:
    st.session_state.focus_segment = "All"
if "macro_snapshot" not in st.session_state:
    st.session_state.macro_snapshot = (0, 0, 0, 0, 0)
if "role" not in st.session_state:
    st.session_state.role = "rep"
if "walkthrough_active" not in st.session_state:
    st.session_state.walkthrough_active = False
if "walkthrough_step" not in st.session_state:
    st.session_state.walkthrough_step = 0
if "current_deal" not in st.session_state:
    st.session_state.current_deal = None
if "selected_deal_choice" not in st.session_state:
    st.session_state.selected_deal_choice = ""


@st.cache_data(show_spinner=False)
def load_vendors() -> pd.DataFrame:
    try:
        return pd.read_csv(BASE_DIR / "ranked_vendors.csv")
    except FileNotFoundError:
        return pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_retention() -> pd.DataFrame:
    try:
        return pd.read_csv(BASE_DIR / "top30_retention_outreach.csv")
    except FileNotFoundError:
        return pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_retention_accounts() -> pd.DataFrame:
    try:
        return pd.read_csv(BASE_DIR / "retention_accounts.csv")
    except FileNotFoundError:
        return pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_deals() -> pd.DataFrame:
    try:
        return pd.read_csv(BASE_DIR / "deals.csv")
    except FileNotFoundError:
        return pd.DataFrame()


@st.cache_data(show_spinner=False)
def load_vendor_contacts() -> pd.DataFrame:
    try:
        return pd.read_csv(BASE_DIR / "vendor_contacts.csv")
    except FileNotFoundError:
        return pd.DataFrame()


def log_event(message: str) -> None:
    timestamp = datetime.now().strftime("%H:%M:%S")
    st.session_state.audit_log.append(f"[{timestamp}] {message}")
    if len(st.session_state.audit_log) > 10:
        st.session_state.audit_log = st.session_state.audit_log[-10:]


def risk_grade(approval_probability: int) -> str:
    if approval_probability >= 90:
        return "AA-"
    if approval_probability >= 82:
        return "A+"
    if approval_probability >= 74:
        return "A-"
    if approval_probability >= 66:
        return "BBB+"
    if approval_probability >= 58:
        return "BB+"
    return "C3"


def apply_macro_stress(vendors: pd.DataFrame) -> pd.DataFrame:
    penalty = (
        st.session_state.manufacturing_shock * 0.85
        + st.session_state.construction_slowdown * 0.7
        + st.session_state.industrial_slowdown * 0.6
        + st.session_state.ag_pressure * 0.55
        + st.session_state.specialty_volatility * 0.65
    )
    adjusted = vendors.copy()
    adjusted["financing_whitespace"] = (100 - adjusted["existing_finance_coverage_pct"]).clip(lower=0)
    adjusted["computed_priority_score"] = (adjusted["computed_priority_score"] - penalty).clip(lower=0)
    adjusted["macro_penalty"] = penalty
    return adjusted


def get_active_signals() -> list[dict[str, Any]]:
    signals: list[dict[str, Any]] = []
    if st.session_state.construction_signal:
        signals.append({"title": "CONSTRUCTION", "detail": "Public infrastructure spend drives a 12% spike in heavy machinery demand."})
    if st.session_state.industrial_signal:
        signals.append({"title": "INDUSTRIAL", "detail": "Machine tool orders remain steady while supply chain disruptions ease."})
    if st.session_state.specialty_signal:
        signals.append({"title": "SPECIALTY VEHICLES", "detail": "High-cycle specialty utilization is trending ahead of plan."})
    if st.session_state.zoning_signal:
        signals.append({"title": "ZONING / PERMIT", "detail": f"A local approval event is improving near-term visibility for {st.session_state.focus_region} opportunities."})
    if not signals:
        signals.append({"title": "BASELINE", "detail": "No live market pulse is currently amplifying the pipeline."})
    return signals


def build_live_vendor_scores(vendors: pd.DataFrame) -> pd.DataFrame:
    adjusted = apply_macro_stress(vendors)
    adjusted["region_signal"] = adjusted["state"].map(
        {"TX": 1.8, "FL": 1.6, "GA": 1.5, "OH": 1.4, "IL": 1.4, "CA": 1.2, "AZ": 1.1, "NC": 1.1, "PA": 1.0, "WA": 1.0}
    ).fillna(1.0)
    adjusted["live_priority_score"] = (
        adjusted["computed_priority_score"]
        + adjusted["growth_rate_pct"] * 0.22
        + adjusted["digital_maturity_score"] * 0.11
        + adjusted["estimated_monthly_applications"] * 0.008
        + adjusted["financing_whitespace"] * 0.08
        + adjusted["region_signal"] * 1.4
    )
    adjusted["signal_boost"] = 0.0
    if st.session_state.construction_signal:
        construction_mask = adjusted["equipment_segment"].str.contains("Construction|Municipal", case=False, regex=True)
        adjusted.loc[construction_mask, "live_priority_score"] += 6.5
        adjusted.loc[construction_mask, "signal_boost"] += 6.5
    if st.session_state.industrial_signal:
        industrial_mask = adjusted["equipment_segment"].str.contains("Manufacturing|Industrial", case=False, regex=True)
        adjusted.loc[industrial_mask, "live_priority_score"] += 5.5
        adjusted.loc[industrial_mask, "signal_boost"] += 5.5
    if st.session_state.specialty_signal:
        specialty_mask = adjusted["equipment_segment"].str.contains("Specialty", case=False, regex=True)
        adjusted.loc[specialty_mask, "live_priority_score"] += 5.0
        adjusted.loc[specialty_mask, "signal_boost"] += 5.0
    if st.session_state.zoning_signal:
        adjusted["live_priority_score"] += 3.9 + adjusted["region_signal"] * 0.35
        adjusted["signal_boost"] += 3.9 + adjusted["region_signal"] * 0.35

    adjusted["live_priority_score"] = adjusted["live_priority_score"].clip(lower=0)
    adjusted["risk_adjusted_yield"] = (
        7.2 + adjusted["live_priority_score"] / 55 + adjusted["financing_whitespace"] / 120 - adjusted["vendor_risk_score"] / 180
    ).round(2)
    return adjusted


def build_underwriting_summary(deal_size: float, equipment: str, credit_band: str, recommendation: dict[str, Any], grade: str, delta_data: Optional[dict[str, Any]] = None) -> str:
    delta_section = ""
    if delta_data:
        delta_section = f"\n- Sector Delta: Margin {delta_data['margin_delta_bps']:+.1f} bps | Risk {delta_data['risk_delta_bps']:+.1f} bps"
    market_context = "\n".join([f"- {signal['title']}: {signal['detail']}" for signal in get_active_signals()])
    return f"""# Executive Credit Memo

## Recommendation
- Deal Size: ${deal_size:,.0f}
- Equipment Segment: {equipment}
- Credit Band: {credit_band}
- Risk Grade: {grade}
- Recommended Structure: {recommendation['recommended_structure']}
- Approval Probability: {recommendation['approval_probability_pct']}%
- Rate Range: {recommendation['rate_range']}
- Expected Margin: {recommendation['expected_margin']}
- Risk Notes: {recommendation['risk_notes']}
- Human Review Required: {'Yes' if recommendation['human_review_required'] else 'No'}{delta_section}

## Market Context
{market_context}

## Underwriting Narrative
This memorandum reflects a live underwriting recommendation supported by current market pulse, vendor intelligence signals, and the structured risk logic embedded in the platform.
"""


with st.sidebar:
    st.markdown(
        """
        <div class='sidebar-brand'>
          <div style='display:flex; align-items:center; gap:0.7rem;'>
            <div style='width:42px; height:42px; border-radius:12px; background:linear-gradient(135deg,#1d4ed8,#2563eb); display:flex; align-items:center; justify-content:center; font-weight:800; color:white;'>FC</div>
            <div>
              <div style='font-size:0.95rem; font-weight:700; color:#f8fafc;'>First Citizens Bank</div>
              <div style='font-size:0.78rem; color:#94a3b8;'>Equipment Finance Platform</div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("## Navigation")

    page_options = [
        ("Home", "Home"),
        ("Vendor Intelligence", "Vendor Intelligence"),
        ("Analytics", "Analytics"),
        ("Retention", "Retention"),
        ("Working Capital", "Working Capital"),
        ("Outreach & Email Generator", "Outreach & Email Generator"),
        ("Deal Monitor / Export Center", "Deal Monitor / Export Center"),
    ]
    page_labels = [label for label, _ in page_options]
    current_page = st.session_state.current_page
    default_index = 0
    if current_page in {value for _, value in page_options}:
        default_index = [value for _, value in page_options].index(current_page)
    selected_label = st.sidebar.radio("Navigation pages", page_labels, key="page_nav", index=default_index, label_visibility="collapsed")
    st.session_state.current_page = next(value for label, value in page_options if label == selected_label)

    st.checkbox("Enable Manager View", value=st.session_state.role == "manager", key="manager_toggle")
    if st.session_state.get("manager_toggle"):
        st.session_state.role = "manager"
    else:
        st.session_state.role = "rep"

    with st.sidebar.expander("Market Pulse Controls", expanded=True):
        st.caption("Stress-test the workflow")
        st.selectbox("Signal Focus Region", ["National", "TX", "FL", "GA", "OH", "IL"], key="focus_region")
        st.selectbox("Signal Focus Segment", ["All", "Construction", "Manufacturing", "Specialty Vehicles", "Municipal Equipment"], key="focus_segment")
        st.slider("Manufacturing & Processing", 0, 25, int(st.session_state.get("manufacturing_shock", 0)), key="manufacturing_shock")
        st.slider("Construction", 0, 25, int(st.session_state.get("construction_slowdown", 0)), key="construction_slowdown")
        st.slider("Industrial", 0, 25, int(st.session_state.get("industrial_slowdown", 0)), key="industrial_slowdown")
        st.slider("Agricultural", 0, 25, int(st.session_state.get("ag_pressure", 0)), key="ag_pressure")
        st.slider("Specialty Vehicle", 0, 25, int(st.session_state.get("specialty_volatility", 0)), key="specialty_volatility")
        current_snapshot = (
            st.session_state.get("manufacturing_shock", 0),
            st.session_state.get("construction_slowdown", 0),
            st.session_state.get("industrial_slowdown", 0),
            st.session_state.get("ag_pressure", 0),
            st.session_state.get("specialty_volatility", 0),
        )
        if current_snapshot != st.session_state.macro_snapshot:
            st.session_state.macro_snapshot = current_snapshot
            log_event("MACRO: Stress inputs refreshed.")

    st.sidebar.markdown("### Operational Audit")
    st.sidebar.markdown(f"<div class='audit-shell'>{'<br>'.join(st.session_state.audit_log)}</div>", unsafe_allow_html=True)


components.html(
    """
    <script>
    document.addEventListener('DOMContentLoaded', function() {
      const cards = document.querySelectorAll('.kpi-card, .card');
      cards.forEach((el, index) => {
        setTimeout(() => {
          el.style.transition = 'transform 0.2s ease, box-shadow 0.2s ease';
          el.style.transform = 'translateY(0)';
          el.style.boxShadow = '0 10px 22px rgba(15, 23, 42, 0.05)';
        }, index * 60);
      });
    });
    </script>
    """,
    height=0,
)


def render_market_news_feed() -> None:
    news_items = generate_market_pulse_bullets(10)
    bullet_markup = "".join(f"<li>{escape(item)}</li>" for item in news_items)
    st.markdown(
        f"""
        <div class='market-news-card'>
          <div class='badge amber'>Live equipment finance news</div>
          <ol class='market-news-list'>
            {bullet_markup}
          </ol>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_demo_disclaimer() -> None:
    st.markdown(
        """
        <div class='disclaimer-card'>
          Demo uses synthetic data. Final credit, pricing, legal, and compliance decisions require human review.
        </div>
        """,
        unsafe_allow_html=True,
    )


def _numeric_column(df: pd.DataFrame, column: str, default: float = 0.0) -> pd.Series:
    if column not in df.columns:
        return pd.Series(default, index=df.index, dtype="float64")
    return pd.to_numeric(df[column], errors="coerce").fillna(default)


def enrich_vendor_projection(vendors: pd.DataFrame, approval_to_funding_rate: float) -> pd.DataFrame:
    enriched = vendors.copy()
    if enriched.empty:
        return enriched

    if "financing_whitespace" not in enriched.columns:
        enriched["financing_whitespace"] = (100 - _numeric_column(enriched, "existing_finance_coverage_pct")).clip(lower=0)

    applications = _numeric_column(enriched, "estimated_monthly_applications")
    approval_rate = _numeric_column(enriched, "expected_approval_rate_pct") / 100
    avg_ticket = _numeric_column(enriched, "avg_equipment_ticket")
    enriched["estimated_funded_volume_monthly"] = applications * approval_rate * approval_to_funding_rate * avg_ticket
    return enriched


def build_deal_analytics(deals: pd.DataFrame) -> dict[str, Any]:
    if deals.empty:
        return {
            "avg_approval_probability": 0.0,
            "approval_to_funding_rate": 0.0,
            "look_to_book_ratio": 0.0,
            "expected_loss": 0.0,
            "risk_adjusted_margin": 0.0,
            "human_review_rate": 0.0,
            "delinquency_rate": 0.0,
            "delinquency_status": "Green",
            "deal_count": 0,
            "uses_proxy_funding": True,
            "uses_proxy_delinquency": True,
        }

    approval_probability = _numeric_column(deals, "approval_probability_pct")
    approved = approval_probability >= 60
    funded = approved & ~deals.get("human_review_required", pd.Series(False, index=deals.index)).astype(bool)

    if "approved_flag" in deals.columns:
        approved = deals["approved_flag"].astype(bool)
    if "funded_flag" in deals.columns:
        funded = deals["funded_flag"].astype(bool)

    approved_count = int(approved.sum())
    deal_count = len(deals)
    uses_proxy_funding = "funded_flag" not in deals.columns
    if uses_proxy_funding:
        approval_to_funding_rate = 0.68 if approved_count else 0.0
        funded_count = int(round(approved_count * approval_to_funding_rate))
    else:
        funded_count = int(funded.sum())
        approval_to_funding_rate = funded_count / approved_count if approved_count else 0.0

    deal_size = _numeric_column(deals, "deal_size")
    collateral_strength = _numeric_column(deals, "collateral_strength_score", 50)
    pd_proxy = ((100 - approval_probability) / 100).clip(lower=0.01, upper=0.75)
    lgd_proxy = ((100 - collateral_strength) / 100).clip(lower=0.15, upper=0.85)
    ead_amount = _numeric_column(deals, "ead_amount") if "ead_amount" in deals.columns else deal_size
    expected_loss = pd_proxy * lgd_proxy * ead_amount
    expected_margin = _numeric_column(deals, "expected_margin")

    outstanding_balance = _numeric_column(deals, "outstanding_balance") if "outstanding_balance" in deals.columns else deal_size
    if "days_past_due" in deals.columns or "delinquency_status" in deals.columns:
        days_past_due = _numeric_column(deals, "days_past_due")
        delinquency_status = deals.get("delinquency_status", pd.Series("", index=deals.index)).astype(str).str.lower()
        delinquent = (days_past_due >= 30) | delinquency_status.str.contains("30|nonaccrual", regex=True)
        uses_proxy_delinquency = False
    else:
        delinquent = (approval_probability < 45) & (_numeric_column(deals, "industry_risk_score") >= 70)
        uses_proxy_delinquency = True

    delinquent_balance = float(outstanding_balance[delinquent].sum())
    total_balance = float(outstanding_balance.sum())
    delinquency_rate = delinquent_balance / total_balance if total_balance else 0.0
    if delinquency_rate > 0.03:
        status = "Red"
    elif delinquency_rate >= 0.02:
        status = "Yellow"
    else:
        status = "Green"

    return {
        "avg_approval_probability": float(approval_probability.mean()),
        "approval_to_funding_rate": approval_to_funding_rate,
        "look_to_book_ratio": funded_count / deal_count if deal_count else 0.0,
        "expected_loss": float(expected_loss.sum()),
        "risk_adjusted_margin": float((expected_margin - expected_loss).sum()),
        "human_review_rate": float(deals.get("human_review_required", pd.Series(False, index=deals.index)).astype(bool).mean()),
        "delinquency_rate": delinquency_rate,
        "delinquency_status": status,
        "deal_count": deal_count,
        "uses_proxy_funding": uses_proxy_funding,
        "uses_proxy_delinquency": uses_proxy_delinquency,
    }


def count_vendors_requiring_follow_up(contacts: pd.DataFrame) -> int:
    if contacts.empty or "last_touch_date" not in contacts.columns:
        return 0
    contact_dates = pd.to_datetime(contacts["last_touch_date"], errors="coerce")
    days_since_touch = (pd.Timestamp(datetime.now().date()) - contact_dates).dt.days
    stage = contacts.get("relationship_stage", pd.Series("", index=contacts.index)).astype(str)
    stale_contacts = contacts[(days_since_touch > 14) & ~stage.str.contains("Active", case=False, na=False)]
    if "vendor_id" not in stale_contacts.columns:
        return len(stale_contacts)
    return int(stale_contacts["vendor_id"].nunique())


def format_currency(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:,.1f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:,.1f}K"
    return f"${value:,.0f}"


def normalize_0_100(series: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce").fillna(0)
    minimum = numeric.min()
    maximum = numeric.max()
    if maximum == minimum:
        return pd.Series(50.0, index=series.index)
    return ((numeric - minimum) / (maximum - minimum) * 100).clip(lower=0, upper=100)


def build_vendor_acquisition_frame(vendors: pd.DataFrame, contacts: pd.DataFrame, approval_to_funding_rate: float) -> pd.DataFrame:
    vendor_frame = enrich_vendor_projection(vendors.copy(), approval_to_funding_rate)
    if vendor_frame.empty:
        return vendor_frame

    if contacts.empty:
        vendor_frame["relationship_stage"] = "Synthetic Prospect"
        vendor_frame["suggested_email_angle"] = "Discuss co-branded financing for qualified buyers"
        vendor_frame["pain_point"] = "Synthetic vendor acquisition opportunity"
        vendor_frame["preferred_channel"] = "Email"
        vendor_frame["contact_count"] = 0
        vendor_frame["active_contact_count"] = 0
        vendor_frame["days_since_last_touch"] = 999
    else:
        contact_frame = contacts.copy()
        contact_frame["last_touch_dt"] = pd.to_datetime(contact_frame["last_touch_date"], errors="coerce")
        contact_frame["days_since_last_touch"] = (pd.Timestamp(datetime.now().date()) - contact_frame["last_touch_dt"]).dt.days
        latest_contact = (
            contact_frame.sort_values("last_touch_dt", ascending=False, na_position="last")
            .drop_duplicates("vendor_id")
            [["vendor_id", "relationship_stage", "suggested_email_angle", "pain_point", "preferred_channel", "days_since_last_touch"]]
        )
        contact_counts = contact_frame.groupby("vendor_id").size().rename("contact_count")
        active_counts = (
            contact_frame[contact_frame["relationship_stage"].astype(str).str.contains("Active|Warm", case=False, na=False)]
            .groupby("vendor_id")
            .size()
            .rename("active_contact_count")
        )
        vendor_frame = vendor_frame.merge(latest_contact, on="vendor_id", how="left")
        vendor_frame = vendor_frame.merge(contact_counts, on="vendor_id", how="left")
        vendor_frame = vendor_frame.merge(active_counts, on="vendor_id", how="left")
        vendor_frame["relationship_stage"] = vendor_frame["relationship_stage"].fillna("Synthetic Prospect")
        vendor_frame["suggested_email_angle"] = vendor_frame["suggested_email_angle"].fillna("Discuss co-branded financing for qualified buyers")
        vendor_frame["pain_point"] = vendor_frame["pain_point"].fillna("Synthetic vendor acquisition opportunity")
        vendor_frame["preferred_channel"] = vendor_frame["preferred_channel"].fillna("Email")
        vendor_frame["contact_count"] = _numeric_column(vendor_frame, "contact_count")
        vendor_frame["active_contact_count"] = _numeric_column(vendor_frame, "active_contact_count")
        vendor_frame["days_since_last_touch"] = _numeric_column(vendor_frame, "days_since_last_touch", 999)

    applications_norm = normalize_0_100(vendor_frame["estimated_monthly_applications"])
    funded_volume_norm = normalize_0_100(vendor_frame["estimated_funded_volume_monthly"])
    vendor_frame["rep_engagement_pct"] = (
        vendor_frame["active_contact_count"] / vendor_frame["contact_count"].replace(0, pd.NA) * 100
    ).fillna(0).clip(0, 100)
    vendor_frame["call_priority_score"] = (
        _numeric_column(vendor_frame, "live_priority_score") * 0.28
        + _numeric_column(vendor_frame, "relationship_fit_score") * 0.18
        + applications_norm * 0.18
        + funded_volume_norm * 0.16
        + _numeric_column(vendor_frame, "financing_whitespace") * 0.12
        + _numeric_column(vendor_frame, "digital_maturity_score") * 0.08
        - _numeric_column(vendor_frame, "vendor_risk_score") * 0.10
    ).clip(lower=0, upper=100)

    application_cut = float(vendor_frame["estimated_monthly_applications"].median())
    relationship_cut = float(vendor_frame["relationship_fit_score"].median())

    def assign_quadrant(row: pd.Series) -> str:
        high_applications = row["estimated_monthly_applications"] >= application_cut
        high_fit = row["relationship_fit_score"] >= relationship_cut
        if high_applications and high_fit:
            return "Call Immediately"
        if high_fit:
            return "Nurture"
        if high_applications:
            return "Operational Opportunity"
        return "Lower Priority"

    vendor_frame["relationship_quadrant"] = vendor_frame.apply(assign_quadrant, axis=1)
    vendor_frame["synthetic_label"] = "Synthetic / proxy metric"
    return vendor_frame


def replacement_window_bucket(days: float) -> str:
    if days <= 30:
        return "0-30"
    if days <= 60:
        return "31-60"
    if days <= 90:
        return "61-90"
    if days <= 180:
        return "91-180"
    return "180+"


def replacement_timing_score(days: float) -> int:
    if days <= 30:
        return 100
    if days <= 60:
        return 85
    if days <= 90:
        return 70
    if days <= 180:
        return 45
    return 20


def build_retention_analytics_frame(retention_accounts: pd.DataFrame, vendors: pd.DataFrame) -> pd.DataFrame:
    retention_frame = retention_accounts.copy()
    if retention_frame.empty:
        return retention_frame

    if not vendors.empty and {"vendor_id", "vendor_name", "equipment_segment"}.issubset(vendors.columns):
        retention_frame = retention_frame.merge(
            vendors[["vendor_id", "vendor_name", "equipment_segment"]],
            left_on="original_vendor_id",
            right_on="vendor_id",
            how="left",
        )
    retention_frame["vendor_name"] = retention_frame.get("vendor_name", pd.Series("Synthetic Vendor", index=retention_frame.index)).fillna("Synthetic Vendor")
    retention_frame["equipment_segment"] = retention_frame.get("equipment_segment", pd.Series("Synthetic Segment", index=retention_frame.index)).fillna("Synthetic Segment")

    window_days = _numeric_column(retention_frame, "estimated_replacement_window_days", 365)
    months_since_funding = _numeric_column(retention_frame, "months_since_funding")
    lifecycle_months = _numeric_column(retention_frame, "equipment_lifecycle_months", 60).replace(0, 60)
    retention_frame["replacement_window_bucket"] = window_days.apply(replacement_window_bucket)
    retention_frame["replacement_timing_score"] = window_days.apply(replacement_timing_score)
    retention_frame["relationship_recency_score"] = (months_since_funding / lifecycle_months * 100).clip(lower=0, upper=100)
    retention_frame["relationship_health_score"] = (
        _numeric_column(retention_frame, "payment_behavior_score") * 0.65
        + (100 - _numeric_column(retention_frame, "churn_risk_score")) * 0.35
    ).clip(lower=0, upper=100)
    retention_frame["retention_opportunity_score"] = (
        _numeric_column(retention_frame, "working_capital_fit_score") * 0.30
        + retention_frame["replacement_timing_score"] * 0.25
        + _numeric_column(retention_frame, "payment_behavior_score") * 0.20
        + _numeric_column(retention_frame, "churn_risk_score") * 0.15
        + retention_frame["relationship_recency_score"] * 0.10
    ).clip(lower=0, upper=100)

    def assign_outreach_guardrail(row: pd.Series) -> str:
        if row["relationship_health_score"] < 50 or row["churn_risk_score"] >= 55:
            return "Manager review before outreach"
        if row["estimated_replacement_window_days"] <= 90:
            return "Urgent replacement outreach"
        if row["working_capital_fit_score"] >= 75:
            return "Strong working-capital candidate"
        return "Standard relationship follow-up"

    retention_frame["outreach_guardrail"] = retention_frame.apply(assign_outreach_guardrail, axis=1)
    return retention_frame


def build_outreach_analytics_frame(retention_outreach: pd.DataFrame) -> pd.DataFrame:
    outreach_frame = retention_outreach.copy()
    if outreach_frame.empty:
        return outreach_frame

    offer_text = outreach_frame["recommended_offer"].astype(str).str.lower()
    outreach_frame["email_goal"] = "Renewal Conversation"
    outreach_frame.loc[offer_text.str.contains("working capital", na=False), "email_goal"] = "Working Capital Conversation"
    outreach_frame.loc[offer_text.str.contains("refresh|equipment", na=False), "email_goal"] = "Replacement Financing"
    outreach_frame["human_review_status"] = "Pending human review"
    draft_text = outreach_frame["draft_email"].astype(str).str.lower()
    warning_terms = "approved|guaranteed|ssn|tax id|bank statement|automatic decision"
    outreach_frame["compliance_warning_triggered"] = draft_text.str.contains(warning_terms, regex=True, na=False)
    outreach_frame["personalization_score"] = (
        72
        + outreach_frame["recommended_offer"].astype(str).str.len().clip(0, 60) * 0.18
        + outreach_frame["relationship_manager_notes"].astype(str).str.len().clip(0, 80) * 0.10
    ).clip(0, 96)
    return outreach_frame


def render_executive_analytics_layer(vendors: pd.DataFrame, deals: pd.DataFrame, analytics: dict[str, Any], follow_up_count: int) -> None:
    st.markdown("<div class='section-heading'>Executive analytics layer</div>", unsafe_allow_html=True)
    projected_applications = int(_numeric_column(vendors, "estimated_monthly_applications").sum()) if not vendors.empty else 0
    projected_funded_volume = float(_numeric_column(vendors, "estimated_funded_volume_monthly").sum()) if "estimated_funded_volume_monthly" in vendors.columns else 0.0

    executive_cols = st.columns(4)
    with executive_cols[0]:
        render_kpi_card("Projected Monthly Applications", f"{projected_applications:,}", "Sum of vendor estimated monthly applications", "blue")
    with executive_cols[1]:
        render_kpi_card("Projected Funded Volume", format_currency(projected_funded_volume), "Calculated from applications, approval, pull-through, and ticket size", "green")
    with executive_cols[2]:
        render_kpi_card("Avg Approval Probability", f"{analytics['avg_approval_probability']:.1f}%", "Average across synthetic deal records", "amber")
    with executive_cols[3]:
        render_kpi_card("Portfolio Delinquency Alert", f"{analytics['delinquency_rate'] * 100:.1f}% · {analytics['delinquency_status']}", "30+ proxy where delinquency fields are unavailable", "red" if analytics["delinquency_status"] == "Red" else "amber")

    secondary_cols = st.columns(4)
    with secondary_cols[0]:
        render_kpi_card("Risk-Adjusted Margin", format_currency(analytics["risk_adjusted_margin"]), "Expected margin less PD x LGD x EAD proxy", "blue")
    with secondary_cols[1]:
        render_kpi_card("Vendors Requiring Follow-Up", f"{follow_up_count:,}", "Vendor contacts stale by more than 14 days and not Active", "amber")
    with secondary_cols[2]:
        render_kpi_card("Approval-to-Funding Rate", f"{analytics['approval_to_funding_rate'] * 100:.1f}%", "Funded proxy over approved proxy", "green")
    with secondary_cols[3]:
        render_kpi_card("Look-to-Book Ratio", f"{analytics['look_to_book_ratio'] * 100:.1f}%", "Funded proxy over submitted applications", "blue")

    if not vendors.empty:
        chart_cols = st.columns([0.52, 0.48], gap="large")
        with chart_cols[0]:
            st.markdown("<div class='section-heading'>Vendor priority score by segment</div>", unsafe_allow_html=True)
            segment_score = (
                vendors.groupby("equipment_segment", as_index=False)["live_priority_score"]
                .mean()
                .sort_values("live_priority_score", ascending=False)
            )
            segment_chart = (
                alt.Chart(segment_score)
                .mark_bar(color="#1d4ed8")
                .encode(
                    x=alt.X("live_priority_score:Q", title="Average Priority Score"),
                    y=alt.Y("equipment_segment:N", sort="-x", title="Segment"),
                    tooltip=["equipment_segment", alt.Tooltip("live_priority_score:Q", format=".1f")],
                )
                .properties(height=280)
            )
            st.altair_chart(segment_chart, use_container_width=True)

        with chart_cols[1]:
            st.markdown("<div class='section-heading'>Estimated monthly applications by vendor</div>", unsafe_allow_html=True)
            top_applications = vendors.sort_values("estimated_monthly_applications", ascending=False).head(15)
            apps_chart = (
                alt.Chart(top_applications)
                .mark_bar(color="#d97706")
                .encode(
                    x=alt.X("estimated_monthly_applications:Q", title="Applications"),
                    y=alt.Y("vendor_name:N", sort="-x", title="Vendor"),
                    tooltip=["vendor_name", "equipment_segment", "estimated_monthly_applications"],
                )
                .properties(height=280)
            )
            st.altair_chart(apps_chart, use_container_width=True)

    proxy_notes = []
    if analytics["uses_proxy_funding"]:
        proxy_notes.append("funding uses approval-probability thresholds because `funded_flag` is not present")
    if analytics["uses_proxy_delinquency"]:
        proxy_notes.append("delinquency uses a credit-risk proxy because days-past-due fields are not present")
    if proxy_notes:
        st.caption("Calculated demo assumptions: " + "; ".join(proxy_notes) + ".")


def render_governance_summary() -> None:
    with st.expander("Governance, formulas, and demo limitations"):
        st.markdown(
            """
            <div class='card'>
              <div class='badge'>Synthetic data only</div>
              <div style='margin-top:0.45rem; color:#334155;'>
                This prototype uses synthetic data only. It does not contain real customer PII, tax IDs,
                account numbers, confidential credit files, or private bank records.
              </div>
              <ol class='formula-list'>
                <li><strong>Vendor Priority:</strong> relationship fit, application volume, average ticket, growth, digital maturity, financing whitespace, less vendor risk.</li>
                <li><strong>Expected Loss:</strong> PD x LGD x EAD, using transparent demo proxies when raw PD/LGD/EAD fields are absent.</li>
                <li><strong>Risk-Adjusted Margin:</strong> expected margin minus expected loss.</li>
                <li><strong>Retention Opportunity:</strong> working-capital fit, replacement timing, payment behavior, churn risk, and relationship recency.</li>
                <li><strong>Human Review:</strong> required for credit, pricing, legal, compliance, high-risk, or sensitive outreach decisions.</li>
              </ol>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_executive_analytics_page() -> None:
    render_page_header(
        "Executive Analytics",
        "Additive synthetic analytics for vendor acquisition, retention timing, and outreach readiness.",
        status_label="Synthetic insights",
    )
    render_demo_disclaimer()
    st.markdown(
        "<div class='proxy-note'>All charts on this page are calculated from existing synthetic CSVs. Funded volume, funding pull-through, delinquency, PD, LGD, EAD, relationship health, and personalization scores are demo proxies and are not production bank metrics.</div>",
        unsafe_allow_html=True,
    )

    raw_vendors = build_live_vendor_scores(load_vendors().copy())
    deals = load_deals().copy()
    contacts = load_vendor_contacts().copy()
    top_outreach = load_retention().copy()
    raw_retention = load_retention_accounts().copy()
    deal_analytics = build_deal_analytics(deals)
    vendors = build_vendor_acquisition_frame(raw_vendors, contacts, deal_analytics["approval_to_funding_rate"])
    retention = build_retention_analytics_frame(raw_retention, raw_vendors)
    outreach = build_outreach_analytics_frame(top_outreach)

    vendor_tab, retention_tab, outreach_tab = st.tabs(["Vendor Acquisition", "Retention Signals", "Outreach Readiness"])

    with vendor_tab:
        if vendors.empty:
            st.warning("Vendor analytics are unavailable because the vendor file could not be loaded.")
        else:
            call_now = int((vendors["relationship_quadrant"] == "Call Immediately").sum())
            high_whitespace = int((_numeric_column(vendors, "financing_whitespace") >= 65).sum())
            projected_funded = float(_numeric_column(vendors, "estimated_funded_volume_monthly").sum())
            stale_high_priority = int(((vendors["call_priority_score"] >= 60) & (vendors["days_since_last_touch"] > 14)).sum())

            kpi_cols = st.columns(4)
            with kpi_cols[0]:
                render_kpi_card("Call Immediately", f"{call_now}", "High-fit vendors with strong application potential", "blue")
            with kpi_cols[1]:
                render_kpi_card("Projected Funded Volume", format_currency(projected_funded), "Synthetic monthly proxy using pull-through assumption", "green")
            with kpi_cols[2]:
                render_kpi_card("High Whitespace Vendors", f"{high_whitespace}", "65%+ financing whitespace proxy", "amber")
            with kpi_cols[3]:
                render_kpi_card("Stale High-Priority Touches", f"{stale_high_priority}", "Priority vendors not touched in 14+ days", "red")

            st.markdown("<div class='section-heading'>Vendor relationship matrix</div>", unsafe_allow_html=True)
            matrix_cols = st.columns([0.58, 0.42], gap="large")
            app_mid = float(vendors["estimated_monthly_applications"].median())
            fit_mid = float(vendors["relationship_fit_score"].median())
            with matrix_cols[0]:
                matrix_base = (
                    alt.Chart(vendors)
                    .mark_circle(opacity=0.78, stroke="#ffffff", strokeWidth=0.6)
                    .encode(
                        x=alt.X("estimated_monthly_applications:Q", title="Estimated Monthly Applications"),
                        y=alt.Y("relationship_fit_score:Q", title="Relationship Fit Score"),
                        size=alt.Size("estimated_funded_volume_monthly:Q", title="Synthetic Funded Volume", scale=alt.Scale(range=[70, 850])),
                        color=alt.Color(
                            "relationship_quadrant:N",
                            title="Quadrant",
                            scale=alt.Scale(
                                domain=["Call Immediately", "Nurture", "Operational Opportunity", "Lower Priority"],
                                range=["#16a34a", "#1d4ed8", "#d97706", "#64748b"],
                            ),
                        ),
                        tooltip=[
                            "vendor_name",
                            "equipment_segment",
                            "relationship_quadrant",
                            alt.Tooltip("call_priority_score:Q", format=".1f"),
                            "estimated_monthly_applications",
                            alt.Tooltip("estimated_funded_volume_monthly:Q", format="$,.0f"),
                            "suggested_email_angle",
                        ],
                    )
                )
                label_data = vendors.sort_values("call_priority_score", ascending=False).head(8)
                labels = (
                    alt.Chart(label_data)
                    .mark_text(align="left", dx=6, dy=-6, fontSize=10, color="#334155")
                    .encode(
                        x="estimated_monthly_applications:Q",
                        y="relationship_fit_score:Q",
                        text="vendor_name:N",
                    )
                )
                vline = alt.Chart(pd.DataFrame({"x": [app_mid]})).mark_rule(strokeDash=[4, 4], color="#94a3b8").encode(x="x:Q")
                hline = alt.Chart(pd.DataFrame({"y": [fit_mid]})).mark_rule(strokeDash=[4, 4], color="#94a3b8").encode(y="y:Q")
                st.altair_chart((matrix_base + labels + vline + hline).properties(height=360), use_container_width=True)
                st.caption("Synthetic quadrant lines use current median application volume and relationship fit.")

            with matrix_cols[1]:
                whitespace = (
                    vendors.groupby(["equipment_segment", "region"], as_index=False)["financing_whitespace"]
                    .mean()
                    .round(1)
                )
                heatmap = (
                    alt.Chart(whitespace)
                    .mark_rect(stroke="#ffffff")
                    .encode(
                        x=alt.X("region:N", title="Region"),
                        y=alt.Y("equipment_segment:N", title="Segment"),
                        color=alt.Color("financing_whitespace:Q", title="Avg Whitespace", scale=alt.Scale(scheme="yellowgreenblue")),
                        tooltip=["equipment_segment", "region", alt.Tooltip("financing_whitespace:Q", format=".1f")],
                    )
                    .properties(height=360)
                )
                st.altair_chart(heatmap, use_container_width=True)
                st.caption("Financing whitespace is synthetic coverage gap: 100 minus existing finance coverage.")

            lower_cols = st.columns([0.42, 0.58], gap="large")
            with lower_cols[0]:
                st.markdown("<div class='section-heading'>Vendor-contact funnel proxy</div>", unsafe_allow_html=True)
                stage_order = ["New Prospect", "Warm", "Negotiating", "Active", "Synthetic Prospect"]
                stage_counts = vendors["relationship_stage"].value_counts().rename_axis("stage").reset_index(name="vendors")
                funnel = (
                    alt.Chart(stage_counts)
                    .mark_bar(color="#1d4ed8")
                    .encode(
                        x=alt.X("vendors:Q", title="Vendors"),
                        y=alt.Y("stage:N", sort=stage_order, title="Latest Contact Stage"),
                        tooltip=["stage", "vendors"],
                    )
                    .properties(height=260)
                )
                st.altair_chart(funnel, use_container_width=True)

            with lower_cols[1]:
                st.markdown("<div class='section-heading'>Top call list</div>", unsafe_allow_html=True)
                top_call_list = vendors.sort_values("call_priority_score", ascending=False).head(12)[
                    [
                        "vendor_name",
                        "equipment_segment",
                        "region",
                        "call_priority_score",
                        "relationship_quadrant",
                        "estimated_monthly_applications",
                        "financing_whitespace",
                        "suggested_email_angle",
                    ]
                ].copy()
                st.dataframe(
                    top_call_list.rename(
                        columns={
                            "vendor_name": "Vendor",
                            "equipment_segment": "Segment",
                            "region": "Region",
                            "call_priority_score": "Call Priority",
                            "relationship_quadrant": "Quadrant",
                            "estimated_monthly_applications": "Monthly Apps",
                            "financing_whitespace": "Whitespace %",
                            "suggested_email_angle": "Suggested Email Angle",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

    with retention_tab:
        if retention.empty:
            st.warning("Retention analytics are unavailable because the retention account file could not be loaded.")
        else:
            urgent_90 = int((_numeric_column(retention, "estimated_replacement_window_days") <= 90).sum())
            strong_wc = int(((_numeric_column(retention, "working_capital_fit_score") >= 75) & (_numeric_column(retention, "churn_risk_score") < 55)).sum())
            manager_review = int((retention["outreach_guardrail"] == "Manager review before outreach").sum())
            balance_180 = float(retention.loc[_numeric_column(retention, "estimated_replacement_window_days") <= 180, "remaining_balance"].sum())

            kpi_cols = st.columns(4)
            with kpi_cols[0]:
                render_kpi_card("Replacement Window <= 90 Days", f"{urgent_90}", "Synthetic urgent renewal/refinance pool", "amber")
            with kpi_cols[1]:
                render_kpi_card("Strong WC Candidates", f"{strong_wc}", "High fit, lower churn outreach candidates", "green")
            with kpi_cols[2]:
                render_kpi_card("Manager Review", f"{manager_review}", "Low relationship health or high churn risk", "red")
            with kpi_cols[3]:
                render_kpi_card("180-Day Balance Pool", format_currency(balance_180), "Remaining balance in near-term window", "blue")

            retention_cols = st.columns([0.48, 0.52], gap="large")
            with retention_cols[0]:
                st.markdown("<div class='section-heading'>Replacement window timeline</div>", unsafe_allow_html=True)
                bucket_order = ["0-30", "31-60", "61-90", "91-180", "180+"]
                buckets = retention["replacement_window_bucket"].value_counts().rename_axis("window").reset_index(name="accounts")
                window_chart = (
                    alt.Chart(buckets)
                    .mark_bar(color="#d97706")
                    .encode(
                        x=alt.X("window:N", sort=bucket_order, title="Window"),
                        y=alt.Y("accounts:Q", title="Accounts"),
                        tooltip=["window", "accounts"],
                    )
                    .properties(height=290)
                )
                st.altair_chart(window_chart, use_container_width=True)

            with retention_cols[1]:
                st.markdown("<div class='section-heading'>Working capital fit vs churn risk</div>", unsafe_allow_html=True)
                wc_scatter = (
                    alt.Chart(retention)
                    .mark_circle(opacity=0.72, stroke="#ffffff", strokeWidth=0.6)
                    .encode(
                        x=alt.X("churn_risk_score:Q", title="Churn Risk Score"),
                        y=alt.Y("working_capital_fit_score:Q", title="Working Capital Fit"),
                        size=alt.Size("remaining_balance:Q", title="Remaining Balance", scale=alt.Scale(range=[50, 700])),
                        color=alt.Color("outreach_guardrail:N", title="Guardrail"),
                        tooltip=[
                            "customer_name",
                            "industry",
                            "outreach_guardrail",
                            alt.Tooltip("retention_opportunity_score:Q", format=".1f"),
                            alt.Tooltip("remaining_balance:Q", format="$,.0f"),
                        ],
                    )
                    .properties(height=290)
                )
                st.altair_chart(wc_scatter, use_container_width=True)

            bottom_cols = st.columns([0.44, 0.56], gap="large")
            with bottom_cols[0]:
                st.markdown("<div class='section-heading'>Retention opportunity by industry</div>", unsafe_allow_html=True)
                industry_score = (
                    retention.groupby("industry", as_index=False)["retention_opportunity_score"]
                    .mean()
                    .sort_values("retention_opportunity_score", ascending=False)
                    .head(10)
                )
                industry_chart = (
                    alt.Chart(industry_score)
                    .mark_bar(color="#16a34a")
                    .encode(
                        x=alt.X("retention_opportunity_score:Q", title="Avg Opportunity Score"),
                        y=alt.Y("industry:N", sort="-x", title="Industry"),
                        tooltip=["industry", alt.Tooltip("retention_opportunity_score:Q", format=".1f")],
                    )
                    .properties(height=300)
                )
                st.altair_chart(industry_chart, use_container_width=True)

            with bottom_cols[1]:
                st.markdown("<div class='section-heading'>Top retention action queue</div>", unsafe_allow_html=True)
                retention_queue = retention.sort_values("retention_opportunity_score", ascending=False).head(12)[
                    [
                        "customer_name",
                        "industry",
                        "equipment_segment",
                        "retention_opportunity_score",
                        "estimated_replacement_window_days",
                        "working_capital_fit_score",
                        "outreach_guardrail",
                        "recommended_offer",
                        "next_best_action",
                    ]
                ].copy()
                st.dataframe(
                    retention_queue.rename(
                        columns={
                            "customer_name": "Account",
                            "equipment_segment": "Segment",
                            "retention_opportunity_score": "Score",
                            "estimated_replacement_window_days": "Window Days",
                            "working_capital_fit_score": "WC Fit",
                            "outreach_guardrail": "Guardrail",
                            "recommended_offer": "Offer",
                            "next_best_action": "Next Action",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

    with outreach_tab:
        if outreach.empty and contacts.empty:
            st.warning("Outreach analytics are unavailable because outreach/contact files could not be loaded.")
        else:
            warnings = int(outreach["compliance_warning_triggered"].sum()) if not outreach.empty else 0
            avg_personalization = float(outreach["personalization_score"].mean()) if not outreach.empty else 0.0
            vendor_email_opportunities = 0
            if not contacts.empty:
                vendor_email_opportunities = int(
                    contacts[
                        contacts["preferred_channel"].astype(str).str.contains("Email", case=False, na=False)
                        & ~contacts["relationship_stage"].astype(str).str.contains("Active", case=False, na=False)
                    ]["vendor_id"].nunique()
                )

            kpi_cols = st.columns(4)
            with kpi_cols[0]:
                render_kpi_card("Retention Drafts", f"{len(outreach)}", "Top 30 synthetic outreach list", "blue")
            with kpi_cols[1]:
                render_kpi_card("Pending Human Review", f"{len(outreach)}", "No auto-send; review required", "amber")
            with kpi_cols[2]:
                render_kpi_card("Compliance Warnings", f"{warnings}", "Synthetic keyword check on draft text", "red" if warnings else "green")
            with kpi_cols[3]:
                render_kpi_card("Vendor Email Opportunities", f"{vendor_email_opportunities}", "Non-active vendors preferring email", "green")

            st.markdown(
                "<div class='insight-card'><strong>Outreach guardrail:</strong> This page does not send email. It only summarizes synthetic draft inventory, preferred channels, and bank-safe angles. Human review is required before any real customer or vendor communication.</div>",
                unsafe_allow_html=True,
            )

            outreach_cols = st.columns(2, gap="large")
            with outreach_cols[0]:
                if not outreach.empty:
                    st.markdown("<div class='section-heading'>Drafts by messaging mode</div>", unsafe_allow_html=True)
                    mode_counts = outreach["messaging_mode"].value_counts().rename_axis("messaging_mode").reset_index(name="drafts")
                    mode_chart = (
                        alt.Chart(mode_counts)
                        .mark_bar(color="#1d4ed8")
                        .encode(
                            x=alt.X("drafts:Q", title="Drafts"),
                            y=alt.Y("messaging_mode:N", sort="-x", title="Messaging Mode"),
                            tooltip=["messaging_mode", "drafts"],
                        )
                        .properties(height=260)
                    )
                    st.altair_chart(mode_chart, use_container_width=True)

            with outreach_cols[1]:
                if not outreach.empty:
                    st.markdown("<div class='section-heading'>Email goal mix</div>", unsafe_allow_html=True)
                    goal_counts = outreach["email_goal"].value_counts().rename_axis("email_goal").reset_index(name="drafts")
                    goal_chart = (
                        alt.Chart(goal_counts)
                        .mark_bar(color="#16a34a")
                        .encode(
                            x=alt.X("drafts:Q", title="Drafts"),
                            y=alt.Y("email_goal:N", sort="-x", title="Email Goal"),
                            tooltip=["email_goal", "drafts"],
                        )
                        .properties(height=260)
                    )
                    st.altair_chart(goal_chart, use_container_width=True)

            channel_cols = st.columns([0.42, 0.58], gap="large")
            with channel_cols[0]:
                if not contacts.empty:
                    st.markdown("<div class='section-heading'>Preferred channel by relationship stage</div>", unsafe_allow_html=True)
                    channel_stage = contacts.groupby(["relationship_stage", "preferred_channel"], as_index=False).size().rename(columns={"size": "contacts"})
                    channel_chart = (
                        alt.Chart(channel_stage)
                        .mark_rect(stroke="#ffffff")
                        .encode(
                            x=alt.X("preferred_channel:N", title="Channel"),
                            y=alt.Y("relationship_stage:N", title="Stage"),
                            color=alt.Color("contacts:Q", title="Contacts", scale=alt.Scale(scheme="blues")),
                            tooltip=["relationship_stage", "preferred_channel", "contacts"],
                        )
                        .properties(height=280)
                    )
                    st.altair_chart(channel_chart, use_container_width=True)

            with channel_cols[1]:
                if not contacts.empty:
                    st.markdown("<div class='section-heading'>Vendor pain points to use in outreach</div>", unsafe_allow_html=True)
                    pain_points = contacts["pain_point"].value_counts().head(8).rename_axis("pain_point").reset_index(name="contacts")
                    pain_chart = (
                        alt.Chart(pain_points)
                        .mark_bar(color="#d97706")
                        .encode(
                            x=alt.X("contacts:Q", title="Contacts"),
                            y=alt.Y("pain_point:N", sort="-x", title="Pain Point"),
                            tooltip=["pain_point", "contacts"],
                        )
                        .properties(height=280)
                    )
                    st.altair_chart(pain_chart, use_container_width=True)

            table_cols = st.columns(2, gap="large")
            with table_cols[0]:
                if not contacts.empty and not vendors.empty:
                    st.markdown("<div class='section-heading'>Vendor email angles</div>", unsafe_allow_html=True)
                    vendor_names = vendors[["vendor_id", "vendor_name", "call_priority_score"]].copy()
                    angle_table = contacts.merge(vendor_names, on="vendor_id", how="left")
                    angle_table = angle_table[~angle_table["relationship_stage"].astype(str).str.contains("Active", case=False, na=False)]
                    angle_table = angle_table.sort_values("call_priority_score", ascending=False).head(10)[
                        ["vendor_name", "title", "relationship_stage", "preferred_channel", "pain_point", "suggested_email_angle"]
                    ]
                    st.dataframe(
                        angle_table.rename(
                            columns={
                                "vendor_name": "Vendor",
                                "title": "Contact Role",
                                "relationship_stage": "Stage",
                                "preferred_channel": "Channel",
                                "pain_point": "Pain Point",
                                "suggested_email_angle": "Suggested Angle",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

            with table_cols[1]:
                if not outreach.empty:
                    st.markdown("<div class='section-heading'>Retention draft inventory</div>", unsafe_allow_html=True)
                    draft_table = outreach.sort_values("retention_opportunity_score", ascending=False).head(10)[
                        ["customer_name", "industry", "email_goal", "recommended_offer", "human_review_status", "personalization_score"]
                    ].copy()
                    st.dataframe(
                        draft_table.rename(
                            columns={
                                "customer_name": "Account",
                                "email_goal": "Email Goal",
                                "recommended_offer": "Offer",
                                "human_review_status": "Review Status",
                                "personalization_score": "Synthetic Personalization",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
            if not outreach.empty:
                st.caption(f"Average synthetic personalization score: {avg_personalization:.1f}. This is a demo scoring proxy based on available synthetic offer and RM-note detail.")


def render_home_page() -> None:
    render_page_header(
        "Equipment Finance Platform - Internal Demo",
        "Vendor Ranking, Analytics, Retention, Working Capital, and Outreach in one presentation-ready workflow.",
        status_label="Presentation mode",
        action_label="Start Walkthrough",
        action_key="home_walkthrough",
        action_callback=lambda: st.session_state.update({"walkthrough_active": True, "walkthrough_step": 0}),
    )
    render_demo_disclaimer()

    vendors = build_live_vendor_scores(load_vendors().copy())
    deals = load_deals().copy()
    contacts = load_vendor_contacts().copy()
    deal_analytics = build_deal_analytics(deals)
    vendors = enrich_vendor_projection(vendors, deal_analytics["approval_to_funding_rate"])
    follow_up_count = count_vendors_requiring_follow_up(contacts)
    retention = load_retention().copy()
    retention["retention_score"] = pd.to_numeric(retention["retention_opportunity_score"], errors="coerce")

    if vendors.empty:
        pipeline_value = 128.4
        avg_yield = 8.91
        high_risk = 14
        active_vendors = 42
    else:
        pipeline_value = round(vendors["annual_equipment_sales"].sum() / 1000, 1)
        avg_yield = round(vendors["risk_adjusted_yield"].mean(), 2)
        high_risk = int((vendors["live_priority_score"] < 55).sum())
        active_vendors = len(vendors)

    kpi_cols = st.columns(4)
    with kpi_cols[0]:
        render_kpi_card("Opportunity Volume", f"${pipeline_value:,.1f}K", "Pipeline size across ranked vendors", "blue")
    with kpi_cols[1]:
        render_kpi_card("Top Vendor Score", f"{vendors['live_priority_score'].max():.1f}", "Best-ranked vendor on the current signal set", "amber")
    with kpi_cols[2]:
        render_kpi_card("Retention Opportunities", f"{retention['retention_score'].notna().sum()}", "Accounts with cross-sell readiness", "green")
    with kpi_cols[3]:
        render_kpi_card("Active Outreach Drafts", f"{max(4, min(12, len(retention))) }", "Drafts ready for human review", "red")

    render_executive_analytics_layer(vendors, deals, deal_analytics, follow_up_count)

    top_row = st.columns([1.15, 0.85])
    with top_row[0]:
        st.markdown("<div class='section-heading'>How to use this demo</div>", unsafe_allow_html=True)
        action_items = [
            "Start with Vendor Intelligence to identify the highest-value vendor opportunities.",
            "Use Analytics to explain the deeper risk, margin, approval, and funnel metrics.",
            "Move into Retention and Working Capital to show account-level follow-up strategy.",
            "Finish in Outreach & Email Generator to preview manager-reviewed drafts and exports.",
        ]
        for item in action_items:
            st.markdown(f"<div class='card' style='margin-bottom:0.6rem;'><div class='badge'>Next action</div><div style='margin-top:0.38rem; color:#334155;'>{item}</div></div>", unsafe_allow_html=True)

    with top_row[1]:
        st.markdown("<div class='section-heading'>Market signals</div>", unsafe_allow_html=True)
        market_cards = st.columns(2)
        for idx, signal in enumerate(get_active_signals()[:4]):
            with market_cards[idx % 2]:
                st.markdown(f"<div class='card' style='margin-bottom:0.6rem;'><div class='badge amber'>{signal['title']}</div><div style='margin-top:0.4rem; color:#334155;'>{signal['detail']}</div></div>", unsafe_allow_html=True)
        st.markdown("<div class='section-heading'>Live market news</div>", unsafe_allow_html=True)
        render_market_news_feed()

    lower_row = st.columns([1.05, 0.95])
    with lower_row[0]:
        st.markdown("<div class='section-heading'>Top vendor opportunities</div>", unsafe_allow_html=True)
        if vendors.empty:
            st.info("Vendor data is unavailable right now.")
        else:
            top_vendors = vendors.sort_values("live_priority_score", ascending=False).head(5)[["vendor_name", "equipment_segment", "state", "live_priority_score", "risk_adjusted_yield"]].copy()
            st.dataframe(top_vendors.rename(columns={"vendor_name": "Vendor", "equipment_segment": "Segment", "state": "State", "live_priority_score": "Priority Score", "risk_adjusted_yield": "Yield"}), use_container_width=True, hide_index=True)

    with lower_row[1]:
        st.markdown("<div class='section-heading'>Retention / working capital watchlist</div>", unsafe_allow_html=True)
        if retention.empty:
            st.info("Retention data is unavailable right now.")
        else:
            top_retention = retention.sort_values("retention_score", ascending=False).head(5)[["customer_name", "industry", "retention_score", "recommended_offer"]].copy()
            st.dataframe(top_retention.rename(columns={"customer_name": "Account", "industry": "Industry", "retention_score": "Retention Score", "recommended_offer": "Recommended Offer"}), use_container_width=True, hide_index=True)

    st.markdown("<div class='section-heading'>Deal flow snapshot</div>", unsafe_allow_html=True)
    snapshot_cols = st.columns(3)
    with snapshot_cols[0]:
        st.metric("Today’s Review Queue", "7 deals")
    with snapshot_cols[1]:
        st.metric("Human Review Required", "3")
    with snapshot_cols[2]:
        st.metric("Export-ready Briefings", "5")

    st.button("Start Walkthrough", on_click=lambda: st.session_state.update({"walkthrough_active": True, "walkthrough_step": 0}), use_container_width=True)
    render_governance_summary()
    show_walkthrough()


def render_deal_monitor_page() -> None:
    render_page_header(
        "Deal Monitor / Export Center",
        "Model new structures, review saved deals, and package the next briefing for leadership or the credit team.",
        status_label="Review ready",
    )
    render_demo_disclaimer()

    left_col, right_col = st.columns([0.95, 1.05], gap="large")
    with left_col:
        st.markdown("<div class='section-heading'>Structure a deal</div>", unsafe_allow_html=True)
        deal_size = st.slider("Deal Size ($)", 50_000, 5_000_000, 500_000, 50_000)
        equipment = st.selectbox("Equipment Segment", ["Construction", "Specialty Vehicles", "Manufacturing", "Municipal Equipment"])
        credit_band = st.selectbox("Customer Credit Band", ["620-659", "660-679", "680-719", "720-759", "760+"])
        requested_term_months = st.slider("Requested Term (Months)", 12, 72, 36, 6)
        collateral_strength = st.slider("Collateral Strength Index", 1, 10, 6)
        annual_revenue = st.slider("Annual Revenue ($)", 250_000, 20_000_000, 2_500_000, 250_000)

        action_row = st.columns(2)
        with action_row[0]:
            if st.button("Generate Recommendation", use_container_width=True):
                log_event("UNDERWRITING: Recommendation generated.")
        with action_row[1]:
            if st.button("Save Deal", use_container_width=True):
                recommendation = recommend_deal_structure(DealInput(deal_size=deal_size, equipment_segment=equipment, credit_band=credit_band))
                saved_deal = {
                    "deal_id": "",
                    "vendor_name": f"{equipment} Demo Deal",
                    "deal_size": deal_size,
                    "equipment_segment": equipment,
                    "credit_band": credit_band,
                    "requested_term_months": requested_term_months,
                    "collateral_strength": collateral_strength,
                    "annual_revenue": annual_revenue,
                    "approval_probability_pct": recommendation["approval_probability_pct"],
                    "recommended_structure": recommendation["recommended_structure"],
                    "rate_range": recommendation["rate_range"],
                    "expected_margin": recommendation["expected_margin"],
                    "risk_notes": recommendation["risk_notes"],
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                }
                save_deal(saved_deal)
                st.session_state.current_deal = saved_deal
                st.success("Deal saved to local bookmarks.")
                log_event("BOOKMARK: Deal saved locally.")

    with right_col:
        recommendation = recommend_deal_structure(DealInput(deal_size=deal_size, equipment_segment=equipment, credit_band=credit_band))
        approval_probability = int(recommendation["approval_probability_pct"])
        grade = risk_grade(approval_probability)
        margin_pct = float(recommendation["expected_margin"].rstrip("%"))
        st.session_state.current_deal = {
            "deal_id": st.session_state.current_deal.get("deal_id", "current") if st.session_state.current_deal else "current",
            "vendor_name": f"{equipment} Demo Deal",
            "deal_size": deal_size,
            "equipment_segment": equipment,
            "credit_band": credit_band,
            "requested_term_months": requested_term_months,
            "collateral_strength": collateral_strength,
            "annual_revenue": annual_revenue,
            "approval_probability_pct": recommendation["approval_probability_pct"],
            "recommended_structure": recommendation["recommended_structure"],
            "rate_range": recommendation["rate_range"],
            "expected_margin": recommendation["expected_margin"],
            "risk_notes": recommendation["risk_notes"],
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        }

        st.markdown("<div class='section-heading'>Recommendation snapshot</div>", unsafe_allow_html=True)
        st.markdown(
            f"<div class='card'><div class='badge positive'>Risk grade {grade}</div><div style='margin-top:0.5rem; color:#334155;'>Recommended structure: <strong>{recommendation['recommended_structure']}</strong></div><div style='margin-top:0.28rem; color:#334155;'>Rate range: {recommendation['rate_range']}</div><div style='margin-top:0.28rem; color:#334155;'>Expected margin: {recommendation['expected_margin']}</div></div>",
            unsafe_allow_html=True,
        )

        metric_cols = st.columns(3)
        with metric_cols[0]:
            st.metric("Approval Probability", f"{approval_probability}%")
        with metric_cols[1]:
            irr = round(8.6 + (approval_probability / 100) * 1.7 - (requested_term_months / 120) * 0.25, 2)
            st.metric("IRR", f"{irr:.2f}%")
        with metric_cols[2]:
            npv = round((deal_size / 1000) * (approval_probability / 100) * 0.46 - max(0, collateral_strength - 7) * 1200, 2)
            st.metric("NPV", f"${npv:,.0f}")

        st.markdown("<div class='section-heading'>Saved deals</div>", unsafe_allow_html=True)
        saved_deals = load_saved_deals()
        if saved_deals:
            saved_df = pd.DataFrame(saved_deals)
            st.dataframe(saved_df[["deal_id", "vendor_name", "deal_size", "approval_probability_pct", "recommended_structure"]].rename(columns={"deal_size": "Deal Size", "approval_probability_pct": "Approval %", "recommended_structure": "Structure"}), use_container_width=True, hide_index=True)
        else:
            st.info("No deals saved yet. Use Save Deal to bookmark a structure.")

        if st.session_state.selected_deal_choice:
            selected_deal = next((deal for deal in saved_deals if deal.get("deal_id") == st.session_state.selected_deal_choice), None)
            if selected_deal:
                render_deal_summary(selected_deal)


if st.session_state.current_page == "Home":
    render_home_page()
elif st.session_state.current_page == "Vendor Intelligence":
    render_page_header("Vendor Intelligence", "Screen vendors by segment, risk, whitespace, and market signal impact.", status_label="Live")
    render_demo_disclaimer()
    render_vendor_intelligence()
elif st.session_state.current_page == "Analytics":
    render_page_header("Analytics", "Interactive drill-downs for vendor pipeline, deal risk, expected loss, and retention timing.", status_label="Synthetic metrics")
    render_demo_disclaimer()
    render_procurement_analytics_page()
elif st.session_state.current_page == "Retention":

    render_page_header("Retention", "Prioritize account follow-up, replacement timing, and manager-reviewed campaign bundles.", status_label="Human review")
    render_demo_disclaimer()
    render_retention_page()
elif st.session_state.current_page == "Working Capital":
    render_page_header("Working Capital", "Surface synthetic working-capital opportunities, penetration, ticket size, and funding funnel metrics.", status_label="Proxy analytics")
    render_demo_disclaimer()
    render_working_capital_page()
elif st.session_state.current_page == "Outreach & Email Generator":
    render_page_header("Outreach & Email Generator", "Preview bank-safe vendor, retention, and working-capital outreach drafts with export support.", status_label="Draft only")
    render_demo_disclaimer()
    render_outreach_email_page()
else:
    render_deal_monitor_page()
