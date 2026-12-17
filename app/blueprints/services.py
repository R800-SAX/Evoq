import json
from flask import Blueprint, render_template
from app.models import Service, Partner

services_bp = Blueprint("services", __name__)


@services_bp.route("/")
def index():
    services = Service.query.filter_by(is_active=True).order_by(Service.display_order).all()
    return render_template("services/index.html", services=services)


@services_bp.route("/robowars")
def robowars():
    service = Service.query.filter_by(slug="robowars", is_active=True).first_or_404()
    deliverables = json.loads(service.deliverables_json or "[]")
    return render_template("services/robowars.html", service=service, deliverables=deliverables)


@services_bp.route("/hardware-events")
def hardware_events():
    hardware_slugs = ["robosoccer", "robohurdle-race", "rc-events"]
    sub_services = (
        Service.query.filter(Service.slug.in_(hardware_slugs), Service.is_active.is_(True))
        .order_by(Service.display_order)
        .all()
    )
    return render_template("services/hardware_events.html", sub_services=sub_services)


@services_bp.route("/<slug>")
def detail(slug: str):
    service = Service.query.filter_by(slug=slug, is_active=True).first_or_404()
    deliverables = json.loads(service.deliverables_json or "[]")
    return render_template("services/detail.html", service=service, deliverables=deliverables)
