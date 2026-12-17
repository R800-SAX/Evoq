from decimal import Decimal
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Event, EventCategory, Match, Team, RobotSpecification, Announcement
from app.utils.security import log_audit

robowars_bp = Blueprint("robowars", __name__)


@robowars_bp.route("/")
def index():
    cat = EventCategory.query.filter_by(slug="robowars").first()
    events = Event.query.filter_by(category_id=cat.id, is_published=True).all() if cat else []
    matches = Match.query.order_by(Match.scheduled_at.asc()).limit(20).all()
    announcements = Announcement.query.filter_by(is_public=True).order_by(Announcement.created_at.desc()).limit(5).all()
    return render_template("robowars/index.html", events=events, matches=matches, announcements=announcements)


@robowars_bp.route("/team/<int:team_id>/robot", methods=["GET", "POST"])
@login_required
def robot_spec(team_id: int):
    team = Team.query.get_or_404(team_id)
    if team.captain_id != current_user.id and not current_user.is_staff:
        flash("Only the team captain or staff can update robot specifications.", "danger")
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        robot_name = (request.form.get("robot_name") or "").strip()
        weight_raw = request.form.get("weight_kg") or "0"
        try:
            weight_kg = Decimal(weight_raw)
        except Exception:
            weight_kg = Decimal("0")

        if not robot_name or weight_kg <= 0:
            flash("Please provide a valid robot name and weight.", "danger")
            return render_template("robowars/robot_spec.html", team=team, spec=team.robot_spec)

        spec = team.robot_spec or RobotSpecification(team_id=team.id)
        spec.robot_name = robot_name[:120]
        spec.weight_kg = weight_kg
        spec.dimensions = (request.form.get("dimensions") or "").strip()[:120]
        spec.weapon_type = (request.form.get("weapon_type") or "").strip()[:120]
        spec.drive_system = (request.form.get("drive_system") or "").strip()[:120]
        spec.battery_spec = (request.form.get("battery_spec") or "").strip()[:120]
        spec.safety_notes = (request.form.get("safety_notes") or "").strip()[:1000]
        db.session.add(spec)
        log_audit("robot_spec_updated", "team", team.id, f"Robot {spec.robot_name}")
        db.session.commit()
        flash("Robot specifications saved.", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("robowars/robot_spec.html", team=team, spec=team.robot_spec)
