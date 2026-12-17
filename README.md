# EVOQ — Event Management Platform

**Where ideas become experiences.**

EVOQ is a Flask-based web platform for managing Techfests, RoboWars, robotics, hardware competitions, workshops, hackathons, media production, and customized events.

## Windows Local Setup

1. Ensure Python 3.12+ is installed.
2. Create and activate the virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Configure environment variables:
   ```powershell
   copy .env.example .env
   ```
   Edit `.env` with your `SECRET_KEY`, `DATABASE_URL` (MySQL or SQLite), and optional `MAIL_*` / `RAZORPAY_*` credentials.
5. Run database migrations and seed initial data:
   ```powershell
   flask --app run.py db upgrade
   flask --app run.py seed
   ```
6. Create an initial super admin:
   ```powershell
   flask --app run.py create-admin
   ```
7. Start the development server:
   ```powershell
   python run.py
   ```
8. Run automated tests:
   ```powershell
   python -m pytest -v
   ```

## Production Deployment

Use `waitress-serve --host=0.0.0.0 --port=8000 run:app` on Windows or `gunicorn -w 4 -b 0.0.0.0:8000 run:app` on Linux behind an HTTPS reverse proxy (Nginx/IIS).
