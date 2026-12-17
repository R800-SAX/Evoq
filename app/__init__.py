import os
import click
from flask import Flask, render_template
from config import config_by_name, Config
from app.extensions import db, migrate, login_manager, csrf, mail, limiter


def create_app(config_name: str | None = None) -> Flask:
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")
    cfg = config_by_name.get(config_name, config_by_name["development"])

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(cfg)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["PRIVATE_UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["PUBLIC_UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)
    limiter.init_app(app)

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, int(user_id))

    @app.context_processor
    def inject_globals():
        return {
            "mail_configured": Config.is_mail_configured(app),
            "razorpay_configured": Config.is_razorpay_configured(app),
            "evoq_whatsapp_number": app.config.get("EVOQ_WHATSAPP_NUMBER", ""),
            "evoq_business_email": app.config.get("EVOQ_BUSINESS_EMAIL", ""),
        }

    # Register Blueprints
    from app.blueprints.main import main_bp
    from app.blueprints.auth import auth_bp
    from app.blueprints.services import services_bp
    from app.blueprints.quotes import quotes_bp
    from app.blueprints.bookings import bookings_bp
    from app.blueprints.events import events_bp
    from app.blueprints.robowars import robowars_bp
    from app.blueprints.payments import payments_bp
    from app.blueprints.dashboard import dashboard_bp
    from app.blueprints.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(services_bp, url_prefix="/services")
    app.register_blueprint(quotes_bp)
    app.register_blueprint(bookings_bp, url_prefix="/bookings")
    app.register_blueprint(events_bp, url_prefix="/events")
    app.register_blueprint(robowars_bp, url_prefix="/robowars")
    app.register_blueprint(payments_bp, url_prefix="/payments")
    app.register_blueprint(dashboard_bp, url_prefix="/dashboard")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # Error handlers
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/error.html", code=403, title="Access Denied", message="You do not have permission to view this page."), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/error.html", code=404, title="Page Not Found", message="The requested page could not be found."), 404

    @app.errorhandler(429)
    def too_many(e):
        return render_template("errors/error.html", code=429, title="Too Many Requests", message="Please wait a moment before trying again."), 429

    # CLI commands
    @app.cli.command("seed")
    def seed_cmd():
        """Seed initial roles, founders, partner, services and categories."""
        from app.utils.seed import seed_initial_data
        seed_initial_data()
        click.echo("Initial EVOQ data seeded.")

    @app.cli.command("create-admin")
    @click.option("--name", prompt=True)
    @click.option("--email", prompt=True)
    @click.option("--password", prompt=True, hide_input=True, confirmation_prompt=True)
    def create_admin_cmd(name, email, password):
        """Create an initial super_admin user."""
        from app.models import User, Role, UserRole
        from app.utils.seed import seed_initial_data

        seed_initial_data()
        email_norm = email.strip().lower()
        if User.query.filter_by(email=email_norm).first():
            click.echo("A user with this email already exists.")
            return
        user = User(full_name=name.strip(), email=email_norm, is_active=True, is_verified=True)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        for rname in ("admin", "super_admin"):
            role = Role.query.filter_by(name=rname).first()
            if role:
                db.session.add(UserRole(user_id=user.id, role_id=role.id))
        db.session.commit()
        click.echo(f"Super admin {email_norm} created.")

    return app


app = create_app(os.environ.get("FLASK_ENV", "development"))

if not app.config.get("TESTING"):
    with app.app_context():
        db.create_all()
        from app.utils.seed import seed_initial_data
        seed_initial_data()
