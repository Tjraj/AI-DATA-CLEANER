from fpdf import FPDF
from datetime import datetime


def clean(text):
    return (str(text)
        .replace("—", "-")
        .replace("–", "-")
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2022", "-")
        .replace("\u2192", "->")
        .replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace('"', '"')
        .replace('"', '"')
        .replace("'", "'")
        .replace("'", "'")
        .replace("**", "")
        .replace("##", "")
        .replace("#", "")
        .replace("*", "-")
        .encode("latin-1", "replace")
        .decode("latin-1"))


def generate_pdf_report(profile, change_log, stats, ai_insights,
                        filename="dataset", report_date="", prepared_for="", prepared_by=""):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_margins(20, 20, 20)
    pdf.set_auto_page_break(auto=True, margin=20)
    page_width = pdf.w - 2 * pdf.l_margin

    def wrap_text(text, font_size=10):
        pdf.set_font("Helvetica", size=font_size)
        words = clean(str(text)).split(" ")
        current = ""
        for word in words:
            test = current + " " + word if current else word
            if pdf.get_string_width(test) <= page_width:
                current = test
            else:
                if current:
                    pdf.cell(0, 6, current, ln=True)
                current = word
        if current:
            pdf.cell(0, 6, current, ln=True)

    # Header
    pdf.set_fill_color(83, 74, 183)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, clean("AI Data Cleaning Report"), ln=True, fill=True, align="C")
    pdf.set_font("Helvetica", size=9)
    pdf.cell(0, 7, clean(f"File: {filename}"), ln=True, align="C")
    pdf.ln(4)

    # Report metadata box
    pdf.set_fill_color(240, 239, 255)
    pdf.set_text_color(26, 26, 46)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, clean("Report Information"), ln=True, fill=True)
    pdf.ln(2)
    pdf.set_font("Helvetica", size=10)
    pdf.set_text_color(60, 60, 60)

    date_val = report_date if report_date.strip() else datetime.now().strftime("%B %d, %Y")
    for_val = prepared_for.strip() if prepared_for.strip() else "Not specified"
    by_val = prepared_by.strip() if prepared_by.strip() else "Not specified"

    pdf.cell(0, 7, clean(f"  Date: {date_val}"), ln=True)
    pdf.cell(0, 7, clean(f"  Prepared For: {for_val}"), ln=True)
    pdf.cell(0, 7, clean(f"  Prepared By: {by_val}"), ln=True)
    pdf.ln(4)

    # Summary stats
    pdf.set_fill_color(240, 239, 255)
    pdf.set_text_color(26, 26, 46)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, clean("Cleaning Summary"), ln=True, fill=True)
    pdf.ln(2)

    pdf.set_font("Helvetica", size=10)
    pdf.set_text_color(60, 60, 60)
    summary_items = [
        ("Rows before cleaning", f"{stats['rows_before']:,}"),
        ("Rows after cleaning", f"{stats['rows_after']:,}"),
        ("Rows removed", f"{stats['rows_removed']:,}"),
        ("Values fixed", f"{stats['values_fixed']:,}"),
        ("Nulls remaining", f"{stats['null_remaining']:,}"),
        ("Final quality score", f"{stats['quality_score']}%"),
        ("Operations applied", str(stats['operations_applied'])),
    ]
    for label, value in summary_items:
        pdf.cell(0, 7, clean(f"  {label}: {value}"), ln=True)
    pdf.ln(4)

    # Change log
    pdf.set_fill_color(26, 26, 46)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, clean("Detailed Change Log"), ln=True, fill=True)
    pdf.ln(3)

    pdf.set_text_color(60, 60, 60)
    for i, change in enumerate(change_log, 1):
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, clean(f"{i}. {change['operation']} - {change['column']}"), ln=True)
        pdf.set_font("Helvetica", size=9)
        wrap_text("   " + change["detail"], 9)
        pdf.ln(2)
    pdf.ln(3)

    # AI insights
    pdf.set_fill_color(83, 74, 183)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, clean("AI-Generated Quality Assessment"), ln=True, fill=True)
    pdf.ln(3)

    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Helvetica", size=9)
    for line in ai_insights.split("\n"):
        line = line.strip()
        if line == "":
            pdf.ln(3)
        else:
            wrap_text(line, 9)

    pdf.ln(6)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(160, 160, 160)
    pdf.cell(0, 5, clean("AI Data Cleaning Assistant | Review all changes before using cleaned data in production"), ln=True, align="C")

    return bytes(pdf.output())