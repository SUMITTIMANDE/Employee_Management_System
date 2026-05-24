from functools import wraps

from flask import flash, redirect, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    return check_password_hash(password_hash, password)


def login_url_for_portal(portal: str | None = None) -> str:
    portal = portal or session.get("login_portal")
    if portal == "employee":
        return url_for("auth.login_employee")
    if portal == "admin":
        return url_for("auth.login_admin")
    return url_for("auth.login")


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to access this page.", "warning")
            return redirect(login_url_for_portal())
        return f(*args, **kwargs)

    return decorated


def roles_required(*roles):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please log in to access this page.", "warning")
                return redirect(login_url_for_portal())
            role = session.get("role")
            if role not in roles:
                flash("You do not have permission to access this resource.", "danger")
                return redirect(url_for("dashboard.index"))
            return f(*args, **kwargs)

        return wrapped

    return decorator


def employee_self_only(employee_id_param="employee_id"):
    """Employees may only access their own employee_id."""

    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            role = session.get("role")
            if role == "employee":
                eid = session.get("employee_id")
                target = kwargs.get(employee_id_param)
                if target is not None and eid != target:
                    flash("You can only view your own data.", "danger")
                    if eid:
                        return redirect(
                            url_for("employees.detail", employee_id=eid)
                        )
                    return redirect(url_for("dashboard.index"))
            return f(*args, **kwargs)

        return wrapped

    return decorator


def current_user_id():
    return session.get("user_id")


def current_role():
    return session.get("role")


def current_employee_id():
    return session.get("employee_id")
