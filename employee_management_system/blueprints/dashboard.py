from datetime import date

from flask import Blueprint, render_template, session

from utils.auth_helpers import login_required
from utils.db import fetch_all, fetch_one

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@login_required
def index():
    role = session.get("role")
    today = date.today()
    eid = session.get("employee_id")
    is_admin_view = role in ("super_admin", "admin")

    stats = {
        "total_employees": 0,
        "total_admins": 0,
        "present_today": 0,
        "absent_today": 0,
        "pending_leaves": 0,
        "departments": 0,
        "my_pending_leaves": 0,
        "my_present_month": 0,
        "my_absent_month": 0,
    }

    if is_admin_view:
        stats["total_employees"] = fetch_one(
            "SELECT COUNT(*) AS c FROM dbo.Employees"
        )["c"]
        stats["departments"] = fetch_one(
            "SELECT COUNT(*) AS c FROM dbo.Departments"
        )["c"]
        admin_row = fetch_one(
            "SELECT COUNT(*) AS c FROM dbo.Admins WHERE AdminRole = N'admin'"
        )
        stats["total_admins"] = admin_row["c"] if admin_row else 0

        present_row = fetch_one(
            """
            SELECT COUNT(*) AS c FROM dbo.Attendance
            WHERE AttendanceDate = ? AND Status = N'Present'
            """,
            (today,),
        )
        stats["present_today"] = present_row["c"] if present_row else 0

        absent_row = fetch_one(
            """
            SELECT COUNT(*) AS c FROM dbo.Attendance
            WHERE AttendanceDate = ? AND Status = N'Absent'
            """,
            (today,),
        )
        stats["absent_today"] = absent_row["c"] if absent_row else 0

        pending_row = fetch_one(
            "SELECT COUNT(*) AS c FROM dbo.LeaveRequests WHERE Status = N'Pending'"
        )
        stats["pending_leaves"] = pending_row["c"] if pending_row else 0
    elif role == "employee" and eid:
        pending_row = fetch_one(
            """
            SELECT COUNT(*) AS c FROM dbo.LeaveRequests
            WHERE EmployeeID = ? AND Status = N'Pending'
            """,
            (eid,),
        )
        stats["my_pending_leaves"] = pending_row["c"] if pending_row else 0

        month_start = date(today.year, today.month, 1).isoformat()
        att = fetch_one(
            """
            SELECT
                SUM(CASE WHEN Status = N'Present' THEN 1 ELSE 0 END) AS PresentDays,
                SUM(CASE WHEN Status = N'Absent' THEN 1 ELSE 0 END) AS AbsentDays
            FROM dbo.Attendance
            WHERE EmployeeID = ? AND AttendanceDate >= ?
            """,
            (eid, month_start),
        )
        if att:
            stats["my_present_month"] = att.get("PresentDays") or 0
            stats["my_absent_month"] = att.get("AbsentDays") or 0

    recent_employees = []
    recent_leaves = []
    if is_admin_view:
        recent_employees = fetch_all(
            """
            SELECT TOP 5 e.EmployeeID, e.FullName, e.Email, d.Name AS DepartmentName
            FROM dbo.Employees e
            LEFT JOIN dbo.Departments d ON d.DepartmentID = e.DepartmentID
            ORDER BY e.CreatedAt DESC
            """
        )
        recent_leaves = fetch_all(
            """
            SELECT TOP 5 l.LeaveID, l.LeaveType, l.StartDate, l.EndDate, l.Status,
                   e.FullName AS EmployeeName
            FROM dbo.LeaveRequests l
            INNER JOIN dbo.Employees e ON e.EmployeeID = l.EmployeeID
            ORDER BY l.CreatedAt DESC
            """
        )
    elif role == "employee" and eid:
        recent_leaves = fetch_all(
            """
            SELECT TOP 5 LeaveID, LeaveType, StartDate, EndDate, Status, CreatedAt
            FROM dbo.LeaveRequests
            WHERE EmployeeID = ?
            ORDER BY CreatedAt DESC
            """,
            (eid,),
        )

    dept_counts = []
    attendance_series = []
    if is_admin_view:
        dept_counts = fetch_all(
            """
            SELECT d.Name AS DepartmentName, COUNT(e.EmployeeID) AS EmployeeCount
            FROM dbo.Departments d
            LEFT JOIN dbo.Employees e ON e.DepartmentID = d.DepartmentID
            GROUP BY d.DepartmentID, d.Name
            ORDER BY d.Name
            """
        )
        attendance_series = fetch_all(
            """
            SELECT TOP 14 CAST(AttendanceDate AS DATE) AS d,
                   SUM(CASE WHEN Status = N'Present' THEN 1 ELSE 0 END) AS PresentCount,
                   SUM(CASE WHEN Status = N'Absent' THEN 1 ELSE 0 END) AS AbsentCount,
                   SUM(CASE WHEN Status = N'Half-Day' THEN 1 ELSE 0 END) AS HalfCount
            FROM dbo.Attendance
            WHERE AttendanceDate >= DATEADD(DAY, -13, CAST(GETDATE() AS DATE))
            GROUP BY CAST(AttendanceDate AS DATE)
            ORDER BY d
            """
        )
    elif role == "employee" and eid:
        attendance_series = fetch_all(
            """
            SELECT TOP 14 CAST(AttendanceDate AS DATE) AS d,
                   SUM(CASE WHEN Status = N'Present' THEN 1 ELSE 0 END) AS PresentCount,
                   SUM(CASE WHEN Status = N'Absent' THEN 1 ELSE 0 END) AS AbsentCount,
                   SUM(CASE WHEN Status = N'Half-Day' THEN 1 ELSE 0 END) AS HalfCount
            FROM dbo.Attendance
            WHERE EmployeeID = ?
              AND AttendanceDate >= DATEADD(DAY, -13, CAST(GETDATE() AS DATE))
            GROUP BY CAST(AttendanceDate AS DATE)
            ORDER BY d
            """,
            (eid,),
        )

    for r in attendance_series:
        d = r.get("d")
        if d is not None and hasattr(d, "isoformat"):
            r["d"] = d.isoformat()

    return render_template(
        "dashboard.html",
        stats=stats,
        recent_employees=recent_employees,
        recent_leaves=recent_leaves,
        dept_counts=dept_counts,
        attendance_series=attendance_series,
        today=today,
        is_admin_view=is_admin_view,
    )
