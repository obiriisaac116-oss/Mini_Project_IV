"""Excel and PDF export helpers for every report type."""

import io
from datetime import date

from django.http import HttpResponse

# ── Excel (openpyxl) ──────────────────────────────────────────────────────────

def _wb_response(filename):
    response = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-officedocument"
            ".spreadsheetml.sheet"
        )
    )
    response["Content-Disposition"] = (
        f'attachment; filename="{filename}.xlsx"'
    )
    return response


def _excel_sheet(ws, headers, rows, bold_header=True):
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    navy_fill = PatternFill("solid", fgColor="12263F")
    white_font = Font(color="FFFFFF", bold=True)
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = navy_fill
        cell.font = white_font
    for row in rows:
        ws.append([str(v) if v is not None else "" for v in row])
    for i, _ in enumerate(headers, 1):
        ws.column_dimensions[get_column_letter(i)].auto_size = True


def export_appointments_excel(counts, trend, services):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Summary"
    _excel_sheet(ws, ["Status", "Count"], [
        ("Total", counts["total"]), ("Pending", counts["pending"]),
        ("Approved", counts["approved"]), ("Completed", counts["completed"]),
        ("Cancelled", counts["cancelled"]), ("Rejected", counts["rejected"]),
    ])
    ws2 = wb.create_sheet("Trend")
    _excel_sheet(ws2, ["Period", "Count"],
                 [(r["period"], r["count"]) for r in trend])
    ws3 = wb.create_sheet("Services")
    _excel_sheet(ws3, ["Service", "Appointments"],
                 [(r["name"], r["count"]) for r in services])
    response = _wb_response(f"appointments-{date.today()}")
    wb.save(response)
    return response


def export_financial_excel(summary, by_period, by_service, invoice_rows):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Summary"
    _excel_sheet(ws, ["Metric", "Amount"], list(summary.items()))
    ws2 = wb.create_sheet("Revenue by period")
    _excel_sheet(ws2, ["Period", "Total"],
                 [(r["period"], r["total"]) for r in by_period])
    ws3 = wb.create_sheet("Revenue by service")
    _excel_sheet(ws3, ["Service", "Total"],
                 [(r["service_name"], r["total"]) for r in by_service])
    ws4 = wb.create_sheet("Invoices")
    _excel_sheet(ws4,
                 ["Invoice", "Vehicle", "Service", "Total",
                  "Paid", "Balance", "State", "Generated"],
                 [(r["invoice_number"], r["vehicle"], r["service"],
                   r["total"], r["amount_paid"], r["balance"],
                   r["state"], r["generated_at"]) for r in invoice_rows])
    response = _wb_response(f"financial-{date.today()}")
    wb.save(response)
    return response


def export_mechanics_excel(rows):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Mechanic performance"
    _excel_sheet(ws, ["Mechanic", "Total assigned", "Completed",
                      "In progress", "Pending"],
                 [(r["mechanic"], r["total_assigned"], r["completed"],
                   r["in_progress"], r["pending"]) for r in rows])
    response = _wb_response(f"mechanics-{date.today()}")
    wb.save(response)
    return response


def export_inventory_excel(stock, low, top_used):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Stock"
    _excel_sheet(ws, ["Part", "Part number", "Unit price",
                      "In stock", "Minimum", "Times used"],
                 [(r["name"], r["part_number"], r["unit_price"],
                   r["quantity_in_stock"], r["minimum_stock"],
                   r["times_used"]) for r in stock])
    ws2 = wb.create_sheet("Low stock")
    _excel_sheet(ws2, ["Part", "Part number", "In stock", "Minimum"],
                 [(r["name"], r["part_number"], r["quantity_in_stock"],
                   r["minimum_stock"]) for r in low])
    ws3 = wb.create_sheet("Most used")
    _excel_sheet(ws3, ["Part", "Part number", "Times used"],
                 [(r["name"], r["part_number"], r["times_used"])
                  for r in top_used])
    response = _wb_response(f"inventory-{date.today()}")
    wb.save(response)
    return response


def export_customers_excel(rows):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Customer activity"
    _excel_sheet(ws, ["Customer", "Email", "Total appointments",
                      "Completed", "Avg rating"],
                 [(r["customer"], r["email"], r["total_appointments"],
                   r["completed"], r["avg_rating"]) for r in rows])
    response = _wb_response(f"customers-{date.today()}")
    wb.save(response)
    return response


# ── PDF (reportlab) ───────────────────────────────────────────────────────────

def _pdf_response(filename):
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = (
        f'attachment; filename="{filename}.pdf"'
    )
    return response


def _build_pdf(response, title, sections):
    """sections = [(heading, headers, rows), ...]"""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer,
                                     Table, TableStyle)

    NAVY = colors.HexColor("#12263f")
    doc = SimpleDocTemplate(response, pagesize=landscape(A4),
                             title=title, leftMargin=1.5 * cm,
                             rightMargin=1.5 * cm, topMargin=1.5 * cm,
                             bottomMargin=1.5 * cm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("h1n", parent=styles["Heading1"],
                               textColor=NAVY))
    styles.add(ParagraphStyle("h2n", parent=styles["Heading2"],
                               textColor=NAVY))
    story = [Paragraph(f"AutoCare Workshop — {title}", styles["h1n"]),
             Paragraph(f"Generated: {date.today()}", styles["Normal"]),
             Spacer(1, 0.5 * cm)]
    for heading, headers, rows in sections:
        story.append(Paragraph(heading, styles["h2n"]))
        data = [headers] + [[str(c) if c is not None else ""
                              for c in row] for row in rows]
        col_w = (25 * cm) / len(headers)
        tbl = Table(data, colWidths=[col_w] * len(headers))
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#f8f9fa")]),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 0.5 * cm))
    doc.build(story)


def export_appointments_pdf(counts, trend, services):
    response = _pdf_response(f"appointments-{date.today()}")
    _build_pdf(response, "Appointment Report", [
        ("Appointment summary",
         ["Status", "Count"],
         [("Total", counts["total"]), ("Pending", counts["pending"]),
          ("Approved", counts["approved"]), ("Completed", counts["completed"]),
          ("Cancelled", counts["cancelled"]),
          ("Rejected", counts["rejected"])]),
        ("Most requested services",
         ["Service", "Appointments"],
         [(r["name"], r["count"]) for r in services]),
        ("Daily trend (last 30 days)",
         ["Date", "Appointments"],
         [(r["period"], r["count"]) for r in trend]),
    ])
    return response


def export_financial_pdf(summary, by_period, by_service):
    response = _pdf_response(f"financial-{date.today()}")
    _build_pdf(response, "Financial Report", [
        ("Revenue summary",
         ["Metric", "Amount"],
         list(summary.items())),
        ("Revenue by service",
         ["Service", "Total received"],
         [(r["service_name"], r["total"]) for r in by_service]),
        ("Revenue by period",
         ["Period", "Total received"],
         [(r["period"], r["total"]) for r in by_period]),
    ])
    return response


def export_mechanics_pdf(rows):
    response = _pdf_response(f"mechanics-{date.today()}")
    _build_pdf(response, "Mechanic Performance Report", [
        ("Mechanic workload",
         ["Mechanic", "Total", "Completed", "In progress", "Pending"],
         [(r["mechanic"], r["total_assigned"], r["completed"],
           r["in_progress"], r["pending"]) for r in rows]),
    ])
    return response


def export_inventory_pdf(stock, low):
    response = _pdf_response(f"inventory-{date.today()}")
    _build_pdf(response, "Inventory Report", [
        ("Current stock", ["Part", "Part #", "Price", "In stock", "Min"],
         [(r["name"], r["part_number"], r["unit_price"],
           r["quantity_in_stock"], r["minimum_stock"]) for r in stock]),
        ("Low stock items", ["Part", "Part #", "In stock", "Min"],
         [(r["name"], r["part_number"], r["quantity_in_stock"],
           r["minimum_stock"]) for r in low]),
    ])
    return response


def export_customers_pdf(rows):
    response = _pdf_response(f"customers-{date.today()}")
    _build_pdf(response, "Customer Activity Report", [
        ("Customer activity",
         ["Customer", "Email", "Total", "Completed", "Avg rating"],
         [(r["customer"], r["email"], r["total_appointments"],
           r["completed"], r["avg_rating"]) for r in rows]),
    ])
    return response
