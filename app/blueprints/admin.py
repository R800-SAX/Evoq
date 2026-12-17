import csv
import io
import itertools
import secrets
from datetime import datetime, timedelta, timezone, date
from decimal import Decimal
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, Response
from flask_login import login_required, current_user
from app.extensions import db
from app.models import (
    QuoteRequest,
    Quotation,
    QuotationItem,
    Event,
    EventCategory,
    Service,
    Founder,
    Partner,
    Enquiry,
    AuditLog,
    Ticket,
    Attendance,
    Certificate,
    Registration,
    User,
)
from app.services.pdf_service import generate_quotation_pdf
from app.services.mail_service import send_optional_email
from app.utils.security import roles_required, log_audit, generate_reference, sanitize_csv_cell

admin_bp = Blueprint("admin", __name__)

QUOTE_STATUSES = [
    "New",
    "Under Review",
    "Consultation",
    "Quote Prepared",
    "Quote Sent",
    "Accepted",
    "Declined",
    "Closed",
]


@admin_bp.route("/")
@login_required
@roles_required("event_manager", "admin", "super_admin")
def index():
    stats = {
        "quote_requests": QuoteRequest.query.count(),
        "new_quotes": QuoteRequest.query.filter_by(status="New").count(),
        "events": Event.query.count(),
        "registrations": Registration.query.count(),
        "enquiries": Enquiry.query.count(),
    }
    recent_quotes = QuoteRequest.query.order_by(QuoteRequest.created_at.desc()).limit(5).all()
    recent_logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(10).all()
    return render_template("admin/index.html", stats=stats, recent_quotes=recent_quotes, recent_logs=recent_logs)


@admin_bp.route("/quotes")
@login_required
@roles_required("event_manager", "admin", "super_admin")
def quotes_inbox():
    q = (request.args.get("q") or "").strip()
    status = request.args.get("status", "")
    category = request.args.get("category", "")

    query = QuoteRequest.query
    if q:
        query = query.filter(
            (QuoteRequest.reference_code.ilike(f"%{q}%"))
            | (QuoteRequest.full_name.ilike(f"%{q}%"))
            | (QuoteRequest.email.ilike(f"%{q}%"))
            | (QuoteRequest.organization.ilike(f"%{q}%"))
        )
    if status in QUOTE_STATUSES:
        query = query.filter_by(status=status)
    if category:
        query = query.filter_by(event_type=category)

    quotes = query.order_by(QuoteRequest.created_at.desc()).all()
    return render_template(
        "admin/quotes_inbox.html",
        quotes=quotes,
        statuses=QUOTE_STATUSES,
        q=q,
        status=status,
        category=category,
    )


@admin_bp.route("/quotes/export.csv")
@login_required
@roles_required("event_manager", "admin", "super_admin")
def export_quotes_csv():
    quotes = QuoteRequest.query.order_by(QuoteRequest.created_at.desc()).all()
    si = io.StringIO()
    writer = csv.writer(si)
    writer.writerow(["Reference", "Name", "Organization", "Email", "Phone", "Event Type", "City/Venue", "Budget", "Status", "Created At"])
    for qr in quotes:
        writer.writerow([
            sanitize_csv_cell(qr.reference_code),
            sanitize_csv_cell(qr.full_name),
            sanitize_csv_cell(qr.organization),
            sanitize_csv_cell(qr.email),
            sanitize_csv_cell(qr.phone),
            sanitize_csv_cell(qr.event_type),
            sanitize_csv_cell(qr.city_venue),
            sanitize_csv_cell(qr.budget_inr),
            sanitize_csv_cell(qr.status),
            qr.created_at.strftime("%Y-%m-%d %H:%M"),
        ])
    log_audit("quotes_exported", "quote_request", details=f"Exported {len(quotes)} rows")
    db.session.commit()
    return Response(
        si.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=evoq-quotes.csv"},
    )


@admin_bp.route("/quotes/<int:quote_id>", methods=["GET", "POST"])
@login_required
@roles_required("event_manager", "admin", "super_admin")
def quote_detail(quote_id: int):
    qr = QuoteRequest.query.get_or_404(quote_id)
    staff_users = User.query.all()

    if request.method == "POST":
        action = request.form.get("action")
        if action == "update_meta":
            new_status = request.form.get("status")
            if new_status in QUOTE_STATUSES:
                qr.status = new_status
            qr.internal_notes = (request.form.get("internal_notes") or "").strip()
            staff_id = request.form.get("assigned_staff_id")
            qr.assigned_staff_id = int(staff_id) if staff_id and staff_id.isdigit() else None
            log_audit("quote_request_updated", "quote_request", qr.id, f"Status={qr.status}")
            db.session.commit()
            flash("Quote request updated.", "success")
            return redirect(url_for("admin.quote_detail", quote_id=qr.id))

        if action == "create_quotation":
            titles = request.form.getlist("item_title")
            descs = request.form.getlist("item_desc")
            qtys = request.form.getlist("item_qty")
            rates = request.form.getlist("item_rate")
            tax_raw = request.form.get("tax_rate_percent") or "0"
            valid_until_raw = request.form.get("valid_until") or ""
            terms = (request.form.get("terms") or "").strip()

            try:
                tax_rate = Decimal(tax_raw)
            except Exception:
                tax_rate = Decimal("0.00")

            valid_until = None
            if valid_until_raw:
                try:
                    valid_until = date.fromisoformat(valid_until_raw)
                except ValueError:
                    valid_until = None

            quotation = Quotation(
                quote_request_id=qr.id,
                quotation_number=generate_reference("QTN"),
                access_token=secrets.token_urlsafe(32),
                token_expires_at=datetime.now(timezone.utc) + timedelta(days=30),
                tax_rate_percent=tax_rate,
                valid_until=valid_until,
                terms=terms,
                status="Draft",
                created_by_id=current_user.id,
            )
            db.session.add(quotation)
            db.session.flush()

            subtotal = Decimal("0.00")
            for t, d, q_val, r_val in itertools.zip_longest(titles, descs, qtys, rates, fillvalue=""):
                t_clean = (t or "").strip()
                if not t_clean:
                    continue
                try:
                    qty = Decimal(q_val or "1")
                    rate = Decimal(r_val or "0")
                except Exception:
                    continue
                line_total = (qty * rate).quantize(Decimal("0.01"))
                subtotal += line_total
                db.session.add(
                    QuotationItem(
                        quotation_id=quotation.id,
                        scope_title=t_clean[:180],
                        description=(d or "").strip()[:500],
                        quantity=qty,
                        rate_inr=rate,
                        line_total_inr=line_total,
                    )
                )

            tax_amount = (subtotal * tax_rate / Decimal("100")).quantize(Decimal("0.01"))
            quotation.subtotal_inr = subtotal
            quotation.tax_amount_inr = tax_amount
            quotation.total_inr = subtotal + tax_amount
            qr.status = "Quote Prepared"

            log_audit("quotation_created", "quotation", quotation.id, f"Total INR {quotation.total_inr}")
            db.session.commit()
            flash(f"Quotation {quotation.quotation_number} created.", "success")
            return redirect(url_for("admin.quote_detail", quote_id=qr.id))

    return render_template("admin/quote_detail.html", qr=qr, statuses=QUOTE_STATUSES, staff_users=staff_users)


@admin_bp.route("/quotations/<int:quotation_id>/pdf")
@login_required
@roles_required("event_manager", "admin", "super_admin")
def quotation_pdf(quotation_id: int):
    quotation = Quotation.query.get_or_404(quotation_id)
    pdf_bytes = generate_quotation_pdf(quotation)
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{quotation.quotation_number}.pdf",
    )


@admin_bp.route("/quotations/<int:quotation_id>/send", methods=["POST"])
@login_required
@roles_required("event_manager", "admin", "super_admin")
def send_quotation(quotation_id: int):
    quotation = Quotation.query.get_or_404(quotation_id)
    quotation.status = "Sent"
    quotation.sent_at = datetime.now(timezone.utc)
    quotation.quote_request.status = "Quote Sent"

    view_url = url_for("quotes.view_quotation", token=quotation.access_token, _external=True)
    sent, status_msg = send_optional_email(
        subject=f"EVOQ Quotation {quotation.quotation_number}",
        recipients=[quotation.quote_request.email],
        body_text=f"Hello {quotation.quote_request.full_name},\n\nView your quotation here: {view_url}\n",
    )
    log_audit("quotation_sent", "quotation", quotation.id, f"Email={sent} ({status_msg})")
    db.session.commit()
    flash(f"Quotation marked as Sent. ({status_msg})", "success" if sent else "info")
    return redirect(url_for("admin.quote_detail", quote_id=quotation.quote_request_id))


@admin_bp.route("/events", methods=["GET", "POST"])
@login_required
@roles_required("event_manager", "admin", "super_admin")
def manage_events():
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        slug = (request.form.get("slug") or "").strip().lower()
        summary = (request.form.get("summary") or "").strip()
        venue = (request.form.get("venue") or "").strip()
        city = (request.form.get("city") or "").strip()
        capacity = int(request.form.get("capacity") or 0)
        fee_inr = Decimal(request.form.get("fee_inr") or "0.00")
        is_team = bool(request.form.get("is_team_event"))
        cat_id = request.form.get("category_id")

        if title and slug and summary:
            ev = Event(
                title=title,
                slug=slug,
                summary=summary,
                venue=venue,
                city=city,
                capacity=capacity,
                fee_inr=fee_inr,
                is_team_event=is_team,
                category_id=int(cat_id) if cat_id and cat_id.isdigit() else None,
                status="open",
                is_published=True,
            )
            db.session.add(ev)
            log_audit("event_created", "event", details=slug)
            db.session.commit()
            flash("Event created.", "success")
        return redirect(url_for("admin.manage_events"))

    events = Event.query.order_by(Event.created_at.desc()).all()
    categories = EventCategory.query.order_by(EventCategory.name).all()
    return render_template("admin/events.html", events=events, categories=categories)


@admin_bp.route("/checkin", methods=["GET", "POST"])
@login_required
@roles_required("volunteer", "event_manager", "admin", "super_admin")
def checkin():
    result_msg = None
    if request.method == "POST":
        token = (request.form.get("token") or "").strip()
        ticket = Ticket.query.filter_by(token=token, is_active=True).first()
        if not ticket:
            result_msg = ("danger", "Invalid or inactive ticket token.")
        elif ticket.attendance:
            result_msg = ("warning", f"Already checked in at {ticket.attendance.checked_in_at.strftime('%Y-%m-%d %H:%M')} UTC.")
        else:
            db.session.add(Attendance(ticket_id=ticket.id, checked_in_by_id=current_user.id))
            log_audit("ticket_checked_in", "ticket", ticket.id)
            db.session.commit()
            result_msg = ("success", f"Checked in: {ticket.registration.user.full_name} ({ticket.registration.event.title})")
    return render_template("admin/checkin.html", result_msg=result_msg)


@admin_bp.route("/founders", methods=["GET", "POST"])
@login_required
@roles_required("admin", "super_admin")
def manage_founders():
    if request.method == "POST":
        fid = request.form.get("founder_id")
        founder = Founder.query.get_or_404(int(fid))
        founder.name = (request.form.get("name") or founder.name).strip()
        founder.designation = (request.form.get("designation") or founder.designation).strip()
        founder.object_position = (request.form.get("object_position") or "50% 20%").strip()
        founder.linkedin_url = (request.form.get("linkedin_url") or "").strip() or None
        founder.is_visible = bool(request.form.get("is_visible"))
        db.session.commit()
        flash("Founder updated.", "success")
        return redirect(url_for("admin.manage_founders"))

    founders = Founder.query.order_by(Founder.display_order).all()
    return render_template("admin/founders.html", founders=founders)


@admin_bp.route("/inquiries", methods=["GET", "POST"])
@login_required
@roles_required("event_manager", "admin", "super_admin")
def inquiries_inbox():
    if request.method == "POST":
        inq_id = request.form.get("inquiry_id")
        new_status = request.form.get("status")
        inq = Enquiry.query.get_or_404(int(inq_id))
        if new_status in ("New", "Reviewed", "Contacted", "Closed"):
            inq.status = new_status
            log_audit("inquiry_status_updated", "enquiry", inq.id, f"Status={new_status}")
            db.session.commit()
            flash("Inquiry status updated.", "success")
        return redirect(url_for("admin.inquiries_inbox"))

    status_filter = request.args.get("status", "")
    query = Enquiry.query
    if status_filter in ("New", "Reviewed", "Contacted", "Closed"):
        query = query.filter_by(status=status_filter)
    inquiries = query.order_by(Enquiry.created_at.desc()).all()
    return render_template("admin/inquiries.html", inquiries=inquiries, status_filter=status_filter)
