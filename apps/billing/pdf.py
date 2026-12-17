"""PDF rendering for invoices and payment receipts (reportlab)."""

from django.http import HttpResponse

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer,
                                 Table, TableStyle)

NAVY = colors.HexColor("#12263f")
ORANGE = colors.HexColor("#f28c28")


def _base_doc(title):
    response = HttpResponse(content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="{title}.pdf"'
    doc = SimpleDocTemplate(
        response, pagesize=A4,
        title=title, author="AutoCare Workshop",
        leftMargin=1.8 * cm, rightMargin=1.8 * cm,
        topMargin=1.6 * cm, bottomMargin=1.6 * cm,
    )
    return response, doc


def _styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="h1n", parent=styles["Heading1"], textColor=NAVY))
    return styles


def _table(data, widths, header=True):
    table = Table(data, colWidths=widths)
    style = [
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    table.setStyle(TableStyle(style))
    return table


def _customer_line(invoice):
    customer = invoice.customer
    user = customer.user
    return (f"Customer: {user.get_full_name() or user.username} "
            f"({user.email}) &middot; Phone: {customer.phone}")


def invoice_pdf(invoice):
    response, doc = _base_doc(f"invoice-{invoice.invoice_number}")
    styles = _styles()
    job = invoice.job_card
    story = [
        Paragraph("AutoCare Workshop", styles["h1n"]),
        Paragraph("Car maintenance &amp; repair invoice", styles["Normal"]),
        Spacer(1, 0.4 * cm),
        Paragraph(_customer_line(invoice).replace("&middot;", "|"),
                  styles["Normal"]),
        Paragraph(
            f"Invoice: {invoice.invoice_number} &nbsp;|&nbsp; "
            f"Job card: #{job.pk} &nbsp;|&nbsp; "
            f"Vehicle: {job.vehicle} &nbsp;|&nbsp; "
            f"Service: {job.service}", styles["Normal"]),
        Paragraph(
            f"Generated: {timezone_value(invoice.generated_at)}",
            styles["Normal"]),
        Spacer(1, 0.6 * cm),
    ]
    data = [["Description", "Qty", "Unit price", "Line total"]]
    data.append(["Labour", "1", f"{invoice.labour_cost}",
                 f"{invoice.labour_cost}"])
    for row in job.parts_used.select_related("spare_part"):
        data.append([row.spare_part.name, str(row.quantity),
                     f"{row.unit_price_at_use}", f"{row.line_total}"])
    story.append(_table(data, [9 * cm, 1.5 * cm, 3 * cm, 3 * cm]))
    story.append(Spacer(1, 0.4 * cm))
    totals = [
        ["Parts cost", f"{invoice.parts_cost}"],
        ["Total amount", f"{invoice.total}"],
        ["Amount paid", f"{invoice.amount_paid}"],
        ["Outstanding balance", f"{invoice.balance}"],
        ["Payment status", invoice.payment_state.upper()],
    ]
    story.append(_table(totals, [6 * cm, 4 * cm], header=False))
    story.append(Spacer(1, 0.6 * cm))
    story.append(Paragraph("Payments received", styles["Heading3"]))
    pay_data = [["Receipt", "Amount", "Method", "Reference", "Received"]]
    for payment in invoice.payments.all():
        pay_data.append([
            payment.receipt_number, f"{payment.amount}",
            payment.get_method_display(),
            payment.transaction_reference or "-",
            timezone_value(payment.received_at),
        ])
    if len(pay_data) == 1:
        pay_data.append(["-", "-", "-", "-", "-"])
    story.append(_table(pay_data, [3 * cm, 2.5 * cm, 3 * cm, 3.5 * cm, 3 * cm]))
    doc.build(story)
    return response


def receipt_pdf(payment):
    invoice = payment.invoice
    response, doc = _base_doc(f"receipt-{payment.receipt_number}")
    styles = _styles()
    story = [
        Paragraph("AutoCare Workshop", styles["h1n"]),
        Paragraph("Payment receipt", styles["Normal"]),
        Spacer(1, 0.5 * cm),
        Paragraph(_customer_line(invoice).replace("&middot;", "|"),
                  styles["Normal"]),
        Paragraph(
            f"Receipt: {payment.receipt_number} &nbsp;|&nbsp; "
            f"Invoice: {invoice.invoice_number} &nbsp;|&nbsp; "
            f"Job card: #{invoice.job_card_id}", styles["Normal"]),
        Spacer(1, 0.6 * cm),
    ]
    data = [
        ["Amount received", f"{payment.amount}"],
        ["Method", payment.get_method_display()],
        ["Transaction reference", payment.transaction_reference or "-"],
        ["Received by", str(payment.received_by or "-")],
        ["Received at", timezone_value(payment.received_at)],
        ["Invoice total", f"{invoice.total}"],
        ["Amount paid to date", f"{invoice.amount_paid}"],
        ["Outstanding balance", f"{invoice.balance}"],
    ]
    story.append(_table(data, [6 * cm, 6 * cm], header=False))
    doc.build(story)
    return response


def timezone_value(value):
    return value.strftime("%d %b %Y %H:%M") if value else "-"
