from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from components.procurement_data import (
    executive_insights,
    enriched_spend,
    filter_spend,
    load_procurement_tables,
    vendor_risk_summary,
)
from components.ui_helpers import render_kpi_card
from components.enterprise_grid import enterprise_grid


def _safe_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [str(value)]


def _coerce_date(value: Any) -> pd.Timestamp:
    return pd.to_datetime(value, errors="coerce")


def _time_bounds(spend: pd.DataFrame) -> tuple[pd.Timestamp, pd.Timestamp]:
    if spend.empty:
        now = pd.Timestamp.now(tz=None).normalize()
        return now, now
    start = spend["transaction_date"].min()
    end = spend["transaction_date"].max()
    return pd.to_datetime(start), pd.to_datetime(end)


def _render_filter_bar(tables: dict[str, pd.DataFrame], spend: pd.DataFrame) -> dict[str, Any]:
    vendors = tables.get("vendor_master", pd.DataFrame())
    categories = tables.get("category_hierarchy", pd.DataFrame())
    business_units = tables.get("business_units", pd.DataFrame())

    start_date, end_date = _time_bounds(spend)

    # Defaults: last 24 months (or full range if smaller)
    default_end = end_date
    default_start = max(start_date, end_date - pd.DateOffset(months=24))

    # Dimensional defaults
    regions = sorted(spend["region"].dropna().astype(str).unique().tolist()) if "region" in spend.columns else ["National"]
    category_vals = (
        sorted(spend["root_category"].dropna().astype(str).unique().tolist())
        if "root_category" in spend.columns
        else sorted(categories.get("category_name", pd.Series([], dtype=str)).dropna().astype(str).unique().tolist())
    )

    bu_vals = sorted(spend["business_unit_name"].dropna().astype(str).unique().tolist()) if "business_unit_name" in spend.columns else []

    vendor_vals = sorted(vendors.get("vendor_name", pd.Series([], dtype=str)).dropna().astype(str).unique().tolist())

    cols = st.columns([0.34, 0.21, 0.17, 0.28], gap="large")
    with cols[0]:
        selected_regions = st.multiselect("Region", options=regions, default=regions, key="p_region")
    with cols[1]:
        min_d = start_date.to_pydatetime().date() if pd.notna(start_date) else None
        max_d = end_date.to_pydatetime().date() if pd.notna(end_date) else None
        start_dt, end_dt = st.date_input(
            "Date range",
            value=(default_start.to_pydatetime().date(), default_end.to_pydatetime().date()),
            min_value=min_d,
            max_value=max_d,
            key="p_dates",
        )
    with cols[2]:
        selected_categories = st.multiselect("Category", options=category_vals, default=category_vals[:15], key="p_categories")
    with cols[3]:
        selected_bu = st.multiselect("Business unit", options=bu_vals, default=bu_vals, key="p_bu")

    # Vendor selection can be expensive to populate; keep it optional.
    vendor_selected = st.multiselect(
        "Vendor (optional)",
        options=vendor_vals,
        default=[],
        key="p_vendors",
        help="Leave empty to include all vendors in the filtered view.",
    )

    return {
        "start_date": start_dt,
        "end_date": end_dt,
        "regions": selected_regions,
        "categories": selected_categories,
        "business_units": selected_bu,
        "vendors": vendor_selected,
    }


def _spend_kpis(filtered_spend: pd.DataFrame, filtered_risk: pd.DataFrame) -> dict[str, str]:
    if filtered_spend.empty:
        return {
            "total_spend": "$0",
            "risk_vendors": "0",
            "contract_expiring": "0",
            "invoice_exceptions": "0",
        }

    def fmt_currency(v: float) -> str:
        if abs(v) >= 1_000_000_000:
            return f"${v / 1_000_000_000:,.2f}B"
        if abs(v) >= 1_000_000:
            return f"${v / 1_000_000:,.1f}M"
        if abs(v) >= 1_000:
            return f"${v / 1_000:,.1f}K"
        return f"${v:,.0f}"

    total_spend = float(filtered_spend["spend_amount_usd"].sum()) if "spend_amount_usd" in filtered_spend.columns else 0.0

    # Risk vendors in the filtered view (based on overall vendor_risk_summary)
    if not filtered_risk.empty and "enterprise_risk_score" in filtered_risk.columns:
        risk_vendors = int((filtered_risk["enterprise_risk_score"] >= 70).sum())
    else:
        risk_vendors = int(filtered_spend.get("high_risk_flag", pd.Series(False, index=filtered_spend.index)).sum())

    contract_expiring = int(filtered_spend.get("contract_expiring_flag", pd.Series(False, index=filtered_spend.index)).sum())
    invoice_exceptions = int(filtered_spend.get("exception_flag", pd.Series(False, index=filtered_spend.index)).fillna(False).sum())

    return {
        "total_spend": fmt_currency(total_spend),
        "risk_vendors": f"{risk_vendors:,}",
        "contract_expiring": f"{contract_expiring:,}",
        "invoice_exceptions": f"{invoice_exceptions:,}",
    }


def _render_ai_insights(spend_filtered: pd.DataFrame, vendor_risk: pd.DataFrame) -> None:
    if spend_filtered.empty or vendor_risk.empty:
        st.info("AI Insights unavailable for the current filter view.")
        return

    bullets = executive_insights(spend_filtered, vendor_risk)
    st.markdown("<div class='section-heading'>AI Insights</div>", unsafe_allow_html=True)
    for b in bullets:
        st.markdown(f"- {b}")


def render_executive_dashboard() -> None:
    tables = load_procurement_tables()
    spend = enriched_spend()

    if spend.empty:
        st.warning("Procurement spend data is unavailable.")
        return

    filters = _render_filter_bar(tables, spend)

    filtered_spend = filter_spend(
        spend=spend,
        start_date=filters["start_date"],
        end_date=filters["end_date"],
        regions=filters["regions"],
        categories=filters["categories"],
        business_units=filters["business_units"],
        vendors=filters["vendors"],
    )

    risk_summary = vendor_risk_summary()
    # If vendor filter is applied, reduce risk table to same vendor set for coherence.
    if filters["vendors"]:
        risk_summary = risk_summary[risk_summary["vendor_name"].isin(filters["vendors"])].copy() if not risk_summary.empty else risk_summary

    kpis = _spend_kpis(filtered_spend, risk_summary)

    st.markdown("<div class='section-heading'>Executive Dashboard</div>", unsafe_allow_html=True)

    kpi_cols = st.columns(4)
    with kpi_cols[0]:
        render_kpi_card("Total Spend", kpis["total_spend"], "Sum of spend transactions in the filtered view", "blue")
    with kpi_cols[1]:
        render_kpi_card("Vendor Risk (70+)", kpis["risk_vendors"], "Vendors exceeding enterprise risk threshold", "red")
    with kpi_cols[2]:
        render_kpi_card("Contracts Expiring (<=180d)", kpis["contract_expiring"], "Renewal windows inside 180 days", "amber")
    with kpi_cols[3]:
        render_kpi_card("Invoice Exceptions", kpis["invoice_exceptions"], "Invoices with exceptions/disputes in the drill set", "green")

    st.divider()

    left, right = st.columns([0.6, 0.4], gap="large")
    with left:
        st.markdown("<div class='section-heading'>Drill-through: Top vendors (click row to view transactions)</div>", unsafe_allow_html=True)
        vendor_grid_df = (
            filtered_spend.groupby("vendor_id", as_index=False)
            .agg(
                vendor_name=("vendor_name", "first"),
                total_spend=("spend_amount_usd", "sum"),
                txn_count=("transaction_id", "count"),
                late_invoices=("late_invoice_flag", "sum"),
                exception_count=("exception_flag", "sum"),
                contract_expiring_cnt=("contract_expiring_flag", "sum"),
            )
            .sort_values("total_spend", ascending=False)
            .head(50)
        )

        selected_rows = enterprise_grid(
            vendor_grid_df,
            key="p_exec_vendor_grid",
            height=420,
            selection="single",
            enable_export=True,
        )

        drill_vendor_id = selected_rows[0].get("vendor_id") if selected_rows else None
        if drill_vendor_id is not None:
            st.markdown("<div class='section-heading'>View Transactions (Spend Transactions)</div>", unsafe_allow_html=True)
            tx = filtered_spend[filtered_spend["vendor_id"] == drill_vendor_id].copy()
            # Keep the grid lean but transaction-relevant.
            tx_grid = tx[
                [
                    "transaction_id",
                    "transaction_date",
                    "region",
                    "root_category",
                    "business_unit_name",
                    "contract_id",
                    "po_id",
                    "invoice_id",
                    "invoice_status",
                    "exception_flag",
                    "days_late",
                    "spend_amount_usd",
                    "overall_risk_score",
                ]
            ].sort_values("transaction_date", ascending=False)
            enterprise_grid(tx_grid, key="p_exec_tx_grid", height=420, selection="single", enable_export=True)

            # Next drill level scaffolding: invoice/PO/contract grids will be added in a follow-up.
            st.caption("Next: extend drill chain PO → Invoice → Contract details using the same selection keys.")

    with right:
        _render_ai_insights(filtered_spend, risk_summary)
        st.divider()
        st.markdown("<div class='section-heading'>Risk drill: Vendor risk summary (70+)</div>", unsafe_allow_html=True)
        if risk_summary.empty:
            st.info("Risk summary unavailable.")
        else:
            risk_grid = risk_summary.sort_values("enterprise_risk_score", ascending=False).head(50)
            enterprise_grid(risk_grid, key="p_exec_risk_grid", height=420, selection="single", enable_export=True)


def render_procurement_analytics_page() -> None:
    # Single landing for now; later we will split into multiple tabs/dashboards.
    tabs = st.tabs(["Executive Dashboard", "Spend Analytics", "Vendor Profile", "Risk Dashboard"])

    with tabs[0]:
        render_executive_dashboard()

    with tabs[1]:
        st.markdown("<div class='section-heading'>Spend Analytics (foundation)</div>", unsafe_allow_html=True)
        st.info("Implemented next: time series, waterfall, treemap, heatmap with drill-through to spend_transactions.")

    with tabs[2]:
        st.markdown("<div class='section-heading'>Vendor Profile (foundation)</div>", unsafe_allow_html=True)
        st.info("Implemented next: vendor contracts, risk timeline, financials, ESG/cyber details with nested grids.")

    with tabs[3]:
        st.markdown("<div class='section-heading'>Risk Dashboard (foundation)</div>", unsafe_allow_html=True)
        st.info("Implemented next: operational/financial/compliance/cyber risk breakdown with drill-through tables.")

