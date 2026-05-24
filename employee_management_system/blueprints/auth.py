from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from utils.auth_helpers import verify_password
from utils.db import fetch_one

bp = Blueprint("auth", __name__, url_prefix="")


def _establish_session(row):
    session.clear()
    session["user_id"] = row["UserID"]
    session["username"] = row["Username"]
    session["role"] = row["Role"]
    session["employee_id"] = row.get("EmployeeID")
    session.permanent = True


def _authenticate(username: str):
    return fetch_one(
        """
        SELECT u.UserID, u.Username, u.PasswordHash, u.Role, u.IsActive, e.EmployeeID
        FROM dbo.Users u
        LEFT JOIN dbo.Employees e ON e.UserID = u.UserID
        WHERE u.Username = ?
        """,
        (username,),
    )


@bp.route("/login")
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard.index"))
    return render_template("login_landing.html")


@bp.route("/login/admin", methods=["GET", "POST"])
def login_admin():
    if session.get("user_id"):
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template("login_admin.html")

        row = _authenticate(username)
        if not row or not row.get("IsActive"):
            flash("Invalid credentials or inactive account.", "danger")
            return render_template("login_admin.html")

        if row["Role"] not in ("super_admin", "admin"):
            flash("This portal is for administrators only. Use the employee sign-in.", "warning")
            return render_template("login_admin.html")

        if not verify_password(row["PasswordHash"], password):
            flash("Invalid credentials.", "danger")
            return render_template("login_admin.html")

        session["login_portal"] = "admin"
        _establish_session(row)
        flash("Welcome back!", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("login_admin.html")


@bp.route("/login/employee", methods=["GET", "POST"])
def login_employee():
    if session.get("user_id"):
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if not username or not password:
            flash("Username and password are required.", "danger")
            return render_template("login_employee.html")

        row = _authenticate(username)
        if not row or not row.get("IsActive"):
            flash("Invalid credentials or inactive account.", "danger")
            return render_template("login_employee.html")

        if row["Role"] != "employee":
            flash("This portal is for employees only. Use the admin sign-in.", "warning")
            return render_template("login_employee.html")

        if not verify_password(row["PasswordHash"], password):
            flash("Invalid credentials.", "danger")
            return render_template("login_employee.html")

        session["login_portal"] = "employee"
        _establish_session(row)
        flash("Welcome back!", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("login_employee.html")


@bp.route("/logout")
def logout():
    portal = session.get("login_portal")
    session.clear()
    flash("You have been logged out.", "info")
    if portal == "employee":
        return redirect(url_for("auth.login_employee"))
    if portal == "admin":
        return redirect(url_for("auth.login_admin"))
    return redirect(url_for("auth.login"))


@bp.route("/forgot-password/admin", methods=["GET", "POST"])
def forgot_password_admin():
    if request.method == "POST":
        flash(
            "Password reset is handled by your Super Admin. Contact them to set a new password.",
            "info",
        )
        return redirect(url_for("auth.login_admin"))
    return render_template("forgot_password.html", portal="admin")


@bp.route("/forgot-password/employee", methods=["GET", "POST"])
def forgot_password_employee():
    if request.method == "POST":
        flash(
            "Password reset is handled by your administrator. Contact HR or your admin.",
            "info",
        )
        return redirect(url_for("auth.login_employee"))
    return render_template("forgot_password.html", portal="employee")
