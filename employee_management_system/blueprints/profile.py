import os
import uuid

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from config import Config
from utils.auth_helpers import hash_password, login_required, verify_password
from utils.db import execute, fetch_one

bp = Blueprint("profile", __name__, url_prefix="/profile")


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    uid = session.get("user_id")
    role = session.get("role")
    emp = None
    if role == "employee":
        emp = fetch_one(
            """
            SELECT e.*, d.Name AS DepartmentName, u.Username
            FROM dbo.Employees e
            LEFT JOIN dbo.Departments d ON d.DepartmentID = e.DepartmentID
            INNER JOIN dbo.Users u ON u.UserID = e.UserID
            WHERE e.UserID = ?
            """,
            (uid,),
        )
    else:
        emp = fetch_one(
            """
            SELECT a.AdminID, a.FullName, u.Email, u.Username, NULL AS ProfilePhoto
            FROM dbo.Admins a
            INNER JOIN dbo.Users u ON u.UserID = a.UserID
            WHERE a.UserID = ?
            """,
            (uid,),
        )

    if request.method == "POST":
        section = request.form.get("section") or "profile"

        if section == "password":
            current = request.form.get("current_password") or ""
            new_pwd = request.form.get("new_password") or ""
            confirm = request.form.get("confirm_password") or ""
            row = fetch_one(
                "SELECT PasswordHash FROM dbo.Users WHERE UserID = ?",
                (uid,),
            )
            if not row or not verify_password(row["PasswordHash"], current):
                flash("Current password is incorrect.", "danger")
                return redirect(url_for("profile.index"))
            if len(new_pwd) < 8:
                flash("New password must be at least 8 characters.", "danger")
                return redirect(url_for("profile.index"))
            if new_pwd != confirm:
                flash("Password confirmation does not match.", "danger")
                return redirect(url_for("profile.index"))
            execute(
                "UPDATE dbo.Users SET PasswordHash = ? WHERE UserID = ?",
                (hash_password(new_pwd), uid),
            )
            flash("Password updated.", "success")
            return redirect(url_for("profile.index"))

        if section == "profile" and role == "employee" and emp:
            phone = (request.form.get("phone") or "").strip()
            address = (request.form.get("address") or "").strip()
            file = request.files.get("profile_photo")
            profile_photo = emp.get("ProfilePhoto")
            if file and file.filename:
                if allowed_file(file.filename):
                    ext = file.filename.rsplit(".", 1)[1].lower()
                    fname = f"{uuid.uuid4().hex}.{ext}"
                    Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
                    file.save(os.path.join(Config.UPLOAD_FOLDER, fname))
                    profile_photo = fname
                else:
                    flash("Invalid image type.", "danger")
                    return redirect(url_for("profile.index"))

            execute(
                """
                UPDATE dbo.Employees
                SET Phone = ?, Address = ?, ProfilePhoto = ?, UpdatedAt = SYSDATETIME()
                WHERE EmployeeID = ?
                """,
                (phone or None, address or None, profile_photo, emp["EmployeeID"]),
            )
            flash("Profile updated.", "success")
            return redirect(url_for("profile.index"))

        if section == "profile" and role != "employee":
            full_name = (request.form.get("full_name") or "").strip()
            email = (request.form.get("email") or "").strip()
            execute(
                "UPDATE dbo.Admins SET FullName = ? WHERE UserID = ?",
                (full_name, uid),
            )
            execute(
                "UPDATE dbo.Users SET Email = ? WHERE UserID = ?",
                (email, uid),
            )
            flash("Profile updated.", "success")
            return redirect(url_for("profile.index"))

    return render_template("profile.html", emp=emp, role=role)
