"""CSV and PDF financial report generation."""

import csv
import io
from typing import Any

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from app.schemas.transaction import paise_to_rupees_str


def generate_csv_report(docs: list[dict[str, Any]]) -> str:
    """Generate a CSV string of user transactions."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Type", "Title", "Category", "Amount (INR)", "Description"])
    for d in docs:
        writer.writerow(
            [
                d.get("date", ""),
                d.get("transaction_type", ""),
                d.get("title", ""),
                d.get("category", ""),
                paise_to_rupees_str(int(d.get("amount_minor", 0))),
                d.get("description", ""),
            ]
        )
    return output.getvalue()


def generate_pdf_report(
    docs: list[dict[str, Any]],
    total_income_minor: int,
    total_expenses_minor: int,
) -> bytes:
    """Generate a PDF financial report using ReportLab."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle("ExpendAnalyzer Financial Report")

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, 750, "ExpendAnalyzer — Financial Report")

    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, 720, f"Total Income: INR {paise_to_rupees_str(total_income_minor)}")
    pdf.drawString(50, 702, f"Total Expenses: INR {paise_to_rupees_str(total_expenses_minor)}")
    pdf.drawString(
        50,
        684,
        f"Net Balance: INR {paise_to_rupees_str(total_income_minor - total_expenses_minor)}",
    )

    y = 650
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(50, y, "Date | Type | Category | Title | Amount (INR)")
    y -= 18
    pdf.setFont("Helvetica", 9)

    for d in docs[:35]:
        line = (
            f"{d.get('date', '')} | {d.get('transaction_type', '')} | "
            f"{d.get('category', '')} | {d.get('title', '')[:25]} | "
            f"{paise_to_rupees_str(int(d.get('amount_minor', 0)))}"
        )
        pdf.drawString(50, y, line)
        y -= 14
        if y < 50:
            pdf.showPage()
            y = 750

    pdf.save()
    return buffer.getvalue()

