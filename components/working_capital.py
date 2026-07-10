from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from components.ui_helpers import render_kpi_card

BASE_DIR = Path(__file__).resolve().parents[1]
APPROVAL_TO_FUNDING_PROXY = 0.68


def _read_csv(name: str) -> pd.DataFrame:
    try:
        return pd.read_csv(BASE_DIR / name)
    except FileNotFoundError:
        return pd.DataFrame()


def _numeric(df: pd.DataFrame, column: str, default: float = 0.0) -> pd.Series:
    if column not in df.columns:
        return pd.Series(default, index=df.index, dtype="float64")
    return pd.to_numeric(df[column], errors="coerce").fillna(default)


def _currency(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:,.1f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:,.1f}K"
    return f"${value:,.0f}"


@st.cache_data(show_spinner=False)
def load_working_capital_frame() -> pd.DataFrame:
    accounts = _read_csv("retention_accounts.csv")
    vendors = _read_csv("ranked_vendors.csv")
    if accounts.empty:
        return accounts

    frame = accounts.copy()
    if not vendors.empty and {"vendor_id", "vendor_name", "equipment_segment"}.issubset(vendors.columns):
        frame = frame.merge(
            vendors[["vendor_id", "vendor_name", "equipment_segment", "existing_finance_coverage_pct", "avg_equipment_ticket", "expected_approval_rate_pct"]],
            left_on="original_vendor_id",
            right_on="vendor_id",
            how="left",
        )

    frame["segment"] = frame.get("equipment_segment", pd.Series("General Equipment", index=frame.index)).fillna("General Equipment")
    frame["financing_penetration_rate"] = _numeric(frame, "existing_finance_coverage_pct", 48).clip(0, 100)
    frame["working_capital_ticket_proxy"] = (_numeric(frame, "remaining_balance") * 0.16).clip(25_000, 450_000)
    frame["approval_probability_proxy"] = (
        _numeric(frame, "payment_behavior_score") * 0.52
        + _numeric(frame, "working_capital_fit_score") * 0.33
        + (100 - _numeric(frame, "churn_risk_score")) * 0.15
    ).clip(35, 96)
    frame["expected_loss_proxy"] = frame["working_capital_ticket_proxy"] * ((100 - frame["approval_probability_proxy"]) / 100) * 0.32
    frame["funding_probability_proxy"] = (frame["approval_probability_proxy"] / 100 * APPROVAL_TO_FUNDING_PROXY).clip(0, 1)
    frame["net_investment_proxy"] = frame["working_capital_ticket_proxy"] * frame["funding_probability_proxy"]
    frame["application_to_approval_proxy"] = frame["approval_probability_proxy"]
    frame["approval_to_funding_proxy"] = APPROVAL_TO_FUNDING_PROXY * 100
    frame["recommended_term_months"] = pd.cut(
        frame["working_capital_ticket_proxy"],
        bins=[0, 75_000, 175_000, 999_999_999],
        labels=[12, 24, 36],
    ).astype(int)
    return frame


def render_working_capital_page() -> None:
    frame = load_working_capital_frame()
    if frame.empty:
        st.warning("Working capital data is unavailable right now.")
        return

    segment_options = sorted(frame["segment"].dropna().unique().tolist())
    filter_cols = st.columns([0.45, 0.35, 0.2])
    with filter_cols[0]:
        selected_segments = st.multiselect("Segments", segment_options, default=segment_options, key="wc_segments")
    with filter_cols[1]:
        min_fit = st.slider("Minimum WC fit score", 0, 100, 60, key="wc_fit_floor")
    with filter_cols[2]:
        show_count = st.slider("Rows", 5, 30, 15, key="wc_rows")

    filtered = frame[
        frame["segment"].isin(selected_segments)
        & (_numeric(frame, "working_capital_fit_score") >= min_fit)
    ].sort_values("working_capital_fit_score", ascending=False)

    net_investment = float(filtered["net_investment_proxy"].sum())
    avg_ticket = float(filtered["working_capital_ticket_proxy"].mean()) if not filtered.empty else 0.0
    avg_penetration = float(filtered["financing_penetration_rate"].mean()) if not filtered.empty else 0.0
    avg_approval = float(filtered["approval_probability_proxy"].mean()) if not filtered.empty else 0.0

    kpi_cols = st.columns(4)
    with kpi_cols[0]:
        render_kpi_card("WC Opportunity Accounts", f"{len(filtered)}", "Filtered accounts with working-capital fit", "blue")
    with kpi_cols[1]:
        render_kpi_card("Net Investment Proxy", _currency(net_investment), "Ticket size x funding probability", "green")
    with kpi_cols[2]:
        render_kpi_card("Average Ticket Proxy", _currency(avg_ticket), "Synthetic working-capital advance size", "amber")
    with kpi_cols[3]:
        render_kpi_card("Avg Approval Proxy", f"{avg_approval:.1f}%", "Payment behavior, fit, and churn blend", "red" if avg_approval < 60 else "blue")

    chart_cols = st.columns([0.5, 0.5], gap="large")
    with chart_cols[0]:
        st.markdown("<div class='section-heading'>Financing penetration by segment</div>", unsafe_allow_html=True)
        penetration = filtered.groupby("segment", as_index=False)["financing_penetration_rate"].mean().sort_values("financing_penetration_rate", ascending=False)
        st.altair_chart(
            alt.Chart(penetration)
            .mark_bar(color="#2f6df6", cornerRadiusEnd=4)
            .encode(
                x=alt.X("financing_penetration_rate:Q", title="Penetration %"),
                y=alt.Y("segment:N", sort="-x", title="Segment"),
                tooltip=["segment", alt.Tooltip("financing_penetration_rate:Q", format=".1f")],
            )
            .properties(height=310),
            use_container_width=True,
        )
    with chart_cols[1]:
        st.markdown("<div class='section-heading'>Net investment by segment</div>", unsafe_allow_html=True)
        investment = filtered.groupby("segment", as_index=False)["net_investment_proxy"].sum().sort_values("net_investment_proxy", ascending=False)
        st.altair_chart(
            alt.Chart(investment)
            .mark_bar(color="#20c997", cornerRadiusEnd=4)
            .encode(
                x=alt.X("net_investment_proxy:Q", title="Net Investment Proxy"),
                y=alt.Y("segment:N", sort="-x", title="Segment"),
                tooltip=["segment", alt.Tooltip("net_investment_proxy:Q", format="$,.0f")],
            )
            .properties(height=310),
            use_container_width=True,
        )

    funnel_base = pd.DataFrame(
        {
            "stage": ["Applications", "Approved", "Funded"],
            "count": [
                len(filtered),
                int(round(len(filtered) * avg_approval / 100)),
                int(round(len(filtered) * avg_approval / 100 * APPROVAL_TO_FUNDING_PROXY)),
            ],
        }
    )
    lower_cols = st.columns([0.38, 0.62], gap="large")
    with lower_cols[0]:
        st.markdown("<div class='section-heading'>Application to funding funnel</div>", unsafe_allow_html=True)
        st.altair_chart(
            alt.Chart(funnel_base)
            .mark_bar(color="#f6b73c")
            .encode(x=alt.X("count:Q", title="Accounts"), y=alt.Y("stage:N", sort=["Applications", "Approved", "Funded"]), tooltip=["stage", "count"])
            .properties(height=260),
            use_container_width=True,
        )
    with lower_cols[1]:
        st.markdown("<div class='section-heading'>Deal drill-down</div>", unsafe_allow_html=True)
        st.dataframe(
            filtered.head(show_count)[
                [
                    "customer_id",
                    "customer_name",
                    "segment",
                    "working_capital_ticket_proxy",
                    "recommended_term_months",
                    "approval_probability_proxy",
                    "expected_loss_proxy",
                    "net_investment_proxy",
                    "recommended_offer",
                ]
            ].rename(
                columns={
                    "customer_id": "Deal / Account ID",
                    "customer_name": "Account",
                    "working_capital_ticket_proxy": "Ticket Proxy",
                    "recommended_term_months": "Term",
                    "approval_probability_proxy": "Approval Proxy %",
                    "expected_loss_proxy": "Expected Loss Proxy",
                    "net_investment_proxy": "Net Investment Proxy",
                    "recommended_offer": "Recommended Offer",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

    st.caption(
        f"Synthetic funding assumption: approval-to-funding is fixed at {APPROVAL_TO_FUNDING_PROXY * 100:.0f}% because funded working-capital outcomes are not present in the source CSVs."
    )
