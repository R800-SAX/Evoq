from flask import Blueprint, redirect, url_for

bookings_bp = Blueprint("bookings", __name__)


@bookings_bp.route("/")
def index():
    return redirect(url_for("quotes.request_quote"))
