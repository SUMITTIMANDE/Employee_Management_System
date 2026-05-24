import os
import re
import uuid
from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from config import Config
from utils.auth_helpers import hash_password, employee_self_only, login_required, roles_required
from utils.db import execute, fetch_all, fetch_one

bp = Blueprint("employees", __name__, url_prefix="/employees")


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_EXTENSIONS


@bp.route("/")
@login_required
@roles_required("super_admin", "admin")
def list_employees():
    q = (request.args.get("q") or "").strip()
    dept = request.args.get("department_id") or ""

    sql = """
        SELECT e.*, d.Name AS DepartmentName, u.Username
        FROM dbo.Employees e
        LEFT JOIN dbo.Departments d ON d.DepartmentID = e.DepartmentID
        LEFT JOIN dbo.Users u ON u.UserID = e.UserID
        WHERE 1=1
    """
    params = []
    if q:
        sql += " AND (e.FullName LIKE ? OR e.Email LIKE ? OR e.EmployeeCode LIKE ? OR e.Phone LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like, like])
    if dept.isdigit():
        sql += " AND e.DepartmentID = ?"
        params.append(int(dept))
    sql += " ORDER BY e.FullName"

    rows = fetch_all(sql, tuple(params))
    departments = fetch_all("SELECT DepartmentID, Name FROM dbo.Departments ORDER BY Name")
    return render_template(
        "employees.html",
        employees=rows,
        departments=departments,
        q=q,
        department_id=dept,
    )


@bp.route("/add", methods=["GET", "POST"])
@login_required
@roles_required("super_admin", "admin")
def add_employee():
    departments = fetch_all("SELECT DepartmentID, Name FROM dbo.Departments ORDER BY Name")
    if request.method == "POST":
        employee_code = (request.form.get("employee_code") or "").strip()
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        gender = (request.form.get("gender") or "").strip()
        dob = request.form.get("date_of_birth") or None
        address = (request.form.get("address") or "").strip()
        department_id = request.form.get("department_id") or None
        designation = (request.form.get("designation") or "").strip()
        salary_raw = request.form.get("salary") or ""
        joining_date = request.form.get("joining_date") or None

        errors = []
        if not employee_code or not full_name or not email:
            errors.append("Employee code, full name, and email are required.")
        if not re.match(r"^[^@]+@[^@]+\.[^@]+$", email):
            errors.append("Invalid email format.")
        if fetch_one("SELECT 1 FROM dbo.Employees WHERE EmployeeCode = ?", (employee_code,)):
            errors.append("Employee code already exists.")
        if fetch_one("SELECT 1 FROM dbo.Employees WHERE Email = ?", (email,)):
            errors.append("Email already used by another employee.")

        salary = None
        if salary_raw:
            try:
                salary = Decimal(salary_raw)
            except InvalidOperation:
                errors.append("Invalid salary value.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template(
                "add_employee.html",
                departments=departments,
                form=request.form,
            )

        profile_photo = None
        file = request.files.get("profile_photo")
        if file and file.filename:
            if allowed_file(file.filename):
                ext = file.filename.rsplit(".", 1)[1].lower()
                fname = f"{uuid.uuid4().hex}.{ext}"
                Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
                file.save(os.path.join(Config.UPLOAD_FOLDER, fname))
                profile_photo = fname
            else:
                flash("Invalid image type; employee saved without photo.", "warning")

        execute(
            """
            INSERT INTO dbo.Employees (
                UserID, EmployeeCode, FullName, Email, Phone, Gender, DateOfBirth,
                Address, DepartmentID, Designation, Salary, JoiningDate, ProfilePhoto
            )
            VALUES (NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                employee_code,
                full_name,
                email,
                phone or None,
                gender or None,
                dob or None,
                address or None,
                int(department_id) if department_id else None,
                designation or None,
                float(salary) if salary is not None else None,
                joining_date or None,
                profile_photo,
            ),
        )
        flash(
            "Employee HR record saved. Open Edit employee to create portal login (username/password).",
            "success",
        )
        return redirect(url_for("employees.list_employees"))

    return render_template("add_employee.html", departments=departments, form={})


@bp.route("/<int:employee_id>")
@login_required
@employee_self_only()
def detail(employee_id):

    row = fetch_one(
        """
        SELECT e.*, d.Name AS DepartmentName, u.Username
        FROM dbo.Employees e
        LEFT JOIN dbo.Departments d ON d.DepartmentID = e.DepartmentID
        LEFT JOIN dbo.Users u ON u.UserID = e.UserID
        WHERE e.EmployeeID = ?
        """,
        (employee_id,),
    )
    if not row:
        flash("Employee not found.", "danger")
        return redirect(url_for("dashboard.index"))
    return render_template("employee_detail.html", emp=row)


@bp.route("/<int:employee_id>/edit", methods=["GET", "POST"])
@login_required
@roles_required("super_admin", "admin")
def edit_employee(employee_id):
    emp = fetch_one(
        """
        SELECT e.*, u.Username, u.UserID AS LinkedUserID
        FROM dbo.Employees e
        LEFT JOIN dbo.Users u ON u.UserID = e.UserID
        WHERE e.EmployeeID = ?
        """,
        (employee_id,),
    )
    if not emp:
        flash("Employee not found.", "danger")
        return redirect(url_for("employees.list_employees"))

    departments = fetch_all("SELECT DepartmentID, Name FROM dbo.Departments ORDER BY Name")

    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        email = (request.form.get("email") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        gender = (request.form.get("gender") or "").strip()
        dob = request.form.get("date_of_birth") or None
        address = (request.form.get("address") or "").strip()
        department_id = request.form.get("department_id") or None
        designation = (request.form.get("designation") or "").strip()
        salary_raw = request.form.get("salary") or ""
        joining_date = request.form.get("joining_date") or None

        other = fetch_one(
            "SELECT 1 FROM dbo.Employees WHERE Email = ? AND EmployeeID <> ?",
            (email, employee_id),
        )
        if other:
            flash("Email already used by another employee.", "danger")
            return render_template(
                "edit_employee.html",
                emp=emp,
                departments=departments,
            )

        salary = None
        if salary_raw:
            try:
                salary = Decimal(salary_raw)
            except InvalidOperation:
                flash("Invalid salary.", "danger")
                return render_template(
                    "edit_employee.html",
                    emp=emp,
                    departments=departments,
                )

        profile_photo = emp.get("ProfilePhoto")
        file = request.files.get("profile_photo")
        if file and file.filename:
            if allowed_file(file.filename):
                ext = file.filename.rsplit(".", 1)[1].lower()
                fname = f"{uuid.uuid4().hex}.{ext}"
                Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
                file.save(os.path.join(Config.UPLOAD_FOLDER, fname))
                profile_photo = fname
            else:
                flash("Invalid image type; previous photo kept.", "warning")

        execute(
            """
            UPDATE dbo.Employees SET
                FullName = ?, Email = ?, Phone = ?, Gender = ?, DateOfBirth = ?,
                Address = ?, DepartmentID = ?, Designation = ?, Salary = ?,
                JoiningDate = ?, ProfilePhoto = ?, UpdatedAt = SYSDATETIME()
            WHERE EmployeeID = ?
            """,
            (
                full_name,
                email,
                phone or None,
                gender or None,
                dob or None,
                address or None,
                int(department_id) if department_id else None,
                designation or None,
                float(salary) if salary is not None else None,
                joining_date or None,
                profile_photo,
                employee_id,
            ),
        )

        if emp.get("LinkedUserID"):
            execute(
                "UPDATE dbo.Users SET Email = ? WHERE UserID = ?",
                (email, emp["LinkedUserID"]),
            )

        flash("Employee updated.", "success")
        return redirect(url_for("employees.edit_employee", employee_id=employee_id))

    return render_template("edit_employee.html", emp=emp, departments=departments)


@bp.route("/<int:employee_id>/portal-login", methods=["POST"])
@login_required
@roles_required("super_admin", "admin")
def portal_login(employee_id):
    emp = fetch_one(
        "SELECT EmployeeID, Email, UserID FROM dbo.Employees WHERE EmployeeID = ?",
        (employee_id,),
    )
    if not emp:
        flash("Employee not found.", "danger")
        return redirect(url_for("employees.list_employees"))

    portal_username = (request.form.get("portal_username") or "").strip()
    portal_password = request.form.get("portal_password") or ""
    new_password = request.form.get("new_password") or ""

    if not emp.get("UserID"):
        if not portal_username or not portal_password:
            flash("Username and password are required to create employee portal login.", "danger")
            return redirect(url_for("employees.edit_employee", employee_id=employee_id))
        if len(portal_password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return redirect(url_for("employees.edit_employee", employee_id=employee_id))
        if fetch_one("SELECT 1 FROM dbo.Users WHERE Username = ?", (portal_username,)):
            flash("Username already taken.", "danger")
            return redirect(url_for("employees.edit_employee", employee_id=employee_id))

        pwd_hash = hash_password(portal_password)
        row_uid = fetch_one(
            """
            INSERT INTO dbo.Users (Username, Email, PasswordHash, Role)
            OUTPUT INSERTED.UserID AS UserID
            VALUES (?, ?, ?, N'employee')
            """,
            (portal_username, emp["Email"], pwd_hash),
        )
        execute(
            "UPDATE dbo.Employees SET UserID = ? WHERE EmployeeID = ?",
            (row_uid["UserID"], employee_id),
        )
        flash("Employee portal login created. They can sign in at the employee portal.", "success")
    else:
        if new_password:
            if len(new_password) < 8:
                flash("New password must be at least 8 characters.", "danger")
                return redirect(url_for("employees.edit_employee", employee_id=employee_id))
            execute(
                "UPDATE dbo.Users SET PasswordHash = ? WHERE UserID = ?",
                (hash_password(new_password), emp["UserID"]),
            )
            flash("Employee portal password updated.", "success")
        else:
            flash("Enter a new password to reset, or leave blank.", "info")

    return redirect(url_for("employees.edit_employee", employee_id=employee_id))


@bp.route("/<int:employee_id>/delete", methods=["POST"])
@login_required
@roles_required("super_admin", "admin")
def delete_employee(employee_id):
    row = fetch_one("SELECT UserID FROM dbo.Employees WHERE EmployeeID = ?", (employee_id,))
    if not row:
        flash("Employee not found.", "danger")
        return redirect(url_for("employees.list_employees"))
    if row.get("UserID"):
        execute("DELETE FROM dbo.Users WHERE UserID = ?", (row["UserID"],))
    else:
        execute("DELETE FROM dbo.Employees WHERE EmployeeID = ?", (employee_id,))
    flash("Employee removed.", "info")
    return redirect(url_for("employees.list_employees"))
