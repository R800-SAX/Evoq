import io
import secrets
import qrcode
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Event, EventCategory, Registration, Team, Ticket, Certificate
from app.services.pdf_service import generate_certificate_pdf
from app.utils.security import generate_reference, log_audit

events_bp = Blueprint("events", __name__)


@events_bp.route("/")
def index():
    status_filter = request.args.get("status", "all")
    cat_slug = request.args.get("category", "")
    q = (request.args.get("q") or "").strip()

    query = Event.query.filter_by(is_published=True)
    if status_filter in ("upcoming", "open", "completed"):
        query = query.filter_by(status=status_filter)
    if cat_slug:
        cat = EventCategory.query.filter_by(slug=cat_slug).first()
        if cat:
            query = query.filter_by(category_id=cat.id)
    if q:
        query = query.filter(Event.title.ilike(f"%{q}%"))

    events = query.order_by(Event.start_date.asc()).all()
    categories = EventCategory.query.order_by(EventCategory.name).all()
    return render_template(
        "events/index.html",
        events=events,
        categories=categories,
        status_filter=status_filter,
        cat_slug=cat_slug,
        q=q,
    )


@events_bp.route("/<slug>")
def detail(slug: str):
    event = Event.query.filter_by(slug=slug, is_published=True).first_or_404()
    existing_reg = None
    if current_user.is_authenticated:
        existing_reg = Registration.query.filter_by(event_id=event.id, user_id=current_user.id).first()
    return render_template("events/detail.html", event=event, existing_reg=existing_reg)


@events_bp.route("/<slug>/register", methods=["POST"])
@login_required
def register(slug: str):
    event = Event.query.filter_by(slug=slug, is_published=True).first_or_404()
    if event.status not in ("open", "upcoming"):
        flash("Registrations are closed for this event.", "warning")
        return redirect(url_for("events.detail", slug=slug))

    if Registration.query.filter_by(event_id=event.id, user_id=current_user.id).first():
        flash("You are already registered for this event.", "info")
        return redirect(url_for("events.detail", slug=slug))

    if event.capacity and event.capacity > 0 and event.confirmed_count >= event.capacity:
        flash("This event has reached full capacity.", "danger")
        return redirect(url_for("events.detail", slug=slug))

    team_id = None
    if event.is_team_event:
        team_name = (request.form.get("team_name") or "").strip()
        if not team_name:
            flash("Please provide a team name for this team event.", "danger")
            return redirect(url_for("events.detail", slug=slug))
        if Team.query.filter_by(event_id=event.id, name=team_name).first():
            flash("A team with this name already exists in this event.", "danger")
            return redirect(url_for("events.detail", slug=slug))
        team = Team(
            event_id=event.id,
            name=team_name[:120],
            captain_id=current_user.id,
            weight_category=(request.form.get("weight_category") or "").strip()[:60],
        )
        db.session.add(team)
        db.session.flush()
        team_id = team.id

    reg_status = "pending_payment" if event.fee_inr and event.fee_inr > 0 else "confirmed"
    reg = Registration(
        event_id=event.id,
        user_id=current_user.id,
        team_id=team_id,
        registration_code=generate_reference("REG"),
        status=reg_status,
    )
    db.session.add(reg)
    db.session.flush()

    if reg_status == "confirmed":
        db.session.add(Ticket(registration_id=reg.id, token=secrets.token_urlsafe(24)))

    log_audit("event_registered", "registration", reg.id, f"Event {event.slug} ({reg_status})")
    db.session.commit()

    if reg_status == "pending_payment":
        flash("Registration created. Please complete payment to confirm your spot.", "info")
        return redirect(url_for("payments.checkout", registration_id=reg.id))

    flash("You are registered! Your QR ticket is available in your dashboard.", "success")
    return redirect(url_for("dashboard.index"))


@events_bp.route("/tickets/<token>/qr")
@login_required
def ticket_qr(token: str):
    ticket = Ticket.query.filter_by(token=token).first_or_404()
    if ticket.registration.user_id != current_user.id and not current_user.is_staff:
        abort(403)
    img = qrcode.make(ticket.token)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return send_file(buf, mimetype="image/png")


@events_bp.route("/certificates/verify", methods=["GET"])
def verify_certificate():
    code = (request.args.get("code") or "").strip().upper()
    cert = Certificate.query.filter_by(certificate_code=code, is_revoked=False).first() if code else None
    return render_template("events/verify_certificate.html", code=code, cert=cert)


@events_bp.route("/certificates/<code>/download")
@login_required
def download_certificate(code: str):
    cert = Certificate.query.filter_by(certificate_code=code, is_revoked=False).first_or_404()
    if cert.user_id != current_user.id and not current_user.is_staff:
        abort(403)
    pdf_bytes = generate_certificate_pdf(cert)
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"EVOQ-Certificate-{cert.certificate_code}.pdf",
    )
