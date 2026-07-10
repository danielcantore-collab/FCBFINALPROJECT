import io
from pathlib import Path
from typing import Any

import streamlit as st

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
except Exception:  # pragma: no cover - optional dependency
    letter = None
    getSampleStyleSheet = None
    Paragraph = None
    SimpleDocTemplate = None
    Spacer = None

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def _safe_text(value: Any, default: str = "n/a") -> str:
    if value is None:
        return default
    return str(value)


def create_deal_summary_pdf(deal_dict: dict[str, Any], deal_id: str) -> bytes:
    file_name = f"deal_summary_{deal_id}.pdf"
    output_path = OUTPUT_DIR / file_name

    if letter is not None and getSampleStyleSheet is not None and Paragraph is not None and SimpleDocTemplate is not None:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        story.append(Paragraph(f"Deal Summary - {_safe_text(deal_dict.get('vendor_name', 'Unnamed Deal'))}", styles["Title"]))
        story.append(Spacer(1, 12))
        story.append(Paragraph("Deal Basics", styles["Heading2"]))
        story.append(Paragraph(f"• Deal ID: {_safe_text(deal_dict.get('deal_id'))}", styles["BodyText"]))
        story.append(Paragraph(f"• Equipment Segment: {_safe_text(deal_dict.get('equipment_segment'))}", styles["BodyText"]))
        story.append(Paragraph(f"• Credit Band: {_safe_text(deal_dict.get('credit_band'))}", styles["BodyText"]))
        story.append(Paragraph(f"• Deal Size: ${_safe_text(deal_dict.get('deal_size', 0), '0')}", styles["BodyText"]))
        story.append(Spacer(1, 12))
        story.append(Paragraph("Financial Snapshot", styles["Heading2"]))
        story.append(Paragraph(f"• Approval Probability: {_safe_text(deal_dict.get('approval_probability_pct'))}%", styles["BodyText"]))
        story.append(Paragraph(f"• Rate Range: {_safe_text(deal_dict.get('rate_range'))}", styles["BodyText"]))
        story.append(Paragraph(f"• Expected Margin: {_safe_text(deal_dict.get('expected_margin'))}", styles["BodyText"]))
        story.append(Spacer(1, 12))
        story.append(Paragraph("Risk Notes", styles["Heading2"]))
        story.append(Paragraph(_safe_text(deal_dict.get('risk_notes', 'No major concerns recorded.')), styles["BodyText"]))
        doc.build(story)
        output_path.write_bytes(buffer.getvalue())
        return buffer.getvalue()

    summary_text = (
        f"Deal Summary - {_safe_text(deal_dict.get('vendor_name', 'Unnamed Deal'))}\n"
        f"Deal ID: {_safe_text(deal_dict.get('deal_id'))}\n"
        f"Equipment Segment: {_safe_text(deal_dict.get('equipment_segment'))}\n"
        f"Credit Band: {_safe_text(deal_dict.get('credit_band'))}\n"
        f"Deal Size: ${_safe_text(deal_dict.get('deal_size', 0), '0')}\n"
        f"Approval Probability: {_safe_text(deal_dict.get('approval_probability_pct'))}%\n"
        f"Rate Range: {_safe_text(deal_dict.get('rate_range'))}\n"
        f"Expected Margin: {_safe_text(deal_dict.get('expected_margin'))}\n"
        f"Risk Notes: {_safe_text(deal_dict.get('risk_notes', 'No major concerns recorded.'))}"
    )
    output_path.write_text(summary_text, encoding="utf-8")
    return output_path.read_bytes()


def render_deal_summary(deal_dict: dict[str, Any]) -> None:
    st.subheader("Executive Summary")
    deal_id = _safe_text(deal_dict.get("deal_id"), "demo")
    st.markdown(
        f"<div class='card'><div class='badge'>Deal briefing</div><div style='margin-top:0.45rem; font-size:1.1rem; font-weight:700; color:#111827;'>{_safe_text(deal_dict.get('vendor_name', 'Pipeline Deal'))}</div><div style='margin-top:0.28rem; color:#475569;'>Deal ID: <strong>{deal_id}</strong></div></div>",
        unsafe_allow_html=True,
    )

    metrics = st.columns(3)
    with metrics[0]:
        st.metric("Deal Size", f"${float(deal_dict.get('deal_size', 0)):,}")
    with metrics[1]:
        st.metric("Approval Probability", f"{deal_dict.get('approval_probability_pct', 'n/a')}%")
    with metrics[2]:
        st.metric("Rate Range", _safe_text(deal_dict.get("rate_range", "n/a")))

    st.markdown("<div class='section-heading'>Deal basics</div>", unsafe_allow_html=True)
    st.markdown(
        f"<div class='card'><div style='color:#334155;'>Equipment Segment: <strong>{_safe_text(deal_dict.get('equipment_segment'))}</strong></div><div style='margin-top:0.3rem; color:#334155;'>Credit Band: <strong>{_safe_text(deal_dict.get('credit_band'))}</strong></div><div style='margin-top:0.3rem; color:#334155;'>Term: <strong>{_safe_text(deal_dict.get('requested_term_months', 'n/a'))} months</strong></div><div style='margin-top:0.3rem; color:#334155;'>Collateral Strength: <strong>{_safe_text(deal_dict.get('collateral_strength', 'n/a'))}</strong></div></div>",
        unsafe_allow_html=True,
    )

    st.markdown("<div class='section-heading'>Financial snapshot</div>", unsafe_allow_html=True)
    st.markdown(
        f"<div class='card'><div style='color:#334155;'>Expected margin: <strong>{_safe_text(deal_dict.get('expected_margin'))}</strong></div><div style='margin-top:0.3rem; color:#334155;'>Recommended structure: <strong>{_safe_text(deal_dict.get('recommended_structure'))}</strong></div><div style='margin-top:0.3rem; color:#334155;'>Risk notes: <strong>{_safe_text(deal_dict.get('risk_notes'))}</strong></div></div>",
        unsafe_allow_html=True,
    )

    pdf_bytes = create_deal_summary_pdf(deal_dict, deal_id)
    st.download_button("Download PDF", pdf_bytes, file_name=f"deal_summary_{deal_id}.pdf", mime="application/pdf", use_container_width=True)
