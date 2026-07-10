from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from components.ui_helpers import render_kpi_card

BASE_DIR = Path(__file__).resolve().parents[1]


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
def load_retention_frame() -> pd.DataFrame:
    outreach = _read_csv("top30_retention_outreach.csv")
    accounts = _read_csv("retention_accounts.csv")
    if outreach.empty:
        return outreach

    frame = outreach.copy()
    frame["account_name"] = frame["customer_name"].astype(str)
    frame["retention_score"] = _numeric(frame, "retention_opportunity_score")
    frame["urgency"] = frame["suggested_outreach_timing"].astype(str)
    frame["outreach_status"] = "Draft ready - human review"

    if not accounts.empty and "customer_id" in accounts.columns:
        account_cols = [
            "customer_id",
            "remaining_balance",
            "estimated_replacement_window_days",
            "working_capital_fit_score",
            "churn_risk_score",
            "payment_behavior_score",
        ]
        frame = frame.merge(accounts[[col for col in account_cols if col in accounts.columns]], on="customer_id", how="left")
    frame["replacement_window"] = _numeric(frame, "estimated_replacement_window_days", 180)
    frame["guardrail"] = "Standard review"
    frame.loc[_numeric(frame, "churn_risk_score") >= 55, "guardrail"] = "Manager review"
    frame.loc[frame["replacement_window"] <= 90, "guardrail"] = "Urgent replacement"
    return frame


def render_retention_page() -> None:
    retention = load_retention_frame()
    if retention.empty:
        st.warning("Retention data is unavailable right now.")
        return

    timing_options = sorted(retention["urgency"].dropna().unique().tolist())
    industry_options = sorted(retention["industry"].dropna().unique().tolist())
    filter_cols = st.columns([0.35, 0.35, 0.3])
    with filter_cols[0]:
        selected_industries = st.multiselect("Industries", industry_options, default=industry_options, key="retention_industries")
    with filter_cols[1]:
        selected_timing = st.multiselect("Outreach timing", timing_options, default=timing_options, key="retention_timing")
    with filter_cols[2]:
        min_score = st.slider("Minimum retention score", 0, 100, 60, key="retention_score_floor")

    filtered = retention[
        retention["industry"].isin(selected_industries)
        & retention["urgency"].isin(selected_timing)
        & (retention["retention_score"] >= min_score)
    ].sort_values("retention_score", ascending=False)

    balance = float(_numeric(filtered, "remaining_balance").sum())
    urgent = int((filtered["replacement_window"] <= 90).sum())
    manager_review = int((filtered["guardrail"] == "Manager review").sum())

    kpi_cols = st.columns(4)
    with kpi_cols[0]:
        render_kpi_card("Accounts in View", f"{len(filtered)}", "Filtered retention opportunity queue", "blue")
    with kpi_cols[1]:
        render_kpi_card("Balance in View", _currency(balance), "Synthetic remaining balance from retention accounts", "green")
    with kpi_cols[2]:
        render_kpi_card("Urgent Windows", f"{urgent}", "Replacement window within 90 days", "amber")
    with kpi_cols[3]:
        render_kpi_card("Manager Review", f"{manager_review}", "Higher churn or relationship-risk guardrail", "red")

    chart_cols = st.columns([0.48, 0.52], gap="large")
    with chart_cols[0]:
        st.markdown("<div class='section-heading'>Retention score by industry</div>", unsafe_allow_html=True)
        industry_score = filtered.groupby("industry", as_index=False)["retention_score"].mean().sort_values("retention_score", ascending=False)
        st.altair_chart(
            alt.Chart(industry_score)
            .mark_bar(color="#2f6df6", cornerRadiusEnd=4)
            .encode(
                x=alt.X("retention_score:Q", title="Average Score"),
                y=alt.Y("industry:N", sort="-x", title="Industry"),
                tooltip=["industry", alt.Tooltip("retention_score:Q", format=".1f")],
            )
            .properties(height=320),
            use_container_width=True,
        )
    with chart_cols[1]:
        st.markdown("<div class='section-heading'>Working-capital fit vs churn risk</div>", unsafe_allow_html=True)
        st.altair_chart(
            alt.Chart(filtered)
            .mark_circle(opacity=0.76, stroke="#ffffff", strokeWidth=0.5)
            .encode(
                x=alt.X("churn_risk_score:Q", title="Churn Risk"),
                y=alt.Y("working_capital_fit_score:Q", title="Working Capital Fit"),
                size=alt.Size("remaining_balance:Q", title="Remaining Balance", scale=alt.Scale(range=[70, 700])),
                color=alt.Color("guardrail:N", title="Guardrail"),
                tooltip=["account_name", "industry", "guardrail", alt.Tooltip("retention_score:Q", format=".1f")],
            )
            .properties(height=320),
            use_container_width=True,
        )

    st.markdown("<div class='section-heading'>Retention action queue</div>", unsafe_allow_html=True)
    st.dataframe(
        filtered[
            [
                "account_name",
                "industry",
                "retention_score",
                "urgency",
                "replacement_window",
                "working_capital_fit_score",
                "guardrail",
                "outreach_status",
                "recommended_offer",
            ]
        ].rename(
            columns={
                "account_name": "Account",
                "retention_score": "Retention Score",
                "replacement_window": "Replacement Window Days",
                "working_capital_fit_score": "WC Fit",
                "outreach_status": "Outreach Status",
                "recommended_offer": "Recommended Offer",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("<div class='section-heading'>Campaign builder</div>", unsafe_allow_html=True)
    selected_accounts = st.multiselect(
        "Select accounts for a manager-reviewed outreach bundle",
        filtered["account_name"].tolist(),
        default=filtered["account_name"].head(5).tolist(),
        key="retention_campaign_accounts",
    )
    if selected_accounts:
        bundle = filtered[filtered["account_name"].isin(selected_accounts)]
        avg_score = float(bundle["retention_score"].mean())
        st.markdown(
            f"""
            <div class='card'>
              <div class='badge positive'>Campaign summary</div>
              <div style='margin-top:0.45rem; color:#334155;'>
                <strong>{len(bundle)}</strong> accounts selected · average retention score <strong>{avg_score:.1f}</strong>.
                Drafts remain manager-reviewed and are not sent from this demo.
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        for _, row in bundle.head(3).iterrows():
            with st.expander(f"Preview outreach - {row['account_name']}"):
                st.markdown(row.get("draft_email", "No draft available."))
