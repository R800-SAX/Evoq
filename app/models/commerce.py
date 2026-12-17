from datetime import datetime, timezone
from decimal import Decimal
from app.extensions import db


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    registration_id = db.Column(db.Integer, db.ForeignKey("registrations.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    amount_inr = db.Column(db.Numeric(10, 2), nullable=False)
    currency = db.Column(db.String(10), default="INR", nullable=False)
    provider = db.Column(db.String(40), default="razorpay", nullable=False)
    razorpay_order_id = db.Column(db.String(100), unique=True, nullable=True, index=True)
    razorpay_payment_id = db.Column(db.String(100), unique=True, nullable=True, index=True)
    razorpay_signature = db.Column(db.String(255))
    status = db.Column(db.String(40), default="created", nullable=False, index=True)  # created, paid, failed, refunded
    receipt_number = db.Column(db.String(60), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    paid_at = db.Column(db.DateTime, nullable=True)

    registration = db.relationship("Registration", foreign_keys=[registration_id])
    user = db.relationship("User", foreign_keys=[user_id])
    refunds = db.relationship("Refund", back_populates="payment", cascade="all, delete-orphan")


class Refund(db.Model):
    __tablename__ = "refunds"

    id = db.Column(db.Integer, primary_key=True)
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id", ondelete="CASCADE"), nullable=False, index=True)
    amount_inr = db.Column(db.Numeric(10, 2), nullable=False)
    reason = db.Column(db.Text)
    provider_refund_id = db.Column(db.String(100))
    status = db.Column(db.String(40), default="requested", nullable=False)  # requested, processed, rejected
    processed_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    payment = db.relationship("Payment", back_populates="refunds")


class Ticket(db.Model):
    __tablename__ = "tickets"

    id = db.Column(db.Integer, primary_key=True)
    registration_id = db.Column(db.Integer, db.ForeignKey("registrations.id", ondelete="CASCADE"), unique=True, nullable=False)
    token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    issued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    registration = db.relationship("Registration", back_populates="ticket")
    attendance = db.relationship("Attendance", back_populates="ticket", uselist=False, cascade="all, delete-orphan")


class Attendance(db.Model):
    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id", ondelete="CASCADE"), unique=True, nullable=False)
    checked_in_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    checked_in_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    ticket = db.relationship("Ticket", back_populates="attendance")


class Certificate(db.Model):
    __tablename__ = "certificates"

    id = db.Column(db.Integer, primary_key=True)
    certificate_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    recipient_name = db.Column(db.String(150), nullable=False)
    achievement = db.Column(db.String(150), default="Participation")
    issued_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    issued_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    is_revoked = db.Column(db.Boolean, default=False, nullable=False)

    user = db.relationship("User", foreign_keys=[user_id])
    event = db.relationship("Event", foreign_keys=[event_id])
