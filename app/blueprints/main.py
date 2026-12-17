import os
import secrets
from urllib.parse import quote_plus
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, session, send_file, abort
from app.extensions import db, limiter
from app.models import Founder, Partner, Service, Event, GalleryItem, Enquiry
from app.services.mail_service import send_optional_email

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    founders = Founder.query.filter_by(is_visible=True).order_by(Founder.display_order).all()
    services = Service.query.filter_by(is_active=True, is_featured=True).order_by(Service.display_order).all()
    upcoming_events = (
        Event.query.filter(Event.is_published.is_(True), Event.status.in_(["upcoming", "open"]))
        .order_by(Event.start_date.asc())
        .limit(3)
        .all()
    )
    gallery_items = GalleryItem.query.filter_by(is_visible=True).order_by(GalleryItem.created_at.desc()).limit(6).all()
    return render_template(
        "main/index.html",
        founders=founders,
        services=services,
        upcoming_events=upcoming_events,
        gallery_items=gallery_items,
    )


@main_bp.route("/about")
def about():
    founders = Founder.query.filter_by(is_visible=True).order_by(Founder.display_order).all()
    return render_template("main/about.html", founders=founders)


@main_bp.route("/partners/robo-battleground")
def partner_robo_battleground():
    partner = Partner.query.filter_by(slug="robo-battleground", is_visible=True).first_or_404()
    return render_template("main/partner_detail.html", partner=partner)


@main_bp.route("/gallery")
def gallery():
    items = GalleryItem.query.filter_by(is_visible=True).order_by(GalleryItem.created_at.desc()).all()
    return render_template("main/gallery.html", items=items)


@main_bp.route("/faq")
def faq():
    return render_template("main/faq.html")


@main_bp.route("/privacy")
def privacy():
    return render_template("main/privacy.html")


@main_bp.route("/terms")
def terms():
    return render_template("main/terms.html")


@main_bp.route("/brochure")
def brochure():
    pdf_path = os.path.join(current_app.root_path, "static", "docs", "evoq-technical-brochure.pdf")
    if not os.path.exists(pdf_path):
        abort(404)
    as_attachment = request.args.get("download") == "1"
    return send_file(
        pdf_path,
        mimetype="application/pdf",
        as_attachment=as_attachment,
        download_name="EVOQ-Technical-Events-Brochure.pdf",
    )


@main_bp.route("/contact", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def contact():
    whatsapp_number = current_app.config.get("EVOQ_WHATSAPP_NUMBER", "")
    business_email = current_app.config.get("EVOQ_BUSINESS_EMAIL", "")
    receiver_email = current_app.config.get("EVOQ_RECEIVER_EMAIL", "")

    if request.method == "GET":
        token = secrets.token_hex(16)
        session["inquiry_submission_token"] = token
        submitted_wa_url = session.pop("submitted_wa_url", None)
        return render_template(
            "main/contact.html",
            whatsapp_number=whatsapp_number,
            business_email=business_email,
            submission_token=token,
            submitted_wa_url=submitted_wa_url,
        )

    # Honeypot spam check
    if request.form.get("website"):
        return redirect(url_for("main.contact"))

    # Duplicate submission protection
    token = request.form.get("submission_token")
    expected_token = session.pop("inquiry_submission_token", None)
    if not token or token != expected_token:
        flash("This inquiry was already submitted or expired. Please submit again if needed.", "warning")
        return redirect(url_for("main.contact"))

    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    phone = (request.form.get("phone") or "").strip()
    organization = (request.form.get("organization") or "").strip()
    event_category = (request.form.get("event_category") or "").strip()
    event_date = (request.form.get("event_date") or "").strip()
    expected_guests = (request.form.get("expected_guests") or "").strip()
    event_location = (request.form.get("event_location") or "").strip()
    budget_range = (request.form.get("budget_range") or "").strip()
    requirements = (request.form.get("requirements") or "").strip()

    if not full_name or not email or not phone or not event_category:
        flash("Please complete all required fields.", "danger")
        new_token = secrets.token_hex(16)
        session["inquiry_submission_token"] = new_token
        return render_template(
            "main/contact.html",
            whatsapp_number=whatsapp_number,
            business_email=business_email,
            submission_token=new_token,
            submitted_wa_url=None,
        ), 400

    details = (
        f"Category: {event_category}\n"
        f"Organization: {organization or 'N/A'}\n"
        f"Date: {event_date or 'Flexible'}\n"
        f"Expected Guests: {expected_guests or 'N/A'}\n"
        f"Location: {event_location or 'N/A'}\n"
        f"Budget Range: {budget_range or 'Not decided'}\n\n"
        f"Requirements:\n{requirements}"
    )
    enq = Enquiry(
        enquiry_type="event_inquiry",
        full_name=full_name[:120],
        email=email[:150],
        phone=phone[:30],
        organization=organization[:150],
        subject=f"Event Inquiry: {event_category}"[:180],
        message=details[:4000],
    )
    db.session.add(enq)
    db.session.commit()

    if receiver_email:
        send_optional_email(
            subject=f"New EVOQ Event Inquiry: {event_category} ({full_name})",
            recipients=[receiver_email],
            body_text=(
                f"New Event Inquiry Received\n\n"
                f"Name: {full_name}\n"
                f"Email: {email}\n"
                f"Phone: {phone}\n"
                f"Organization: {organization or 'N/A'}\n"
                f"Category: {event_category}\n"
                f"Date: {event_date or 'Flexible'}\n"
                f"Location: {event_location or 'N/A'}\n"
                f"Expected Guests: {expected_guests or 'N/A'}\n"
                f"Budget: {budget_range or 'Not decided'}\n\n"
                f"Requirements:\n{requirements}"
            ),
        )

    # Send acknowledgement revert email to customer (when SMTP is configured)
    send_optional_email(
        subject=f"EVOQ — We have received your event inquiry ({event_category})",
        recipients=[email],
        body_text=(
            f"Hello {full_name},\n\n"
            f"Thank you for reaching out to EVOQ!\n"
            f"We have successfully received your event inquiry for {event_category}.\n\n"
            f"Summary of your request:\n"
            f"- Event Date: {event_date or 'Flexible'}\n"
            f"- Location: {event_location or 'TBD'}\n"
            f"- Expected Guests: {expected_guests or 'TBD'}\n"
            f"- Approximate Budget: {budget_range or 'Not decided'}\n\n"
            f"Our team will review your requirements and get back to you shortly.\n\n"
            f"Warm regards,\n"
            f"EVOQ Team\n"
            f"Experiences Beyond Expectations."
        ),
    )

    if whatsapp_number:
        wa_msg = (
            f"Hello EVOQ Team! I just submitted an event inquiry.\n"
            f"Name: {full_name}\n"
            f"Email: {email}\n"
            f"Phone: {phone}\n"
            f"Category: {event_category}\n"
            f"Date: {event_date or 'Flexible'}\n"
            f"Guests: {expected_guests or 'TBD'}\n"
            f"Location: {event_location or 'TBD'}\n"
            f"Budget: {budget_range or 'Not decided'}\n"
            f"Requirements: {requirements or 'N/A'}"
        )
        session["submitted_wa_url"] = f"https://wa.me/{whatsapp_number}?text={quote_plus(wa_msg)}"

    flash("Thank you! Your event inquiry has been saved. Our team will reach out shortly.", "success")
    return redirect(url_for("main.contact"))
