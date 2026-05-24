from calendar import monthrange
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from utils.auth_helpers import login_required, roles_required
from utils.db import execute, fetch_all, fetch_one

bp = Blueprint("attendance", __name__, url_prefix="/attendance")


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    role = session.get("role")
    eid = session.get("employee_id")
    today = date.today().isoformat()

    if request.method == "POST" and role in ("super_admin", "admin"):
        raw_emp = request.form.get("employee_id")
        if not raw_emp:
            flash("Add an employee before marking attendance.", "warning")
            return redirect(url_for("attendance.index"))
        emp_id = int(raw_emp)
        att_date = request.form.get("attendance_date") or today
        status = request.form.get("status") or "Present"
        check_in = request.form.get("check_in") or None
        check_out = request.form.get("check_out") or None

        if status not in ("Present", "Absent", "Half-Day"):
            flash("Invalid status.", "danger")
            return redirect(url_for("attendance.index"))

        existing = fetch_one(
            """
            SELECT AttendanceID FROM dbo.Attendance
            WHERE EmployeeID = ? AND AttendanceDate = ?
            """,
            (emp_id, att_date),
        )
        if existing:
            execute(
                """
                UPDATE dbo.Attendance
                SET Status = ?, CheckInTime = ?, CheckOutTime = ?
                WHERE AttendanceID = ?
                """,
                (status, check_in, check_out, existing["AttendanceID"]),
            )
        else:
            execute(
                """
                INSERT INTO dbo.Attendance (EmployeeID, AttendanceDate, Status, CheckInTime, CheckOutTime)
                VALUES (?, ?, ?, ?, ?)
                """,
                (emp_id, att_date, status, check_in, check_out),
            )
        flash("Attendance saved.", "success")
        return redirect(url_for("attendance.index"))

    employee_list = []
    if role in ("super_admin", "admin"):
        employee_list = fetch_all(
            "SELECT EmployeeID, FullName, EmployeeCode FROM dbo.Employees ORDER BY FullName"
        )

    filter_month = request.args.get("month") or str(date.today().month)
    filter_year = request.args.get("year") or str(date.today().year)
    try:
        m, y = int(filter_month), int(filter_year)
    except ValueError:
        m, y = date.today().month, date.today().year

    start = date(y, m, 1).isoformat()
    last_day = monthrange(y, m)[1]
    end = date(y, m, last_day).isoformat()

    if role in ("super_admin", "admin"):
        history = fetch_all(
            """
            SELECT a.*, e.FullName, e.EmployeeCode
            FROM dbo.Attendance a
            INNER JOIN dbo.Employees e ON e.EmployeeID = a.EmployeeID
            WHERE a.AttendanceDate BETWEEN ? AND ?
            ORDER BY a.AttendanceDate DESC, e.FullName
            """,
            (start, end),
        )
    else:
        if not eid:
            history = []
        else:
            history = fetch_all(
                """
                SELECT a.*, e.FullName, e.EmployeeCode
                FROM dbo.Attendance a
                INNER JOIN dbo.Employees e ON e.EmployeeID = a.EmployeeID
                WHERE a.EmployeeID = ? AND a.AttendanceDate BETWEEN ? AND ?
                ORDER BY a.AttendanceDate DESC
                """,
                (eid, start, end),
            )

    monthly_summary = []
    if role in ("super_admin", "admin"):
        monthly_summary = fetch_all(
            """
            SELECT e.FullName, e.EmployeeCode,
                   SUM(CASE WHEN a.Status = N'Present' THEN 1 ELSE 0 END) AS PresentDays,
                   SUM(CASE WHEN a.Status = N'Absent' THEN 1 ELSE 0 END) AS AbsentDays,
                   CAST(SUM(CASE WHEN a.Status = N'Half-Day' THEN 1 ELSE 0 END) AS DECIMAL(9,1)) AS HalfDays
            FROM dbo.Employees e
            LEFT JOIN dbo.Attendance a ON a.EmployeeID = e.EmployeeID
                AND a.AttendanceDate BETWEEN ? AND ?
            GROUP BY e.EmployeeID, e.FullName, e.EmployeeCode
            ORDER BY e.FullName
            """,
            (start, end),
        )
    elif eid:
        monthly_summary = fetch_all(
            """
            SELECT e.FullName, e.EmployeeCode,
                   SUM(CASE WHEN a.Status = N'Present' THEN 1 ELSE 0 END) AS PresentDays,
                   SUM(CASE WHEN a.Status = N'Absent' THEN 1 ELSE 0 END) AS AbsentDays,
                   CAST(SUM(CASE WHEN a.Status = N'Half-Day' THEN 1 ELSE 0 END) AS DECIMAL(9,1)) AS HalfDays
            FROM dbo.Employees e
            LEFT JOIN dbo.Attendance a ON a.EmployeeID = e.EmployeeID
                AND a.AttendanceDate BETWEEN ? AND ?
            WHERE e.EmployeeID = ?
            GROUP BY e.EmployeeID, e.FullName, e.EmployeeCode
            """,
            (start, end, eid),
        )

    return render_template(
        "attendance.html",
        employee_list=employee_list,
        history=history,
        monthly_summary=monthly_summary,
        filter_month=m,
        filter_year=y,
        today=today,
        role=role,
    )
