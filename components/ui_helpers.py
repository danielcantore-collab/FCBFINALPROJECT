from datetime import datetime
from typing import Callable, Optional

import streamlit as st


def render_page_header(title: str, subtitle: str, status_label: str = "Live", action_label: Optional[str] = None, action_key: Optional[str] = None, action_callback: Optional[Callable[[], None]] = None) -> None:
    header_cols = st.columns([0.72, 0.28])
    with header_cols[0]:
        st.markdown(
            f"""
            <div class='page-header'>
              <div class='page-title'>{title}</div>
              <div class='page-subtitle'>{subtitle}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with header_cols[1]:
        st.markdown(
            f"""
            <div class='status-pill'>
              <span class='status-dot'></span>
              {status_label}
            </div>
            """,
            unsafe_allow_html=True,
        )
        if action_label and action_key:
            if st.button(action_label, key=action_key, use_container_width=True):
                if action_callback:
                    action_callback()


def render_kpi_card(title: str, value: str, detail: str, accent: str = "blue") -> None:
    st.markdown(
        f"""
        <div class='kpi-card {accent}'>
          <div class='kpi-label'>{title}</div>
          <div class='kpi-value'>{value}</div>
          <div class='kpi-detail'>{detail}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
