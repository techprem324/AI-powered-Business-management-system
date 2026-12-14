import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from app.config import APP_NAME
from app.models import Invoice


def build_receipt_pdf(invoice: Invoice) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16*mm, rightMargin=16*mm, topMargin=16*mm, bottomMargin=16*mm)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#0F172A"), spaceAfter=2)
    sub = ParagraphStyle("Sub", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#475569"))

    story = [
        Paragraph(f"{APP_NAME} — RETAIL TAX RECEIPT", h1),
        Paragraph("Smart Billing · Real-Time Inventory Control · AI Profit Prediction", sub),
        Spacer(1, 10),
    ]
    meta = [
        ["Invoice #:", invoice.invoice_number, "Date:", invoice.created_at.strftime("%d %b %Y, %I:%M %p")],
        ["Customer:", invoice.customer.name if invoice.customer else "Walk-in Customer", "Cashier:", invoice.cashier.name if invoice.cashier else "System"],
        ["Segment / Region:", f"{invoice.segment} / {invoice.region}", "Payment:", invoice.payment_mode.upper()],
    ]
    meta_tbl = Table(meta, colWidths=[30*mm, 62*mm, 24*mm, 62*mm])
    meta_tbl.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9), ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#334155")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.extend([meta_tbl, Spacer(1, 10)])

    rows = [["SKU", "Product", "Qty", "Price", "Disc%", "Tax", "Net Total"]]
    for it in invoice.items:
        rows.append([it.sku, it.product_name[:34], str(it.quantity), f"${it.unit_price:,.2f}", f"{it.discount_percent:.1f}%", f"${it.tax_amount:,.2f}", f"${it.line_total:,.2f}"])
    item_tbl = Table(rows, colWidths=[26*mm, 62*mm, 12*mm, 22*mm, 14*mm, 18*mm, 24*mm])
    item_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E1B4B")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.extend([item_tbl, Spacer(1, 10)])

    totals = [
        ["", "Subtotal:", f"${invoice.subtotal:,.2f}"],
        ["", "Discount:", f"- ${invoice.discount:,.2f}"],
        ["", "Category Tax:", f"${invoice.tax:,.2f}"],
        ["", "Grand Total:", f"${invoice.total:,.2f}"],
    ]
    tot_tbl = Table(totals, colWidths=[114*mm, 32*mm, 32*mm])
    tot_tbl.setStyle(TableStyle([
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("FONTSIZE", (1, 0), (-1, -2), 9),
        ("FONTNAME", (1, -1), (-1, -1), "Helvetica-Bold"), ("FONTSIZE", (1, -1), (-1, -1), 11),
        ("LINEABOVE", (1, -1), (-1, -1), 1.0, colors.HexColor("#0F172A")), ("TOPPADDING", (1, 0), (-1, -1), 4),
    ]))
    story.extend([tot_tbl, Spacer(1, 18), Paragraph("Thank you for shopping with CartIQ. Inventory and analytics updated atomically.", sub)])
    doc.build(story)
    buf.seek(0)
    return buf.getvalue()
