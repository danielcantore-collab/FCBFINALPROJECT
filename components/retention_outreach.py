from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[1]


def _build_outreach_draft(row: pd.Series, tone: str = "balanced") -> str:
    intro = "Thanks for the continued partnership."
    if tone == "confident":
        intro = "Your equipment financing needs continue to evolve, and we are well-positioned to support them."
    elif tone == "direct":
        intro = "I wanted to flag a timing opportunity for your next equipment need."

    return (
        f"Subject: Checking in on your {row['industry']} equipment plans\n\n"
        f"Hi {row['customer_name']} team,\n\n"
        f"{intro} We are reviewing a few financing options that may fit your current fleet and working capital needs.\n\n"
        f"Based on the account profile, the recommended angle is: {row['recommended_offer']}.\n\n"
        f"Would you be open to a short call with your relationship manager next week?\n\n"
        f"Best,\nYour Equipment Finance Team\n\n"
        "[Draft only — requires relationship manager review before sending.]"
    )


def render_retention_working_capital() -> None:
    retention = pd.read_csv(BASE_DIR / "top30_retention_outreach.csv")
    if retention.empty:
        st.warning("Retention data is unavailable right now.")
        return

    retention = retention.copy()
    retention["account_name"] = retention["customer_name"].astype(str)
    retention["retention_score"] = pd.to_numeric(retention["retention_opportunity_score"], errors="coerce")
    retention["urgency"] = retention["suggested_outreach_timing"].astype(str)

    kpi_cols = st.columns(4)
    with kpi_cols[0]:
        st.markdown("<div class='kpi-card blue'><div class='kpi-label'>Highest retention score</div><div class='kpi-value'>" + str(round(retention["retention_score"].max(), 1)) + "</div><div class='kpi-detail'>Top-ranked account for cross-sell timing</div></div>", unsafe_allow_html=True)
    with kpi_cols[1]:
        st.markdown("<div class='kpi-card amber'><div class='kpi-label'>Immediate outreach</div><div class='kpi-value'>" + str(int((retention["urgency"].str.contains("Immediate", case=False)).sum())) + "</div><div class='kpi-detail'>Accounts flagged for next 2 weeks</div></div>", unsafe_allow_html=True)
    with kpi_cols[2]:
        st.markdown("<div class='kpi-card green'><div class='kpi-label'>Replacement window</div><div class='kpi-value'>" + str(int((retention["relationship_manager_notes"].str.contains("replacement", case=False)).sum())) + "</div><div class='kpi-detail'>Accounts with near-term replacement need</div></div>", unsafe_allow_html=True)
    with kpi_cols[3]:
        st.markdown("<div class='kpi-card red'><div class='kpi-label'>Human review required</div><div class='kpi-value'>100%</div><div class='kpi-detail'>Rates and terms remain illustrative</div></div>", unsafe_allow_html=True)

    selected_accounts = st.multiselect("Select accounts for the next bundle", options=retention["account_name"].tolist(), default=retention["account_name"].head(5).tolist())
    if selected_accounts:
        selected_df = retention[retention["account_name"].isin(selected_accounts)]
        avg_score = round(float(selected_df["retention_score"].mean()), 1)
        st.markdown(f"<div class='card'><div class='badge positive'>Bundle summary</div><div style='margin-top:0.42rem; color:#334155;'>Accounts selected: <strong>{len(selected_df)}</strong> · Average retention score: <strong>{avg_score}</strong></div></div>", unsafe_allow_html=True)

    table_df = retention[["account_name", "industry", "retention_score", "urgency", "relationship_manager_notes"]].copy()
    st.markdown("<div class='section-heading'>Ranked opportunity list</div>", unsafe_allow_html=True)
    st.dataframe(table_df.rename(columns={"account_name": "Account", "industry": "Industry", "retention_score": "Retention Score", "urgency": "Urgency", "relationship_manager_notes": "Manager Notes"}), use_container_width=True, hide_index=True)

    st.markdown("<div class='section-heading'>Working capital fit and outreach notes</div>", unsafe_allow_html=True)
    for _, row in retention.sort_values("retention_score", ascending=False).iterrows():
        with st.expander(f"{row['account_name']} • {row['urgency']}"):
            st.markdown(f"<div class='card'><div style='color:#334155;'><strong>Recommended offer:</strong> {row['recommended_offer']}</div><div style='margin-top:0.35rem; color:#334155;'><strong>Manager notes:</strong> {row['relationship_manager_notes']}</div><div style='margin-top:0.35rem; color:#334155;'><strong>Suggested outreach timing:</strong> {row['suggested_outreach_timing']}</div></div>", unsafe_allow_html=True)


def render_outreach_studio() -> None:
    retention = pd.read_csv(BASE_DIR / "top30_retention_outreach.csv")
    if retention.empty:
        st.warning("Retention data is unavailable right now.")
        return

    retention = retention.copy()
    retention["account_name"] = retention["customer_name"].astype(str)
    retention["retention_score"] = pd.to_numeric(retention["retention_opportunity_score"], errors="coerce")
    account = st.selectbox("Select an account", retention["account_name"].tolist())
    row = retention[retention["account_name"] == account].iloc[0]
    tone = st.selectbox("Tone", ["balanced", "confident", "direct"])
    draft = _build_outreach_draft(row, tone=tone)

    st.markdown("<div class='card'><div class='badge'>Bank-safe draft</div><div style='margin-top:0.45rem; color:#334155;'>The draft below is illustrative only and should be reviewed before sending.</div></div>", unsafe_allow_html=True)
    st.text_area("Draft email", value=draft, height=300, key=f"outreach_draft_{row['customer_id']}")

    st.markdown("<div class='section-heading'>Guardrails</div>", unsafe_allow_html=True)
    st.markdown(
        """
        - Do not promise approval.
        - Do not guarantee rates or terms.
        - Do not request sensitive information by email.
        - Draft only; human review required.
        """,
        unsafe_allow_html=True,
    )

    if st.button("Regenerate angle"):
        st.session_state[f"outreach_draft_{row['customer_id']}"] = _build_outreach_draft(row, tone=tone)
        st.success("Draft refreshed with a new angle.")
