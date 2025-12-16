import json
import os
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4


def generate_pdf(summary_json_path: str) -> str:
    # -------- LOAD SUMMARY JSON --------
    with open(summary_json_path, "r", encoding="utf-8") as f:
        summary = json.load(f)

    # -------- OUTPUT DIRECTORY --------
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    PDF_DIR = os.path.join(BASE_DIR, "pdfs")
    os.makedirs(PDF_DIR, exist_ok=True)

    base_name = os.path.splitext(os.path.basename(summary_json_path))[0]
    pdf_path = os.path.join(PDF_DIR, f"{base_name}.pdf")

    # -------- PDF SETUP --------
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()
    story = []

    # -------- HELPER FUNCTION --------
    def add_section(title, content):
        story.append(Paragraph(f"<b>{title}</b>", styles["Heading3"]))
        story.append(Spacer(1, 6))

        if isinstance(content, list):
            if not content:
                story.append(Paragraph("—", styles["Normal"]))
            else:
                for item in content:
                    story.append(Paragraph(f"• {item}", styles["Normal"]))
        else:
            story.append(Paragraph(content if content else "—", styles["Normal"]))

        story.append(Spacer(1, 14))

    # -------- CONTENT --------
    add_section("Doctor Summary", summary.get("doctor_summary", ""))
    add_section("Symptoms", summary.get("symptoms", []))
    add_section("Patient History", summary.get("patient_history", []))
    add_section("Risk Factors", summary.get("risk_factors", []))
    add_section("Prescription", summary.get("prescription", []))
    add_section("Advice", summary.get("advice", []))
    add_section("Recommended Action", summary.get("recommended_action", ""))

    # -------- BUILD PDF --------
    doc.build(story)

    return pdf_path
