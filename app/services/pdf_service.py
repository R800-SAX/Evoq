import io
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def generate_quotation_pdf(quotation) -> bytes:
    """Generate a clean editorial-styled PDF for a Quotation."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # Header
    c.setFillColor(colors.HexColor("#34483B"))
    c.rect(0, height - 32 * mm, width, 32 * mm, fill=1, stroke=0)

    c.setFillColor(colors.HexColor("#F8F7F4"))
    c.setFont("Helvetica-Bold", 20)
    c.drawString(20 * mm, height - 18 * mm, "EVOQ")
    c.setFont("Helvetica", 10)
    c.drawString(20 * mm, height - 24 * mm, "Where ideas become experiences.")

    c.setFont("Helvetica-Bold", 14)
    c.drawRightString(width - 20 * mm, height - 18 * mm, f"QUOTATION {quotation.quotation_number}")
    c.setFont("Helvetica", 9)
    c.drawRightString(width - 20 * mm, height - 24 * mm, f"Status: {quotation.status}")

    # Client & Request Info
    y = height - 46 * mm
    qr = quotation.quote_request
    c.setFillColor(colors.HexColor("#202420"))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(20 * mm, y, "Prepared For:")
    c.setFont("Helvetica", 10)
    y -= 6 * mm
    c.drawString(20 * mm, y, qr.full_name + (f" ({qr.organization})" if qr.organization else ""))
    y -= 5 * mm
    c.drawString(20 * mm, y, f"Email: {qr.email} | Phone: {qr.phone}")
    y -= 5 * mm
    c.drawString(20 * mm, y, f"Event Type: {qr.event_type} | City/Venue: {qr.city_venue}")
    if quotation.valid_until:
        c.drawRightString(width - 20 * mm, y + 11 * mm, f"Valid Until: {quotation.valid_until.strftime('%d %b %Y')}")
    c.drawRightString(width - 20 * mm, y + 5 * mm, f"Ref: {qr.reference_code}")

    # Line items table header
    y -= 14 * mm
    c.setFillColor(colors.HexColor("#DED8CE"))
    c.rect(20 * mm, y - 2 * mm, width - 40 * mm, 8 * mm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#202420"))
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(23 * mm, y + 0.5 * mm, "Scope / Item")
    c.drawRightString(125 * mm, y + 0.5 * mm, "Qty")
    c.drawRightString(155 * mm, y + 0.5 * mm, "Rate (INR)")
    c.drawRightString(width - 23 * mm, y + 0.5 * mm, "Total (INR)")

    y -= 9 * mm
    c.setFont("Helvetica", 9.5)
    for item in quotation.items:
        if y < 40 * mm:
            c.showPage()
            y = height - 30 * mm
        c.drawString(23 * mm, y, item.scope_title[:55])
        c.drawRightString(125 * mm, y, f"{item.quantity:.2f}")
        c.drawRightString(155 * mm, y, f"{item.rate_inr:,.2f}")
        c.drawRightString(width - 23 * mm, y, f"{item.line_total_inr:,.2f}")
        y -= 6 * mm
        if item.description:
            c.setFont("Helvetica", 8)
            c.setFillColor(colors.HexColor("#555555"))
            c.drawString(25 * mm, y, item.description[:85])
            c.setFillColor(colors.HexColor("#202420"))
            c.setFont("Helvetica", 9.5)
            y -= 5 * mm

    # Totals
    y -= 6 * mm
    c.line(115 * mm, y + 3 * mm, width - 20 * mm, y + 3 * mm)
    c.setFont("Helvetica", 10)
    c.drawString(120 * mm, y - 3 * mm, "Subtotal:")
    c.drawRightString(width - 23 * mm, y - 3 * mm, f"INR {quotation.subtotal_inr:,.2f}")
    y -= 6 * mm
    c.drawString(120 * mm, y - 3 * mm, f"Tax ({quotation.tax_rate_percent:.2f}%):")
    c.drawRightString(width - 23 * mm, y - 3 * mm, f"INR {quotation.tax_amount_inr:,.2f}")
    y -= 8 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(120 * mm, y - 3 * mm, "Total:")
    c.drawRightString(width - 23 * mm, y - 3 * mm, f"INR {quotation.total_inr:,.2f}")

    # Terms
    if quotation.terms:
        y -= 16 * mm
        c.setFont("Helvetica-Bold", 9.5)
        c.drawString(20 * mm, y, "Terms & Conditions:")
        c.setFont("Helvetica", 8.5)
        for line in quotation.terms.splitlines()[:6]:
            y -= 4.5 * mm
            c.drawString(20 * mm, y, line[:100])

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.getvalue()


def generate_certificate_pdf(cert) -> bytes:
    """Generate a landscape certificate PDF."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=landscape(A4))
    width, height = landscape(A4)

    # Background & Border
    c.setFillColor(colors.HexColor("#F8F7F4"))
    c.rect(0, 0, width, height, fill=1, stroke=0)
    c.setStrokeColor(colors.HexColor("#34483B"))
    c.setLineWidth(3)
    c.rect(15 * mm, 15 * mm, width - 30 * mm, height - 30 * mm, fill=0, stroke=1)

    c.setFillColor(colors.HexColor("#34483B"))
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(width / 2, height - 45 * mm, "EVOQ")
    c.setFont("Helvetica", 11)
    c.drawCentredString(width / 2, height - 53 * mm, "Where ideas become experiences.")

    c.setFillColor(colors.HexColor("#202420"))
    c.setFont("Helvetica-Bold", 28)
    c.drawCentredString(width / 2, height - 80 * mm, cert.title)

    c.setFont("Helvetica", 13)
    c.drawCentredString(width / 2, height - 98 * mm, "This is proudly presented to")

    c.setFont("Helvetica-Bold", 26)
    c.setFillColor(colors.HexColor("#34483B"))
    c.drawCentredString(width / 2, height - 115 * mm, cert.recipient_name)

    c.setFillColor(colors.HexColor("#202420"))
    c.setFont("Helvetica", 13)
    c.drawCentredString(
        width / 2,
        height - 132 * mm,
        f"For {cert.achievement} in {cert.event.title if cert.event else 'EVOQ Event'}",
    )

    c.setFont("Helvetica", 9.5)
    c.setFillColor(colors.HexColor("#555555"))
    c.drawString(25 * mm, 25 * mm, f"Certificate ID: {cert.certificate_code}")
    c.drawRightString(width - 25 * mm, 25 * mm, f"Issued: {cert.issued_at.strftime('%d %b %Y')}")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer.getvalue()
