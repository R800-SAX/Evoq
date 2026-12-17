from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db, limiter
from app.models import User, Role, UserRole
from app.utils.security import normalize_phone, log_audit

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        phone = normalize_phone(request.form.get("phone"))
        organization = (request.form.get("organization") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""

        if not full_name or not email or len(password) < 8:
            flash("Please provide your name, a valid email, and a password of at least 8 characters.", "danger")
            return render_template("auth/register.html")
        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html")
        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.", "warning")
            return render_template("auth/register.html")

        user = User(
            full_name=full_name,
            email=email,
            phone=phone,
            organization=organization,
            is_active=True,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        participant_role = Role.query.filter_by(name="participant").first()
        if participant_role:
            db.session.add(UserRole(user_id=user.id, role_id=participant_role.id))

        log_audit("user_registered", "user", user.id, f"Registered {email}", actor_id=user.id)
        db.session.commit()

        login_user(user)
        flash("Welcome to EVOQ! Your account has been created.", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("15 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")
        if not user.is_active:
            flash("Your account is currently inactive. Please contact support.", "warning")
            return render_template("auth/login.html")

        login_user(user, remember=remember)
        log_audit("user_login", "user", user.id, actor_id=user.id)
        db.session.commit()

        next_url = request.args.get("next")
        if next_url and next_url.startswith("/"):
            return redirect(next_url)
        return redirect(url_for("admin.index" if user.is_staff else "dashboard.index"))

    return render_template("auth/login.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    log_audit("user_logout", "user", current_user.id, actor_id=current_user.id)
    db.session.commit()
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        current_user.full_name = (request.form.get("full_name") or current_user.full_name).strip()
        current_user.phone = normalize_phone(request.form.get("phone"))
        current_user.organization = (request.form.get("organization") or "").strip()
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html")
