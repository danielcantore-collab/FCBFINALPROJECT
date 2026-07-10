from pathlib import Path
from typing import Any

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


def _band_priority(score: float) -> str:
    if score >= 75:
        return "High"
    if score >= 55:
        return "Medium"
    return "Low"


def _band_credit(score: float) -> str:
    if score >= 82:
        return "Prime"
    if score >= 65:
        return "Near Prime"
    return "Review"


@st.cache_data(show_spinner=False)
def build_analytics_frames() -> dict[str, pd.DataFrame]:
    vendors = _read_csv("ranked_vendors.csv")
    deals = _read_csv("deals.csv")
    retention = _read_csv("retention_accounts.csv")
    outreach = _read_csv("top30_retention_outreach.csv")

    if not vendors.empty:
        vendors = vendors.copy()
        vendors["priority_score"] = _numeric(vendors, "computed_priority_score").round(1)
        vendors["priority_band"] = vendors["priority_score"].apply(_band_priority)
        vendors["annual_sales"] = _numeric(vendors, "annual_equipment_sales")
        vendors["approval_rate"] = _numeric(vendors, "expected_approval_rate_pct")
        vendors["funded_volume_proxy"] = (
            _numeric(vendors, "estimated_monthly_applications")
            * (_numeric(vendors, "expected_approval_rate_pct") / 100)
            * APPROVAL_TO_FUNDING_PROXY
            * _numeric(vendors, "avg_equipment_ticket")
        )
        vendors["expected_loss_proxy"] = vendors["funded_volume_proxy"] * (_numeric(vendors, "vendor_risk_score") / 100) * 0.18
        vendors["risk_adjusted_margin_proxy"] = vendors["funded_volume_proxy"] * (_numeric(vendors, "expected_yield_pct") / 100) - vendors["expected_loss_proxy"]
        vendors["funnel_stage"] = pd.cut(
            vendors["priority_score"],
            bins=[-1, 50, 65, 80, 101],
            labels=["Identified", "Engaged", "Active", "Strategic"],
        ).astype(str)

    if not deals.empty:
        deals = deals.copy()
        if not vendors.empty and "vendor_id" in deals.columns:
            deals = deals.merge(vendors[["vendor_id", "vendor_name", "state"]], on="vendor_id", how="left")
        deals["approval_probability"] = _numeric(deals, "approval_probability_pct")
        deals["credit_band"] = deals["approval_probability"].apply(_band_credit)
        deals["pd_proxy"] = ((100 - deals["approval_probability"]) / 100).clip(0.01, 0.75)
        deals["lgd_proxy"] = ((100 - _numeric(deals, "collateral_strength_score", 50)) / 100).clip(0.15, 0.85)
        deals["expected_loss_proxy"] = deals["pd_proxy"] * deals["lgd_proxy"] * _numeric(deals, "deal_size")
        deals["funded_proxy"] = deals["approval_probability"] >= 62
        deals["approval_status"] = deals["approval_probability"].apply(lambda value: "Approved" if value >= 62 else "Review")
        deals["risk_adjusted_margin_proxy"] = _numeric(deals, "expected_margin") - deals["expected_loss_proxy"]
        deals["term_bucket"] = _numeric(deals, "requested_term_months").astype(int).astype(str) + " months"
        deals["days_to_decision_proxy"] = (9 - deals["approval_probability"] / 15 + _numeric(deals, "industry_risk_score") / 22).clip(1, 12).round(1)

    if not retention.empty:
        retention = retention.copy()
        if not vendors.empty and {"vendor_id", "vendor_name", "equipment_segment"}.issubset(vendors.columns):
            retention = retention.merge(
                vendors[["vendor_id", "vendor_name", "equipment_segment"]],
                left_on="original_vendor_id",
                right_on="vendor_id",
                how="left",
            )
        window = _numeric(retention, "estimated_replacement_window_days", 365)
        retention["replacement_bucket"] = pd.cut(
            window,
            bins=[-1, 30, 60, 90, 180, 9999],
            labels=["0-30", "31-60", "61-90", "91-180", "180+"],
        ).astype(str)
        retention["replacement_timing_score"] = (100 - window / 2.4).clip(10, 100).round(1)
        retention["retention_score"] = (
            _numeric(retention, "working_capital_fit_score") * 0.35
            + _numeric(retention, "payment_behavior_score") * 0.25
            + retention["replacement_timing_score"] * 0.25
            + _numeric(retention, "churn_risk_score") * 0.15
        ).clip(0, 100)

    if not outreach.empty:
        outreach = outreach.copy()
        outreach["retention_score"] = _numeric(outreach, "retention_opportunity_score")
        outreach["urgency"] = outreach["suggested_outreach_timing"].astype(str)

    return {"vendors": vendors, "deals": deals, "retention": retention, "outreach": outreach}


def _filtered_vendors(vendors: pd.DataFrame) -> pd.DataFrame:
    if vendors.empty:
        return vendors
    filter_cols = st.columns([0.32, 0.32, 0.22, 0.14])
    with filter_cols[0]:
        selected_segments = st.multiselect(
            "Segments",
            sorted(vendors["equipment_segment"].dropna().unique().tolist()),
            default=sorted(vendors["equipment_segment"].dropna().unique().tolist()),
            key="analytics_segments",
        )
    with filter_cols[1]:
        selected_states = st.multiselect(
            "States",
            sorted(vendors["state"].dropna().unique().tolist()),
            default=sorted(vendors["state"].dropna().unique().tolist())[:8],
            key="analytics_states",
        )
    with filter_cols[2]:
        selected_bands = st.multiselect("Priority", ["High", "Medium", "Low"], default=["High", "Medium"], key="analytics_priority_bands")
    with filter_cols[3]:
        top_n = st.slider("Top N", 5, 30, 15, key="analytics_top_n")

    return vendors[
        vendors["equipment_segment"].isin(selected_segments)
        & vendors["state"].isin(selected_states)
        & vendors["priority_band"].isin(selected_bands)
    ].sort_values("priority_score", ascending=False).head(top_n)


def render_analytics_dashboard() -> None:
    frames = build_analytics_frames()
    vendors = frames["vendors"]
    deals = frames["deals"]
    retention = frames["retention"]

    if vendors.empty and deals.empty:
        st.warning("Analytics data is unavailable. Check ranked_vendors.csv and deals.csv.")
        return

    st.markdown(
        "<div class='proxy-note'>Synthetic/demo proxies are labeled in chart titles and table columns. No CSV schema was changed.</div>",
        unsafe_allow_html=True,
    )

    filtered_vendors = _filtered_vendors(vendors)
    total_pipeline = float(_numeric(filtered_vendors, "funded_volume_proxy").sum())
    expected_loss = float(_numeric(deals, "expected_loss_proxy").sum()) if not deals.empty else float(_numeric(filtered_vendors, "expected_loss_proxy").sum())
    avg_approval = float(_numeric(deals, "approval_probability").mean()) if not deals.empty else float(_numeric(filtered_vendors, "approval_rate").mean())
    human_review = float(deals.get("human_review_required", pd.Series(False, index=deals.index)).astype(bool).mean() * 100) if not deals.empty else 0.0

    kpi_cols = st.columns(4)
    with kpi_cols[0]:
        render_kpi_card("Projected Funded Volume", _currency(total_pipeline), "Monthly proxy from applications, approvals, and ticket size", "blue")
    with kpi_cols[1]:
        render_kpi_card("Expected Loss", _currency(expected_loss), "Synthetic PD x LGD x EAD demo calculation", "red")
    with kpi_cols[2]:
        render_kpi_card("Avg Approval Probability", f"{avg_approval:.1f}%", "Deal-level average, where available", "green")
    with kpi_cols[3]:
        render_kpi_card("Human Review Rate", f"{human_review:.1f}%", "Deals flagged for manual review", "amber")

    vendor_tab, risk_tab, retention_tab, tables_tab = st.tabs(["Vendor Pipeline", "Deal Risk", "Retention Timing", "Drill-Down Tables"])

    with vendor_tab:
        if filtered_vendors.empty:
            st.info("No vendors match the current analytics filters.")
        else:
            chart_cols = st.columns([0.5, 0.5], gap="large")
            with chart_cols[0]:
                st.markdown("<div class='section-heading'>Priority score by segment</div>", unsafe_allow_html=True)
                segment_score = filtered_vendors.groupby("equipment_segment", as_index=False)["priority_score"].mean().sort_values("priority_score", ascending=False)
                st.altair_chart(
                    alt.Chart(segment_score)
                    .mark_bar(color="#2f6df6", cornerRadiusEnd=4)
                    .encode(
                        x=alt.X("priority_score:Q", title="Average Priority"),
                        y=alt.Y("equipment_segment:N", sort="-x", title="Segment"),
                        tooltip=["equipment_segment", alt.Tooltip("priority_score:Q", format=".1f")],
                    )
                    .properties(height=300),
                    use_container_width=True,
                )
            with chart_cols[1]:
                st.markdown("<div class='section-heading'>Growth vs risk</div>", unsafe_allow_html=True)
                st.altair_chart(
                    alt.Chart(filtered_vendors)
                    .mark_circle(opacity=0.78, stroke="#ffffff", strokeWidth=0.5)
                    .encode(
                        x=alt.X("growth_rate_pct:Q", title="Growth Rate %"),
                        y=alt.Y("vendor_risk_score:Q", title="Risk Score"),
                        size=alt.Size("funded_volume_proxy:Q", title="Funded Volume Proxy", scale=alt.Scale(range=[70, 700])),
                        color=alt.Color("equipment_segment:N", title="Segment"),
                        tooltip=[
                            "vendor_name",
                            "state",
                            "equipment_segment",
                            alt.Tooltip("priority_score:Q", format=".1f"),
                            alt.Tooltip("funded_volume_proxy:Q", format="$,.0f"),
                        ],
                    )
                    .properties(height=300),
                    use_container_width=True,
                )

            chart_cols = st.columns([0.48, 0.52], gap="large")
            with chart_cols[0]:
                st.markdown("<div class='section-heading'>Funnel stage proxy</div>", unsafe_allow_html=True)
                funnel = filtered_vendors["funnel_stage"].value_counts().rename_axis("stage").reset_index(name="vendors")
                st.altair_chart(
                    alt.Chart(funnel)
                    .mark_bar(color="#f6b73c", cornerRadiusEnd=4)
                    .encode(x=alt.X("vendors:Q"), y=alt.Y("stage:N", sort=["Strategic", "Active", "Engaged", "Identified"]), tooltip=["stage", "vendors"])
                    .properties(height=250),
                    use_container_width=True,
                )
            with chart_cols[1]:
                st.markdown("<div class='section-heading'>Financing whitespace by segment</div>", unsafe_allow_html=True)
                whitespace = filtered_vendors.groupby("equipment_segment", as_index=False)["financing_whitespace"].mean()
                st.altair_chart(
                    alt.Chart(whitespace)
                    .mark_bar(color="#20c997", cornerRadiusEnd=4)
                    .encode(
                        x=alt.X("financing_whitespace:Q", title="Avg Whitespace %"),
                        y=alt.Y("equipment_segment:N", sort="-x", title="Segment"),
                        tooltip=["equipment_segment", alt.Tooltip("financing_whitespace:Q", format=".1f")],
                    )
                    .properties(height=250),
                    use_container_width=True,
                )

    with risk_tab:
        if deals.empty:
            st.info("Deal-level charts are unavailable because deals.csv was not found.")
        else:
            risk_cols = st.columns(2, gap="large")
            with risk_cols[0]:
                st.markdown("<div class='section-heading'>Deal size vs approval probability</div>", unsafe_allow_html=True)
                st.altair_chart(
                    alt.Chart(deals)
                    .mark_circle(opacity=0.72)
                    .encode(
                        x=alt.X("deal_size:Q", title="Deal Size"),
                        y=alt.Y("approval_probability:Q", title="Approval Probability"),
                        color=alt.Color("equipment_segment:N", title="Segment"),
                        tooltip=["deal_id", "vendor_name", "equipment_segment", alt.Tooltip("deal_size:Q", format="$,.0f"), alt.Tooltip("approval_probability:Q", format=".1f")],
                    )
                    .properties(height=310),
                    use_container_width=True,
                )
            with risk_cols[1]:
                st.markdown("<div class='section-heading'>Expected loss by segment</div>", unsafe_allow_html=True)
                loss = deals.groupby("equipment_segment", as_index=False)["expected_loss_proxy"].sum().sort_values("expected_loss_proxy", ascending=False)
                st.altair_chart(
                    alt.Chart(loss)
                    .mark_bar(color="#ef4444", cornerRadiusEnd=4)
                    .encode(
                        x=alt.X("expected_loss_proxy:Q", title="Expected Loss Proxy"),
                        y=alt.Y("equipment_segment:N", sort="-x", title="Segment"),
                        tooltip=["equipment_segment", alt.Tooltip("expected_loss_proxy:Q", format="$,.0f")],
                    )
                    .properties(height=310),
                    use_container_width=True,
                )

            risk_cols = st.columns(3, gap="large")
            with risk_cols[0]:
                review = deals.groupby("equipment_segment", as_index=False)["human_review_required"].mean()
                review["human_review_rate"] = review["human_review_required"] * 100
                st.markdown("<div class='section-heading'>Human review rate</div>", unsafe_allow_html=True)
                st.altair_chart(
                    alt.Chart(review).mark_bar(color="#f97316").encode(x=alt.X("human_review_rate:Q", title="Review %"), y=alt.Y("equipment_segment:N", sort="-x"), tooltip=["equipment_segment", alt.Tooltip("human_review_rate:Q", format=".1f")]).properties(height=240),
                    use_container_width=True,
                )
            with risk_cols[1]:
                st.markdown("<div class='section-heading'>Approval band mix</div>", unsafe_allow_html=True)
                band = deals["credit_band"].value_counts().rename_axis("credit_band").reset_index(name="deals")
                st.altair_chart(
                    alt.Chart(band).mark_bar(color="#2f6df6").encode(x=alt.X("credit_band:N", title="Credit Band"), y=alt.Y("deals:Q"), tooltip=["credit_band", "deals"]).properties(height=240),
                    use_container_width=True,
                )
            with risk_cols[2]:
                st.markdown("<div class='section-heading'>Term distribution</div>", unsafe_allow_html=True)
                terms = deals["term_bucket"].value_counts().rename_axis("term").reset_index(name="deals")
                st.altair_chart(
                    alt.Chart(terms).mark_bar(color="#20c997").encode(x=alt.X("term:N", sort=None), y=alt.Y("deals:Q"), tooltip=["term", "deals"]).properties(height=240),
                    use_container_width=True,
                )

    with retention_tab:
        if retention.empty:
            st.info("Retention timing charts are unavailable because retention_accounts.csv was not found.")
        else:
            ret_cols = st.columns(2, gap="large")
            with ret_cols[0]:
                st.markdown("<div class='section-heading'>End-of-term window</div>", unsafe_allow_html=True)
                bucket_order = ["0-30", "31-60", "61-90", "91-180", "180+"]
                buckets = retention["replacement_bucket"].value_counts().rename_axis("window").reset_index(name="accounts")
                st.altair_chart(
                    alt.Chart(buckets)
                    .mark_bar(color="#f6b73c")
                    .encode(x=alt.X("window:N", sort=bucket_order), y=alt.Y("accounts:Q"), tooltip=["window", "accounts"])
                    .properties(height=300),
                    use_container_width=True,
                )
            with ret_cols[1]:
                st.markdown("<div class='section-heading'>Replacement timing score</div>", unsafe_allow_html=True)
                st.altair_chart(
                    alt.Chart(retention)
                    .mark_bar(color="#2f6df6")
                    .encode(
                        x=alt.X("replacement_timing_score:Q", bin=alt.Bin(maxbins=12), title="Timing Score"),
                        y=alt.Y("count():Q", title="Accounts"),
                        tooltip=[alt.Tooltip("count():Q", title="Accounts")],
                    )
                    .properties(height=300),
                    use_container_width=True,
                )

    with tables_tab:
        table_tabs = st.tabs(["Vendor Summary", "Deal Level", "Retention Accounts"])
        with table_tabs[0]:
            if not filtered_vendors.empty:
                st.dataframe(
                    filtered_vendors[
                        [
                            "vendor_name",
                            "equipment_segment",
                            "state",
                            "priority_score",
                            "annual_sales",
                            "approval_rate",
                            "expected_loss_proxy",
                            "risk_adjusted_margin_proxy",
                        ]
                    ].rename(
                        columns={
                            "vendor_name": "Vendor",
                            "equipment_segment": "Segment",
                            "priority_score": "Priority",
                            "annual_sales": "Annual Sales",
                            "approval_rate": "Approval Rate %",
                            "expected_loss_proxy": "Expected Loss Proxy",
                            "risk_adjusted_margin_proxy": "Risk-Adjusted Margin Proxy",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
        with table_tabs[1]:
            if not deals.empty:
                st.dataframe(
                    deals[
                        [
                            "deal_id",
                            "vendor_name",
                            "equipment_segment",
                            "requested_term_months",
                            "recommended_rate_pct",
                            "deal_size",
                            "approval_probability",
                            "expected_loss_proxy",
                            "days_to_decision_proxy",
                        ]
                    ].rename(
                        columns={
                            "deal_id": "Deal",
                            "vendor_name": "Vendor",
                            "equipment_segment": "Segment",
                            "requested_term_months": "Term",
                            "recommended_rate_pct": "Rate %",
                            "deal_size": "Deal Size",
                            "approval_probability": "Approval %",
                            "expected_loss_proxy": "Expected Loss Proxy",
                            "days_to_decision_proxy": "Days to Decision Proxy",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
        with table_tabs[2]:
            if not retention.empty:
                st.dataframe(
                    retention[
                        [
                            "customer_name",
                            "industry",
                            "vendor_name",
                            "retention_score",
                            "replacement_bucket",
                            "working_capital_fit_score",
                            "churn_risk_score",
                            "recommended_offer",
                        ]
                    ].rename(
                        columns={
                            "customer_name": "Account",
                            "vendor_name": "Original Vendor",
                            "retention_score": "Retention Score",
                            "replacement_bucket": "Window",
                            "working_capital_fit_score": "WC Fit",
                            "churn_risk_score": "Churn Risk",
                            "recommended_offer": "Recommended Offer",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
