from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models import Registration, Payment, Certificate, QuoteRequest, Announcement

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    registrations = Registration.query.filter_by(user_id=current_user.id).order_by(Registration.created_at.desc()).all()
    payments = Payment.query.filter_by(user_id=current_user.id).order_by(Payment.created_at.desc()).all()
    certificates = Certificate.query.filter_by(user_id=current_user.id, is_revoked=False).order_by(Certificate.issued_at.desc()).all()
    quote_requests = QuoteRequest.query.filter(
        (QuoteRequest.user_id == current_user.id) | (QuoteRequest.email == current_user.email)
    ).order_by(QuoteRequest.created_at.desc()).all()
    announcements = Announcement.query.filter_by(is_public=True).order_by(Announcement.created_at.desc()).limit(5).all()

    return render_template(
        "dashboard/index.html",
        registrations=registrations,
        payments=payments,
        certificates=certificates,
        quote_requests=quote_requests,
        announcements=announcements,
    )
