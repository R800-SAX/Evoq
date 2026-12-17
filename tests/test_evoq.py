from decimal import Decimal
import pytest
from app import create_app
from app.extensions import db
from app.models import User, Role, UserRole, QuoteRequest, Quotation, Event, Registration, Ticket
from app.utils.seed import seed_initial_data


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        seed_initial_data()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_public_pages_load(client):
    for path in ["/", "/about", "/services/", "/services/robowars", "/services/hardware-events",
                 "/services/media-production", "/events/", "/faq", "/privacy", "/terms", "/contact"]:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} returned {resp.status_code}"


def test_founders_and_partner_content(client):
    resp = client.get("/")
    html = resp.get_data(as_text=True)
    assert "Every Event Has a Story. Let" in html
    assert "Experience That Shapes Our Approach." in html
    assert "Rajyawardhan Saxena" in html
    assert "Piyush Mahipal" in html
    assert "Lakshya Chandera" in html
   

def test_quote_prefill_and_submission(client, app):
    # Prefill via allowlisted category
    resp = client.get("/request-a-quote?category=robowars")
    assert resp.status_code == 200
    assert "selected>RoboWars</option>" in resp.get_data(as_text=True)

    # Extract submission_token from session
    with client.session_transaction() as sess:
        token = sess.get("quote_submission_token")
    assert token

    # Missing required fields returns 400
    bad_resp = client.post("/request-a-quote", data={"submission_token": token, "full_name": ""})
    assert bad_resp.status_code == 400

    # Refresh token after 400
    with client.session_transaction() as sess:
        token = sess.get("quote_submission_token")

    # Valid submission redirects to confirmation (PRG)
    ok_resp = client.post(
        "/request-a-quote",
        data={
            "submission_token": token,
            "full_name": "Aarav Mehta",
            "organization": "Tech Club",
            "email": "aarav@example.com",
            "phone": "+91 9876543210",
            "event_type": "RoboWars",
            "city_venue": "Jaipur",
            "expected_participants": "120",
            "budget_inr": "INR 1,50,000 - 3,00,000",
            "required_services": ["Arena setup", "Technical support"],
            "privacy_consent": "on",
        },
        follow_redirects=True,
    )
    assert ok_resp.status_code == 200
    assert "Thank you, Aarav Mehta." in ok_resp.get_data(as_text=True)
    assert QuoteRequest.query.count() == 1


def test_admin_permissions_and_quotation_pdf(client, app):
    # Unauthenticated redirected
    assert client.get("/admin/").status_code == 302

    # Create admin user
    with app.app_context():
        admin = User(full_name="Admin User", email="admin@evoq.test", is_active=True, is_verified=True)
        admin.set_password("StrongPass123")
        db.session.add(admin)
        db.session.flush()
        role = Role.query.filter_by(name="admin").first()
        db.session.add(UserRole(user_id=admin.id, role_id=role.id))
        qr = QuoteRequest(
            reference_code="EVQ-TEST1234",
            full_name="Client Org",
            email="client@example.com",
            phone="9999999999",
            event_type="RoboWars",
            city_venue="Delhi",
            privacy_consent=True,
        )
        db.session.add(qr)
        db.session.commit()
        qr_id = qr.id

    client.post("/auth/login", data={"email": "admin@evoq.test", "password": "StrongPass123"})
    resp = client.post(
        f"/admin/quotes/{qr_id}",
        data={
            "action": "create_quotation",
            "item_title": "Arena Setup",
            "item_qty": "1",
            "item_rate": "50000.00",
            "tax_rate_percent": "18.00",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    qtn = Quotation.query.first()
    assert qtn is not None
    assert qtn.subtotal_inr == Decimal("50000.00")
    assert qtn.tax_amount_inr == Decimal("9000.00")
    assert qtn.total_inr == Decimal("59000.00")

    pdf_resp = client.get(f"/admin/quotations/{qtn.id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.mimetype == "application/pdf"


def test_event_registration_capacity_and_checkin(client, app):
    with app.app_context():
        ev = Event(slug="test-robowar", title="Test RoboWar", summary="Test", capacity=1, fee_inr=Decimal("0.00"), status="open", is_published=True)
        u1 = User(full_name="User One", email="u1@example.com", is_active=True)
        u1.set_password("Password123")
        u2 = User(full_name="User Two", email="u2@example.com", is_active=True)
        u2.set_password("Password123")
        db.session.add_all([ev, u1, u2])
        db.session.commit()

    client.post("/auth/login", data={"email": "u1@example.com", "password": "Password123"})
    r1 = client.post("/events/test-robowar/register", follow_redirects=True)
    assert r1.status_code == 200
    assert Registration.query.count() == 1
    assert Ticket.query.count() == 1
    client.post("/auth/logout")

    client.post("/auth/login", data={"email": "u2@example.com", "password": "Password123"})
    r2 = client.post("/events/test-robowar/register", follow_redirects=True)
    assert "full capacity" in r2.get_data(as_text=True)
    assert Registration.query.count() == 1


def test_contact_inquiry_and_email_revert(client, app, monkeypatch):
    from app.models import Enquiry
    sent_emails = []

    def fake_send_email(subject, recipients, body_text, body_html=None):
        sent_emails.append({"subject": subject, "recipients": recipients, "body": body_text})
        return True, "Sent"

    monkeypatch.setattr("app.blueprints.main.send_optional_email", fake_send_email)
    app.config["EVOQ_RECEIVER_EMAIL"] = "rajya.sax2004@gmail.com"

    client.get("/contact")
    with client.session_transaction() as sess:
        token = sess.get("inquiry_submission_token")

    resp = client.post(
        "/contact",
        data={
            "submission_token": token,
            "full_name": "Rohan Verma",
            "email": "rohan@example.com",
            "phone": "9876543210",
            "event_category": "Corporate",
            "event_location": "Jaipur",
            "requirements": "Annual celebration for 200 guests",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert Enquiry.query.count() == 1
    assert len(sent_emails) == 2
    assert sent_emails[0]["recipients"] == ["rajya.sax2004@gmail.com"]
    assert sent_emails[1]["recipients"] == ["rohan@example.com"]
    assert "successfully received your event inquiry" in sent_emails[1]["body"]


def test_brochure_pdf_route(client):
    resp = client.get("/brochure")
    assert resp.status_code == 200
    assert resp.mimetype == "application/pdf"
