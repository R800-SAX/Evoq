import hmac
import hashlib
import secrets
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort
from flask_login import login_required, current_user
from app.extensions import db, csrf
from app.models import Registration, Payment, Ticket
from app.utils.security import generate_reference, log_audit
from config import Config

payments_bp = Blueprint("payments", __name__)


@payments_bp.route("/checkout/<int:registration_id>", methods=["GET", "POST"])
@login_required
def checkout(registration_id: int):
    reg = Registration.query.get_or_404(registration_id)
    if reg.user_id != current_user.id and not current_user.is_staff:
        abort(403)

    if reg.status == "confirmed":
        flash("This registration is already confirmed.", "info")
        return redirect(url_for("dashboard.index"))

    razorpay_ready = Config.is_razorpay_configured(current_app)
    payment = Payment.query.filter_by(registration_id=reg.id).order_by(Payment.created_at.desc()).first()

    if request.method == "POST":
        if not razorpay_ready:
            flash("Razorpay is not configured in this environment. No payment was processed.", "warning")
            return redirect(url_for("payments.checkout", registration_id=reg.id))

        import razorpay
        client = razorpay.Client(auth=(current_app.config["RAZORPAY_KEY_ID"], current_app.config["RAZORPAY_KEY_SECRET"]))
        amount_paise = int(reg.event.fee_inr * 100)
        receipt = generate_reference("RCPT")
        order = client.order.create({"amount": amount_paise, "currency": "INR", "receipt": receipt})

        payment = Payment(
            registration_id=reg.id,
            user_id=current_user.id,
            amount_inr=reg.event.fee_inr,
            razorpay_order_id=order["id"],
            status="created",
            receipt_number=receipt,
        )
        db.session.add(payment)
        db.session.commit()

    return render_template(
        "payments/checkout.html",
        registration=reg,
        payment=payment,
        razorpay_ready=razorpay_ready,
        razorpay_key_id=current_app.config.get("RAZORPAY_KEY_ID", ""),
    )


@payments_bp.route("/verify", methods=["POST"])
@login_required
def verify_payment():
    order_id = request.form.get("razorpay_order_id", "")
    payment_id = request.form.get("razorpay_payment_id", "")
    signature = request.form.get("razorpay_signature", "")

    payment = Payment.query.filter_by(razorpay_order_id=order_id).first_or_404()
    if payment.user_id != current_user.id and not current_user.is_staff:
        abort(403)

    if payment.status == "paid":
        return redirect(url_for("dashboard.index"))

    secret = current_app.config.get("RAZORPAY_KEY_SECRET", "")
    expected = hmac.new(secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        payment.status = "failed"
        db.session.commit()
        flash("Payment signature verification failed.", "danger")
        return redirect(url_for("payments.checkout", registration_id=payment.registration_id))

    payment.razorpay_payment_id = payment_id
    payment.razorpay_signature = signature
    payment.status = "paid"
    payment.paid_at = datetime.now(timezone.utc)

    reg = payment.registration
    if reg:
        reg.status = "confirmed"
        if not reg.ticket:
            db.session.add(Ticket(registration_id=reg.id, token=secrets.token_urlsafe(24)))

    log_audit("payment_verified", "payment", payment.id, f"Order {order_id}")
    db.session.commit()
    flash("Payment verified and registration confirmed!", "success")
    return redirect(url_for("dashboard.index"))


@payments_bp.route("/webhook", methods=["POST"])
@csrf.exempt
def razorpay_webhook():
    webhook_secret = current_app.config.get("RAZORPAY_WEBHOOK_SECRET", "")
    if not webhook_secret:
        return {"status": "unconfigured"}, 503

    sig = request.headers.get("X-Razorpay-Signature", "")
    body = request.get_data()
    expected = hmac.new(webhook_secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        return {"status": "invalid_signature"}, 400

    return {"status": "ok"}, 200
