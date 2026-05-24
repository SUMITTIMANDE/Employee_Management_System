import re

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from utils.auth_helpers import hash_password, login_required, roles_required
from utils.db import execute, fetch_all, fetch_one

bp = Blueprint("admins", __name__, url_prefix="/admins")


@bp.route("/")
@login_required
@roles_required("super_admin")
def list_admins():
    rows = fetch_all(
        """
        SELECT a.AdminID, a.FullName, a.AdminRole, u.Username, u.Email, u.UserID, u.IsActive
        FROM dbo.Admins a
        INNER JOIN dbo.Users u ON u.UserID = a.UserID
        ORDER BY a.AdminRole, a.FullName
        """
    )
    return render_template("admin_management.html", admins=rows)


@bp.route("/add", methods=["GET", "POST"])
@login_required
@roles_required("super_admin")
def add_admin():
    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip()
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        admin_role = (request.form.get("admin_role") or "admin").strip()

        if admin_role not in ("admin", "super_admin"):
            admin_role = "admin"

        errors = []
        if not full_name or not email or not username or not password:
            errors.append("All fields are required.")
        if not re.match(r"^[^@]+@[^@]+\.[^@]+$", email):
            errors.append("Invalid email.")
        if fetch_one("SELECT 1 FROM dbo.Users WHERE Username = ?", (username,)):
            errors.append("Username already exists.")
        if fetch_one("SELECT 1 FROM dbo.Users WHERE Email = ?", (email,)):
            errors.append("Email already exists.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("add_admin.html", form=request.form)

        user_role = "super_admin" if admin_role == "super_admin" else "admin"
        pwd_hash = hash_password(password)
        row_uid = fetch_one(
            """
            INSERT INTO dbo.Users (Username, Email, PasswordHash, Role)
            OUTPUT INSERTED.UserID AS UserID
            VALUES (?, ?, ?, ?)
            """,
            (username, email, pwd_hash, user_role),
        )
        uid = row_uid["UserID"]
        execute(
            """
            INSERT INTO dbo.Admins (UserID, FullName, AdminRole)
            VALUES (?, ?, ?)
            """,
            (uid, full_name, admin_role),
        )
        flash("Admin account created.", "success")
        return redirect(url_for("admins.list_admins"))

    return render_template("add_admin.html", form={})


@bp.route("/<int:admin_id>/edit", methods=["GET", "POST"])
@login_required
@roles_required("super_admin")
def edit_admin(admin_id):
    row = fetch_one(
        """
        SELECT a.AdminID, a.FullName, a.AdminRole, u.UserID, u.Username, u.Email, u.IsActive
        FROM dbo.Admins a
        INNER JOIN dbo.Users u ON u.UserID = a.UserID
        WHERE a.AdminID = ?
        """,
        (admin_id,),
    )
    if not row:
        flash("Admin not found.", "danger")
        return redirect(url_for("admins.list_admins"))

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip()
        admin_role = (request.form.get("admin_role") or row["AdminRole"]).strip()
        is_active = 1 if request.form.get("is_active") == "on" else 0
        new_password = request.form.get("new_password") or ""

        if admin_role not in ("admin", "super_admin"):
            admin_role = row["AdminRole"]

        other = fetch_one(
            "SELECT 1 FROM dbo.Users WHERE Email = ? AND UserID <> ?",
            (email, row["UserID"]),
        )
        if other:
            flash("Email already in use.", "danger")
            return render_template("edit_admin.html", admin=row)

        user_role = "super_admin" if admin_role == "super_admin" else "admin"

        execute(
            "UPDATE dbo.Admins SET FullName = ?, AdminRole = ? WHERE AdminID = ?",
            (full_name, admin_role, admin_id),
        )
        execute(
            "UPDATE dbo.Users SET Email = ?, Role = ?, IsActive = ? WHERE UserID = ?",
            (email, user_role, is_active, row["UserID"]),
        )
        if new_password:
            execute(
                "UPDATE dbo.Users SET PasswordHash = ? WHERE UserID = ?",
                (hash_password(new_password), row["UserID"]),
            )

        flash("Admin updated.", "success")
        return redirect(url_for("admins.list_admins"))

    return render_template("edit_admin.html", admin=row)


@bp.route("/<int:admin_id>/delete", methods=["POST"])
@login_required
@roles_required("super_admin")
def delete_admin(admin_id):
    row = fetch_one(
        "SELECT UserID FROM dbo.Admins WHERE AdminID = ?",
        (admin_id,),
    )
    if not row:
        flash("Admin not found.", "danger")
        return redirect(url_for("admins.list_admins"))
    execute("DELETE FROM dbo.Users WHERE UserID = ?", (row["UserID"],))
    flash("Admin removed.", "info")
    return redirect(url_for("admins.list_admins"))
