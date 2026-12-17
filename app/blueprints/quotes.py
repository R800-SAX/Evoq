import secrets
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from flask_login import current_user
from app.extensions import db, limiter
from app.models import QuoteRequest, QuoteRequestService, Quotation, Booking
from app.services.mail_service import send_optional_email
from app.utils.security import generate_reference, normalize_phone, log_audit

quotes_bp = Blueprint("quotes", __name__)

EVENT_TYPES = [
    "RoboWars",
    "RoboSoccer",
    "RoboHurdle Race",
    "RC Events",
    "Hardware Events",
    "Techfests",
    "Robotics Competitions",
    "Workshops",
    "Hackathons",
    "Media & Production",
    "Customized Events",
]

SERVICE_OPTIONS = [
    "Arena setup",
    "Technical support",
    "Team participation support",
    "Judge support",
    "Competition management",
    "Safety coordination",
    "Complete event management",
    "Track setup",
    "Photography",
    "Videography",
    "Graphic design",
    "Social media coverage",
    "Promotional videos",
    "Aftermovies",
    "Live streaming support",
    "Other",
]

BUDGET_OPTIONS = [
    "Not decided",
    "Under INR 50,000",
    "INR 50,000 - 1,50,000",
    "INR 1,50,000 - 3,00,000",
    "INR 3,00,000 - 5,00,000",
    "Above INR 5,00,000",
]

CATEGORY_ALLOWLIST = {
    "robowars": "RoboWars",
    "robosoccer": "RoboSoccer",
    "robohurdle-race": "RoboHurdle Race",
    "rc-events": "RC Events",
    "hardware-events": "Hardware Events",
    "techfests": "Techfests",
    "robotics-competitions": "Robotics Competitions",
    "workshops": "Workshops",
    "hackathons": "Hackathons",
    "media-production": "Media & Production",
    "customized-events": "Customized Events",
}


@quotes_bp.route("/request-a-quote", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def request_quote():
    if request.method == "GET":
        cat_param = (request.args.get("category") or "").strip().lower()
        prefilled_type = CATEGORY_ALLOWLIST.get(cat_param, "")
        submission_token = secrets.token_hex(16)
        session["quote_submission_token"] = submission_token
        return render_template(
            "quotes/request_quote.html",
            event_types=EVENT_TYPES,
            service_options=SERVICE_OPTIONS,
            budget_options=BUDGET_OPTIONS,
            prefilled_type=prefilled_type,
            submission_token=submission_token,
            errors={},
            form_data={},
        )

    # POST
    # Honeypot spam check
    if request.form.get("website"):
        abort(400)

    # Duplicate submission protection
    token = request.form.get("submission_token")
    expected_token = session.pop("quote_submission_token", None)
    if not token or token != expected_token:
        flash("This form was already submitted or expired. Please review your details.", "warning")
        return redirect(url_for("quotes.request_quote"))

    full_name = (request.form.get("full_name") or "").strip()
    organization = (request.form.get("organization") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    phone = normalize_phone(request.form.get("phone"))
    event_type = (request.form.get("event_type") or "").strip()
    preferred_date = (request.form.get("preferred_date") or "").strip()
    is_date_flexible = bool(request.form.get("is_date_flexible"))
    city_venue = (request.form.get("city_venue") or "").strip()
    expected_participants_raw = (request.form.get("expected_participants") or "").strip()
    budget_inr = (request.form.get("budget_inr") or "Not decided").strip()
    selected_services = request.form.getlist("required_services")
    additional_requirements = (request.form.get("additional_requirements") or "").strip()
    privacy_consent = bool(request.form.get("privacy_consent"))

    errors = {}
    if not full_name or len(full_name) > 120:
        errors["full_name"] = "Please enter your full name (max 120 characters)."
    if not email or "@" not in email or len(email) > 150:
        errors["email"] = "Please enter a valid email address."
    if not phone or len(phone) < 7:
        errors["phone"] = "Please enter a valid phone number."
    if event_type not in EVENT_TYPES:
        errors["event_type"] = "Please select a valid event type."
    if not city_venue or len(city_venue) > 200:
        errors["city_venue"] = "Please enter the city or venue."
    if not privacy_consent:
        errors["privacy_consent"] = "You must consent to our privacy policy to submit a request."

    expected_participants = None
    if expected_participants_raw:
        try:
            expected_participants = int(expected_participants_raw)
            if expected_participants < 1 or expected_participants > 100000:
                errors["expected_participants"] = "Participants must be between 1 and 100,000."
        except ValueError:
            errors["expected_participants"] = "Please enter a valid number."

    if budget_inr not in BUDGET_OPTIONS:
        budget_inr = "Not decided"

    valid_services = [s for s in selected_services if s in SERVICE_OPTIONS]

    if errors:
        new_token = secrets.token_hex(16)
        session["quote_submission_token"] = new_token
        return render_template(
            "quotes/request_quote.html",
            event_types=EVENT_TYPES,
            service_options=SERVICE_OPTIONS,
            budget_options=BUDGET_OPTIONS,
            prefilled_type=event_type,
            submission_token=new_token,
            errors=errors,
            form_data=request.form,
        ), 400

    ref = generate_reference("EVQ")
    booking = Booking(
        reference_code=ref,
        user_id=current_user.id if current_user.is_authenticated else None,
        client_name=full_name,
        client_email=email,
        client_phone=phone,
        organization=organization[:150],
        event_type=event_type,
        event_date="Flexible" if is_date_flexible else preferred_date[:80],
        city_venue=city_venue,
        status="pending",
    )
    db.session.add(booking)
    db.session.flush()

    qr = QuoteRequest(
        reference_code=ref,
        user_id=current_user.id if current_user.is_authenticated else None,
        booking_id=booking.id,
        full_name=full_name,
        organization=organization[:150],
        email=email,
        phone=phone,
        event_type=event_type,
        preferred_date=preferred_date[:80],
        is_date_flexible=is_date_flexible,
        city_venue=city_venue,
        expected_participants=expected_participants,
        budget_inr=budget_inr,
        additional_requirements=additional_requirements[:4000],
        privacy_consent=True,
        status="New",
    )
    db.session.add(qr)
    db.session.flush()

    for svc_name in valid_services:
        db.session.add(QuoteRequestService(quote_request_id=qr.id, service_name=svc_name))

    log_audit("quote_request_created", "quote_request", qr.id, f"Ref {ref} ({event_type})")
    db.session.commit()

    email_sent, email_status = send_optional_email(
        subject=f"EVOQ Quote Request Received ({ref})",
        recipients=[email],
        body_text=(
            f"Hello {full_name},\n\n"
            f"Thank you for contacting EVOQ. Your quote request ({ref}) for {event_type} "
            f"has been recorded.\n\nRegards,\nEVOQ Team"
        ),
    )
    session["last_quote_ref"] = ref
    session["last_quote_email_status"] = email_status if not email_sent else "Confirmation email sent."
    return redirect(url_for("quotes.confirmation", ref=ref))


@quotes_bp.route("/request-a-quote/confirmation/<ref>")
def confirmation(ref: str):
    if session.get("last_quote_ref") != ref:
        abort(403)
    qr = QuoteRequest.query.filter_by(reference_code=ref).first_or_404()
    email_status = session.get("last_quote_email_status", "")
    return render_template("quotes/confirmation.html", quote_request=qr, email_status=email_status)


@quotes_bp.route("/quotes/view/<token>", methods=["GET", "POST"])
def view_quotation(token: str):
    quotation = Quotation.query.filter_by(access_token=token).first_or_404()
    if quotation.token_expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        return render_template("errors/error.html", code=410, title="Link Expired", message="This quotation link has expired."), 410

    if request.method == "POST":
        decision = request.form.get("decision")
        note = (request.form.get("note") or "").strip()
        if decision in ("Accepted", "Declined") and quotation.status == "Sent":
            quotation.status = decision
            quotation.client_decision_note = note[:1000]
            quotation.decided_at = datetime.now(timezone.utc)
            quotation.quote_request.status = decision
            log_audit(f"quotation_{decision.lower()}", "quotation", quotation.id, f"Client decision: {decision}")
            db.session.commit()
            flash(f"Quotation marked as {decision}.", "success")
            return redirect(url_for("quotes.view_quotation", token=token))

    return render_template("quotes/view_quotation.html", quotation=quotation)
