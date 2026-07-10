from pathlib import Path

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


@st.cache_data(show_spinner=False)
def load_outreach_sources() -> dict[str, pd.DataFrame]:
    vendors = _read_csv("ranked_vendors.csv")
    contacts = _read_csv("vendor_contacts.csv")
    retention = _read_csv("top30_retention_outreach.csv")

    if not vendors.empty:
        vendors = vendors.copy()
        vendors["priority_score"] = _numeric(vendors, "computed_priority_score").round(1)
        vendors["account_name"] = vendors["vendor_name"].astype(str)
        vendors["audience"] = "Vendor"
    if not retention.empty:
        retention = retention.copy()
        retention["account_name"] = retention["customer_name"].astype(str)
        retention["priority_score"] = _numeric(retention, "retention_opportunity_score").round(1)
        retention["audience"] = "Retention Account"
    return {"vendors": vendors, "contacts": contacts, "retention": retention}


def _template_library() -> dict[str, str]:
    return {
        "Vendor engagement": (
            "Subject: Equipment financing partnership opportunity for {name}\n\n"
            "Hi {name} team,\n\n"
            "I wanted to share a concise financing partnership idea for your {segment} customers. "
            "Our demo model flags {name} as a high-fit vendor because of its application volume, whitespace, and growth profile.\n\n"
            "A practical next step would be a short discussion around a co-branded financing workflow for qualified buyers.\n\n"
            "Best,\nEquipment Finance Team\n\n"
            "[Synthetic draft - human review required before any real outreach.]"
        ),
        "Retention outreach": (
            "Subject: Planning ahead for your next equipment cycle\n\n"
            "Hi {name} team,\n\n"
            "We are reviewing upcoming replacement and working-capital needs for clients in {segment}. "
            "Your account is showing a strong demo retention signal, so this may be a good time to discuss options before timing becomes urgent.\n\n"
            "Would you be open to a short check-in with your relationship manager?\n\n"
            "Best,\nEquipment Finance Team\n\n"
            "[Synthetic draft - human review required before any real outreach.]"
        ),
        "Working capital proposal": (
            "Subject: Working capital options tied to your equipment plans\n\n"
            "Hi {name} team,\n\n"
            "Based on the synthetic account profile, there may be an opportunity to align working capital with upcoming equipment needs in {segment}. "
            "The goal would be to support timing, liquidity, and replacement planning without making any assumptions about final credit terms.\n\n"
            "Could we schedule a brief discovery conversation?\n\n"
            "Best,\nEquipment Finance Team\n\n"
            "[Synthetic draft - no approval, pricing, or terms are promised.]"
        ),
    }


def _build_target_frame(vendors: pd.DataFrame, retention: pd.DataFrame) -> pd.DataFrame:
    vendor_cols = pd.DataFrame()
    retention_cols = pd.DataFrame()
    if not vendors.empty:
        vendor_cols = vendors[["account_name", "audience", "equipment_segment", "priority_score", "recommended_play", "next_best_action"]].rename(
            columns={"equipment_segment": "segment", "recommended_play": "offer", "next_best_action": "action"}
        )
    if not retention.empty:
        retention_cols = retention[["account_name", "audience", "industry", "priority_score", "recommended_offer", "suggested_outreach_timing"]].rename(
            columns={"industry": "segment", "recommended_offer": "offer", "suggested_outreach_timing": "action"}
        )
    return pd.concat([vendor_cols, retention_cols], ignore_index=True)


def _render_email(name: str, segment: str, template: str) -> str:
    return _template_library()[template].format(name=name, segment=segment)


def render_outreach_email_page() -> None:
    sources = load_outreach_sources()
    vendors = sources["vendors"]
    contacts = sources["contacts"]
    retention = sources["retention"]
    targets = _build_target_frame(vendors, retention)

    if targets.empty:
        st.warning("Outreach data is unavailable right now.")
        return

    vendor_email_count = 0
    if not contacts.empty and "preferred_channel" in contacts.columns:
        vendor_email_count = int(contacts[contacts["preferred_channel"].astype(str).str.contains("Email", case=False, na=False)]["vendor_id"].nunique())

    kpi_cols = st.columns(4)
    with kpi_cols[0]:
        render_kpi_card("Available Targets", f"{len(targets)}", "Vendors plus retention accounts", "blue")
    with kpi_cols[1]:
        render_kpi_card("Vendor Email Contacts", f"{vendor_email_count}", "Vendor contacts preferring email", "green")
    with kpi_cols[2]:
        render_kpi_card("Template Library", f"{len(_template_library())}", "Vendor, retention, and working-capital drafts", "amber")
    with kpi_cols[3]:
        render_kpi_card("Send Status", "Disabled", "Preview/export only; no emails sent", "red")

    st.markdown(
        "<div class='insight-card'><strong>Compliance guardrail:</strong> This page generates synthetic drafts only. It does not send messages, promise approvals, guarantee terms, or request sensitive information.</div>",
        unsafe_allow_html=True,
    )

    generator_cols = st.columns([0.38, 0.62], gap="large")
    with generator_cols[0]:
        audience = st.radio("Audience", ["All", "Vendor", "Retention Account"], horizontal=True, key="outreach_audience")
        target_pool = targets if audience == "All" else targets[targets["audience"] == audience]
        template_name = st.selectbox("Template", list(_template_library().keys()), key="outreach_template")
        selected_name = st.selectbox("Target", target_pool["account_name"].tolist(), key="outreach_single_target")
        selected_row = target_pool[target_pool["account_name"] == selected_name].iloc[0]
        st.markdown(
            f"""
            <div class='card'>
              <div class='badge'>Selected profile</div>
              <div style='margin-top:0.45rem; color:#334155;'><strong>{selected_row['account_name']}</strong></div>
              <div style='margin-top:0.25rem; color:#475569;'>Type: {selected_row['audience']} · Segment: {selected_row['segment']}</div>
              <div style='margin-top:0.25rem; color:#475569;'>Score: {selected_row['priority_score']}</div>
              <div style='margin-top:0.35rem; color:#334155;'>{selected_row['offer']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with generator_cols[1]:
        draft = _render_email(str(selected_row["account_name"]), str(selected_row["segment"]), template_name)
        st.text_area("Preview email draft", value=draft, height=340, key="outreach_preview_text")
        st.download_button(
            "Download current draft",
            data=draft,
            file_name=f"{selected_row['account_name'].replace(' ', '_')}_draft.txt",
            mime="text/plain",
            use_container_width=True,
        )

    st.markdown("<div class='section-heading'>Batch generation</div>", unsafe_allow_html=True)
    batch_names = st.multiselect(
        "Select targets for batch preview/export",
        target_pool["account_name"].tolist(),
        default=target_pool["account_name"].head(5).tolist(),
        key="outreach_batch_targets",
    )
    if batch_names:
        batch = target_pool[target_pool["account_name"].isin(batch_names)].copy()
        batch["draft_email"] = batch.apply(lambda row: _render_email(str(row["account_name"]), str(row["segment"]), template_name), axis=1)
        st.markdown(
            f"<div class='card'><div class='badge positive'>Batch ready</div><div style='margin-top:0.45rem; color:#334155;'>{len(batch)} synthetic drafts generated for preview/export. Human review remains required.</div></div>",
            unsafe_allow_html=True,
        )
        for _, row in batch.head(3).iterrows():
            with st.expander(f"Preview - {row['account_name']}"):
                st.text(row["draft_email"])
        export_df = batch[["audience", "account_name", "segment", "priority_score", "offer", "action", "draft_email"]].rename(
            columns={
                "audience": "Audience",
                "account_name": "Target",
                "segment": "Segment",
                "priority_score": "Score",
                "offer": "Offer / Angle",
                "action": "Next Action",
                "draft_email": "Draft Email",
            }
        )
        st.download_button(
            "Export batch CSV",
            data=export_df.to_csv(index=False),
            file_name="synthetic_outreach_batch.csv",
            mime="text/csv",
            use_container_width=True,
        )
