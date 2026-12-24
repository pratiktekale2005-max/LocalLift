from decimal import Decimal
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from app.models.invoice import Invoice


def format_inr(value: Decimal | float | int | str) -> str:
    """Format numbers using Indian grouping (e.g., 1,23,456.00)."""
    dec = Decimal(str(value)).quantize(Decimal("0.01"))
    sign = "-" if dec < 0 else ""
    whole, frac = f"{abs(dec):.2f}".split(".")
    if len(whole) > 3:
        last3 = whole[-3:]
        rest = whole[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        whole = ",".join(groups) + "," + last3
    return f"{sign}Rs. {whole}.{frac}"


def generate_invoice_pdf(invoice: Invoice) -> bytes:
    """Generate a clean A4 PDF invoice from persisted snapshot data."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Invoice {invoice.invoice_number}",
    )
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#14213D")
    primary = colors.HexColor("#2455D6")
    muted = colors.HexColor("#F5F7FC")
    slate = colors.HexColor("#475569")

    title_style = ParagraphStyle("LLTitle", parent=styles["Heading1"], textColor=navy, fontSize=18, spaceAfter=2)
    label_style = ParagraphStyle("LLLabel", parent=styles["Normal"], textColor=slate, fontSize=9, leading=13)
    normal_style = ParagraphStyle("LLNormal", parent=styles["Normal"], textColor=navy, fontSize=9.5, leading=13)
    badge_style = ParagraphStyle("LLBadge", parent=styles["Normal"], textColor=primary, fontSize=10, spaceAfter=6)

    biz = invoice.business_snapshot or {}
    story = []

    heading_label = "DRAFT INVOICE / ESTIMATE" if invoice.status == "draft" else "INVOICE"
    story.append(Paragraph(str(biz.get("name") or "Business"), title_style))
    story.append(Paragraph(f"{heading_label} &nbsp;|&nbsp; Status: <b>{invoice.status.replace('_', ' ').upper()}</b>", badge_style))

    biz_lines = []
    if biz.get("address"):
        biz_lines.append(str(biz["address"]))
    city_line = ", ".join(str(x) for x in [biz.get("city"), biz.get("state"), biz.get("pincode")] if x)
    if city_line:
        biz_lines.append(city_line)
    if biz.get("phone"):
        biz_lines.append(f"Phone: {biz['phone']}")
    if biz.get("email"):
        biz_lines.append(f"Email: {biz['email']}")
    if biz.get("gstin"):
        biz_lines.append(f"GSTIN (owner-supplied): {biz['gstin']}")

    cust_lines = [f"<b>Bill To:</b> {invoice.customer_name}"]
    if invoice.customer_phone:
        cust_lines.append(f"Phone: {invoice.customer_phone}")
    if invoice.customer_email:
        cust_lines.append(f"Email: {invoice.customer_email}")
    if invoice.customer_address:
        cust_lines.append(invoice.customer_address)

    meta_lines = [
        f"<b>Invoice No:</b> {invoice.invoice_number}",
        f"<b>Invoice Date:</b> {invoice.invoice_date.isoformat()}",
    ]
    if invoice.due_date:
        meta_lines.append(f"<b>Due Date:</b> {invoice.due_date.isoformat()}")
    if invoice.payment_method:
        meta_lines.append(f"<b>Method:</b> {invoice.payment_method}")

    header_tbl = Table(
        [
            [
                Paragraph("<br/>".join(biz_lines) or "—", label_style),
                Paragraph("<br/>".join(meta_lines), normal_style),
            ],
            [
                Paragraph("<br/>".join(cust_lines), normal_style),
                Paragraph("", normal_style),
            ],
        ],
        colWidths=[110 * mm, 68 * mm],
    )
    header_tbl.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 1), (-1, 1), muted),
                ("BOX", (0, 1), (-1, 1), 0.5, colors.HexColor("#E2E8F0")),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(header_tbl)
    story.append(Spacer(1, 12))

    rows = [["Item / Service", "Qty", "Unit Price", "Line Total"]]
    for item in invoice.items:
        rows.append(
            [
                item.description,
                str(item.quantity),
                format_inr(item.unit_price),
                format_inr(item.line_total),
            ]
        )
    item_tbl = Table(rows, colWidths=[92 * mm, 18 * mm, 34 * mm, 34 * mm], repeatRows=1)
    item_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, muted]),
                ("PADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(item_tbl)
    story.append(Spacer(1, 10))

    amount_due = max(Decimal("0.00"), Decimal(invoice.total_amount) - Decimal(invoice.amount_paid))
    totals = [["Subtotal", format_inr(invoice.subtotal)]]
    if Decimal(invoice.discount_amount) > 0:
        totals.append(["Discount", f"- {format_inr(invoice.discount_amount)}"])
    if invoice.tax_enabled and Decimal(invoice.tax_rate_percent) > 0:
        tlabel = invoice.tax_label or "Tax"
        totals.append([f"{tlabel} ({invoice.tax_rate_percent}%)", format_inr(invoice.tax_amount)])
    totals.append(["Grand Total", format_inr(invoice.total_amount)])
    totals.append(["Amount Paid", format_inr(invoice.amount_paid)])
    totals.append(["Balance Due", format_inr(amount_due)])

    totals_tbl = Table(totals, colWidths=[45 * mm, 38 * mm], hAlign="RIGHT")
    totals_tbl.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("FONTNAME", (0, -3), (-1, -3), "Helvetica-Bold"),
                ("BACKGROUND", (0, -3), (-1, -3), muted),
                ("LINEABOVE", (0, -3), (-1, -3), 0.8, primary),
                ("PADDING", (0, 0), (-1, -1), 6),
                ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ]
        )
    )
    story.append(totals_tbl)
    story.append(Spacer(1, 14))

    if invoice.notes:
        story.append(Paragraph(f"<b>Notes:</b> {invoice.notes}", label_style))
        story.append(Spacer(1, 6))
    if invoice.terms:
        story.append(Paragraph(f"<b>Terms:</b> {invoice.terms}", label_style))
        story.append(Spacer(1, 6))

    story.append(
        Paragraph(
            "<i>Disclaimer: This document is generated for business record-keeping via LocalLift. "
            "Tax/GST compliance and statutory validity must be verified by a qualified professional "
            "where applicable.</i>",
            ParagraphStyle("LLDisclaimer", parent=styles["Normal"], textColor=slate, fontSize=7.5, leading=10),
        )
    )

    doc.build(story)
    return buf.getvalue()
