import streamlit as st


def show_walkthrough() -> None:
    if not st.session_state.get("walkthrough_active", False):
        return

    steps = [
        ("Step 1: Welcome & KPIs", "Get oriented with the hero, headline metrics, and the live market pulse."),
        ("Step 2: Market Pulse", "Scan the synthetic news feed for sector shifts, risk events, and moving spreads."),
        ("Step 3: Vendor Intelligence", "Explore vendors by state, segment, and size using the interactive scorecard."),
        ("Step 4: Deal Structuring", "Simulate a deal, save it as a bookmark, and review the executive summary."),
        ("Step 5: Retention & Outreach", "Use the retention view to prioritize accounts and batch outreach workflows."),
    ]

    step_index = st.session_state.get("walkthrough_step", 0)
    if step_index >= len(steps):
        st.session_state.walkthrough_active = False
        st.session_state.walkthrough_step = 0
        return

    title, description = steps[step_index]
    st.markdown(
        f"""
        <div class='walkthrough-overlay'>
          <div class='walkthrough-card'>
            <div style='font-size:0.78rem; text-transform:uppercase; letter-spacing:0.18em; color:#1d4ed8;'>Guided Preview</div>
            <h3 style='margin:0.25rem 0 0.4rem 0; color:#111827;'>{title}</h3>
            <p style='margin:0 0 0.7rem 0; color:#475569;'>{description}</p>
            <div style='display:flex; gap:0.5rem; flex-wrap:wrap;'>
              <button>Previous</button>
              <button>Next</button>
              <button>Finish</button>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_a, col_b, col_c = st.columns([1, 1, 1])
    walkthrough_key_prefix = f"walkthrough_{step_index}"
    with col_a:
        if st.button("Previous", key=f"{walkthrough_key_prefix}_previous") and step_index > 0:
            st.session_state.walkthrough_step = step_index - 1
            st.rerun()
    with col_b:
        if st.button("Next", key=f"{walkthrough_key_prefix}_next") and step_index < len(steps) - 1:
            st.session_state.walkthrough_step = step_index + 1
            st.rerun()
    with col_c:
        if st.button("Finish", key=f"{walkthrough_key_prefix}_finish"):
            st.session_state.walkthrough_active = False
            st.session_state.walkthrough_step = 0
            st.rerun()
