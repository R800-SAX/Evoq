from datetime import datetime, timezone
from decimal import Decimal
from app.extensions import db


class Booking(db.Model):
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    reference_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    client_name = db.Column(db.String(120), nullable=False)
    client_email = db.Column(db.String(150), nullable=False, index=True)
    client_phone = db.Column(db.String(30), nullable=False)
    organization = db.Column(db.String(150))
    event_type = db.Column(db.String(100), nullable=False)
    event_date = db.Column(db.String(80))
    city_venue = db.Column(db.String(200))
    status = db.Column(db.String(40), default="pending", nullable=False, index=True)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


class QuoteRequest(db.Model):
    __tablename__ = "quote_requests"

    id = db.Column(db.Integer, primary_key=True)
    reference_code = db.Column(db.String(40), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id", ondelete="SET NULL"), nullable=True)
    full_name = db.Column(db.String(120), nullable=False)
    organization = db.Column(db.String(150))
    email = db.Column(db.String(150), nullable=False, index=True)
    phone = db.Column(db.String(30), nullable=False)
    event_type = db.Column(db.String(100), nullable=False, index=True)
    preferred_date = db.Column(db.String(80))
    is_date_flexible = db.Column(db.Boolean, default=False, nullable=False)
    city_venue = db.Column(db.String(200), nullable=False)
    expected_participants = db.Column(db.Integer)
    budget_inr = db.Column(db.String(80), nullable=False, default="Not decided")
    additional_requirements = db.Column(db.Text)
    privacy_consent = db.Column(db.Boolean, default=True, nullable=False)
    status = db.Column(db.String(40), default="New", nullable=False, index=True)
    assigned_staff_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    internal_notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    services = db.relationship("QuoteRequestService", back_populates="quote_request", cascade="all, delete-orphan")
    quotations = db.relationship("Quotation", back_populates="quote_request", cascade="all, delete-orphan")
    assigned_staff = db.relationship("User", foreign_keys=[assigned_staff_id])
    user = db.relationship("User", foreign_keys=[user_id])


class QuoteRequestService(db.Model):
    __tablename__ = "quote_request_services"

    id = db.Column(db.Integer, primary_key=True)
    quote_request_id = db.Column(db.Integer, db.ForeignKey("quote_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    service_name = db.Column(db.String(100), nullable=False)

    quote_request = db.relationship("QuoteRequest", back_populates="services")


class Quotation(db.Model):
    __tablename__ = "quotations"

    id = db.Column(db.Integer, primary_key=True)
    quote_request_id = db.Column(db.Integer, db.ForeignKey("quote_requests.id", ondelete="CASCADE"), nullable=False, index=True)
    quotation_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    access_token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    token_expires_at = db.Column(db.DateTime, nullable=False)
    subtotal_inr = db.Column(db.Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    tax_rate_percent = db.Column(db.Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    tax_amount_inr = db.Column(db.Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total_inr = db.Column(db.Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    valid_until = db.Column(db.Date, nullable=True)
    terms = db.Column(db.Text)
    status = db.Column(db.String(40), default="Draft", nullable=False)  # Draft, Sent, Accepted, Declined
    client_decision_note = db.Column(db.Text)
    decided_at = db.Column(db.DateTime, nullable=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    sent_at = db.Column(db.DateTime, nullable=True)

    quote_request = db.relationship("QuoteRequest", back_populates="quotations")
    items = db.relationship("QuotationItem", back_populates="quotation", cascade="all, delete-orphan")


class QuotationItem(db.Model):
    __tablename__ = "quotation_items"

    id = db.Column(db.Integer, primary_key=True)
    quotation_id = db.Column(db.Integer, db.ForeignKey("quotations.id", ondelete="CASCADE"), nullable=False, index=True)
    scope_title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text)
    quantity = db.Column(db.Numeric(10, 2), default=Decimal("1.00"), nullable=False)
    rate_inr = db.Column(db.Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    line_total_inr = db.Column(db.Numeric(12, 2), default=Decimal("0.00"), nullable=False)

    quotation = db.relationship("Quotation", back_populates="items")


class Enquiry(db.Model):
    __tablename__ = "enquiries"

    id = db.Column(db.Integer, primary_key=True)
    enquiry_type = db.Column(db.String(40), default="contact", nullable=False, index=True)  # contact, sponsorship
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(30))
    organization = db.Column(db.String(150))
    subject = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(40), default="New", nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


class Sponsor(db.Model):
    __tablename__ = "sponsors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    tier = db.Column(db.String(60))
    website_url = db.Column(db.String(255))
    logo_filename = db.Column(db.String(255))
    is_visible = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
