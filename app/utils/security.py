import functools
import re
import secrets
from flask import abort, request
from flask_login import current_user
from app.extensions import db
from app.models.audit import AuditLog


def roles_required(*role_names):
    def decorator(view_func):
        @functools.wraps(view_func)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if not current_user.has_role(*role_names):
                abort(403)
            return view_func(*args, **kwargs)
        return wrapped
    return decorator


def log_audit(action: str, entity_type: str, entity_id=None, details: str | None = None, actor_id: int | None = None):
    uid = actor_id if actor_id is not None else (current_user.id if current_user.is_authenticated else None)
    entry = AuditLog(
        actor_id=uid,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details,
        ip_address=request.remote_addr if request else None,
    )
    db.session.add(entry)


def generate_reference(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(4).upper()}"


def normalize_phone(phone: str | None) -> str:
    if not phone:
        return ""
    cleaned = re.sub(r"[^\d+]", "", phone.strip())
    return cleaned[:20]


def sanitize_csv_cell(value) -> str:
    if value is None:
        return ""
    s = str(value)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s
