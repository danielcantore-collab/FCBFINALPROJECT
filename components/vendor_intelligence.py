from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

try:
    import plotly.express as px  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    px = None

BASE_DIR = Path(__file__).resolve().parents[1]


def _classify_vendor_size(annual_sales: float) -> str:
    if annual_sales >= 80_000_000:
        return "Large"
    if annual_sales >= 25_000_000:
        return "Medium"
    return "Small"


def render_vendor_intelligence() -> None:
    vendors = pd.read_csv(BASE_DIR / "ranked_vendors.csv")
    if vendors.empty:
        st.warning("Vendor data is unavailable right now.")
        return

    vendors = vendors.copy()
    vendors["priority_score"] = pd.to_numeric(vendors["computed_priority_score"], errors="coerce").round(1)
    vendors["annual_sales"] = pd.to_numeric(vendors["annual_equipment_sales"], errors="coerce")
    vendors["vendor_size"] = vendors["annual_sales"].apply(_classify_vendor_size)

    states = sorted(vendors["state"].dropna().astype(str).unique().tolist())
    segments = sorted(vendors["equipment_segment"].dropna().astype(str).unique().tolist())
    sizes = ["Small", "Medium", "Large"]

    filter_col, detail_col = st.columns([0.38, 0.62], gap="large")
    with filter_col:
        st.markdown("<div class='section-heading'>Screening controls</div>", unsafe_allow_html=True)
        selected_states = st.multiselect("State", states, default=states)
        selected_segments = st.multiselect("Equipment Segment", segments, default=segments)
        selected_sizes = st.multiselect("Vendor Size", sizes, default=sizes)
        score_floor = st.slider("Minimum priority score", 0, 100, 40)
        whitespace_floor = st.slider("Financing whitespace minimum %", 0, 100, 20)

        filtered = vendors[
            vendors["state"].isin(selected_states)
            & vendors["equipment_segment"].isin(selected_segments)
            & vendors["vendor_size"].isin(selected_sizes)
            & (vendors["priority_score"] >= score_floor)
            & (vendors["financing_whitespace"] >= whitespace_floor)
        ].copy()
        filtered = filtered.sort_values(["priority_score", "annual_sales"], ascending=[False, False])

        st.markdown("<div class='section-heading'>Vendor ranking</div>", unsafe_allow_html=True)
        st.dataframe(
            filtered[["vendor_name", "state", "equipment_segment", "annual_sales", "priority_score", "recommended_play"]].rename(columns={"annual_sales": "Annual Sales", "priority_score": "Priority Score", "recommended_play": "Recommended Play"}),
            use_container_width=True,
            hide_index=True,
        )

    with detail_col:
        if filtered.empty:
            st.info("No vendors match the current filters. Adjust the score or whitespace thresholds.")
            return

        top_vendor = filtered.iloc[0]
        st.markdown("<div class='card'><div class='badge positive'>Priority lead</div><div style='margin-top:0.45rem; font-size:1.1rem; font-weight:700; color:#111827;'>" + top_vendor["vendor_name"] + "</div><div style='margin-top:0.22rem; color:#475569;'>" + top_vendor["score_explanation"] + "</div></div>", unsafe_allow_html=True)

        chart_col_a, chart_col_b = st.columns(2)
        with chart_col_a:
            st.markdown("<div class='section-heading'>Priority score by vendor</div>", unsafe_allow_html=True)
            top_n = st.slider("Chart top N vendors", 5, 15, 8, key="vendor_top_n")
            chart_df = filtered.head(top_n).copy()
            if px is not None:
                bar = px.bar(
                    chart_df,
                    x="vendor_name",
                    y="priority_score",
                    color="equipment_segment",
                    text="priority_score",
                    labels={"vendor_name": "Vendor", "priority_score": "Priority Score"},
                    title="",
                )
                bar.update_traces(texttemplate="%{text:.1f}", textposition="outside")
                st.plotly_chart(bar, use_container_width=True)
            else:
                bar = (
                    alt.Chart(chart_df)
                    .mark_bar()
                    .encode(
                        x=alt.X("priority_score:Q", title="Priority Score"),
                        y=alt.Y("vendor_name:N", sort="-x", title="Vendor"),
                        color=alt.Color("equipment_segment:N", legend=alt.Legend(title="Segment")),
                        tooltip=["vendor_name", "priority_score"],
                    )
                    .properties(height=280)
                )
                st.altair_chart(bar, use_container_width=True)

        with chart_col_b:
            st.markdown("<div class='section-heading'>Segment mix</div>", unsafe_allow_html=True)
            mix = filtered.groupby("equipment_segment").size().reset_index(name="count")
            if px is not None:
                pie = px.pie(mix, values="count", names="equipment_segment", hole=0.5)
                st.plotly_chart(pie, use_container_width=True)
            else:
                pie = (
                    alt.Chart(mix)
                    .mark_arc()
                    .encode(
                        theta=alt.Theta("count:Q"),
                        color=alt.Color("equipment_segment:N", legend=alt.Legend(title="Segment")),
                    )
                    .properties(height=280)
                )
                st.altair_chart(pie, use_container_width=True)

        st.markdown("<div class='section-heading'>Vendor detail</div>", unsafe_allow_html=True)
        selected_vendor = st.selectbox("Choose a vendor", filtered["vendor_name"].tolist())
        vendor_row = filtered[filtered["vendor_name"] == selected_vendor].iloc[0]
        st.markdown(
            f"""
            <div class='card'>
              <div style='display:flex; justify-content:space-between; align-items:center; gap:1rem; flex-wrap:wrap; margin-bottom:0.45rem;'>
                <div style='font-size:1.1rem; font-weight:700; color:#111827;'>{vendor_row['vendor_name']}</div>
                <div class='badge'>{vendor_row['recommended_play']}</div>
              </div>
              <div style='color:#475569;'>Region: <strong>{vendor_row['state']}</strong> · Segment: <strong>{vendor_row['equipment_segment']}</strong></div>
              <div style='margin-top:0.4rem; color:#475569;'>Estimated monthly applications: <strong>{int(vendor_row['estimated_monthly_applications'])}</strong> · Average ticket: <strong>${int(vendor_row['avg_equipment_ticket']):,}</strong></div>
              <div style='margin-top:0.4rem; color:#475569;'>Financing whitespace: <strong>{int(vendor_row['financing_whitespace'])}%</strong> · Risk score: <strong>{float(vendor_row['vendor_risk_score']):.1f}</strong></div>
              <div style='margin-top:0.5rem; color:#334155;'><strong>Why this ranks highly:</strong> {vendor_row['score_explanation']}</div>
              <div style='margin-top:0.45rem; color:#334155;'><strong>Next best action:</strong> {vendor_row['next_best_action']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
