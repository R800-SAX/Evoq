# EVOQ Development Status

## Completed
- **Project Structure & Configuration**: `config.py`, `app/extensions.py`, `app/__init__.py`, `run.py`, `requirements.txt`, `.env.example`, `.gitignore`.
- **Database Models & Migrations**: Normalized SQLAlchemy models for users, roles, founders, partners, partner_experience, services, event_categories, events, registrations, teams, team_members, robot_specifications, matches, results, payments, refunds, tickets, attendance, certificates, bookings, quote_requests, quote_request_services, quotations, quotation_items, enquiries, sponsors, gallery, announcements, notifications, website_settings, and audit_logs.
- **Public Pages & Brand**: Editorial theme (`#F8F7F4`, `#202420`, `#849486`, `#34483B`, `#DED8CE`), Manrope + Inter typography, homepage, about, founders ("Three minds. One vision."), partner ("The Robo Battleground" with expandable previous experience), services catalogue (`/services`, `/services/robowars`, `/services/hardware-events`, `/services/<slug>`), gallery, FAQ, contact, privacy, and terms.
- **Request a Quote Workflow**: `/request-a-quote` with allowlisted category prefill, server-side validation, honeypot spam check, duplicate submission protection, PRG confirmation, optional email notification, and client quotation viewing (`/quotes/view/<token>`).
- **Events, RoboWars, Payments, Tickets & Certificates**: Event listing/filtering, capacity-checked registration, QR ticket generation, Razorpay order/signature verification, RoboWars robot specifications, and ReportLab PDF generation for quotations and certificates.
- **Admin Console**: Quote inbox with search/filter/CSV export (with formula-injection protection), itemized quotation builder, PDF download, event creation, QR check-in, and founder management.

## Test Results
- `python -m pytest -v` (`tests/test_evoq.py`): **5 passed, 0 failed** (public pages, founders/partner content, quote prefill & submission, admin permissions & quotation PDF, event registration capacity).

## Outstanding Configuration / Assets
- **Missing Assets**: `assets/rajyawardhan-saxena.webp`, `assets/piyush-mahipal.webp`, and `assets/robo-battleground.webp` were not present in the empty workspace; copy them into `app/static/images/founders/` and `app/static/images/partners/` respectively. Lakshay Chandera's portrait uses the initials placeholder (`LC`) until supplied.
- **External Integrations**: `MAIL_*` and `RAZORPAY_*` credentials in `.env` are unconfigured by default and must be set for live email delivery and Razorpay sandbox/production payments.
- **MySQL**: Local migrations and tests ran against SQLite; configure `DATABASE_URL` in `.env` for MySQL in production.
