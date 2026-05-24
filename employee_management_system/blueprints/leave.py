from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from utils.auth_helpers import login_required, roles_required
from utils.db import execute, fetch_all, fetch_one

bp = Blueprint("leave", __name__, url_prefix="/leave")


@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    role = session.get("role")
    eid = session.get("employee_id")

    if request.method == "POST":
        if role != "employee" or not eid:
            flash("Only employees can apply for leave here.", "danger")
            return redirect(url_for("leave.index"))

        leave_type = request.form.get("leave_type") or ""
        start_date = request.form.get("start_date") or ""
        end_date = request.form.get("end_date") or ""
        reason = (request.form.get("reason") or "").strip()

        if leave_type not in ("Sick Leave", "Casual Leave", "Paid Leave"):
            flash("Invalid leave type.", "danger")
            return redirect(url_for("leave.index"))
        if not start_date or not end_date:
            flash("Start and end dates are required.", "danger")
            return redirect(url_for("leave.index"))
        if not reason:
            flash("Please enter a reason for your leave request.", "danger")
            return redirect(url_for("leave.index"))
        if date.fromisoformat(start_date) > date.fromisoformat(end_date):
            flash("Start date cannot be after end date.", "danger")
            return redirect(url_for("leave.index"))

        execute(
            """
            INSERT INTO dbo.LeaveRequests (EmployeeID, LeaveType, StartDate, EndDate, Reason, Status)
            VALUES (?, ?, ?, ?, ?, N'Pending')
            """,
            (eid, leave_type, start_date, end_date, reason),
        )
        flash("Leave request submitted. Admins will review it.", "success")
        return redirect(url_for("leave.index"))

    if role in ("super_admin", "admin"):
        leaves = fetch_all(
            """
            SELECT l.*, e.FullName, e.EmployeeCode
            FROM dbo.LeaveRequests l
            INNER JOIN dbo.Employees e ON e.EmployeeID = l.EmployeeID
            ORDER BY
                CASE WHEN l.Status = N'Pending' THEN 0 ELSE 1 END,
                l.CreatedAt DESC
            """
        )
    elif eid:
        leaves = fetch_all(
            """
            SELECT l.*, e.FullName, e.EmployeeCode
            FROM dbo.LeaveRequests l
            INNER JOIN dbo.Employees e ON e.EmployeeID = l.EmployeeID
            WHERE l.EmployeeID = ?
            ORDER BY l.CreatedAt DESC
            """,
            (eid,),
        )
    else:
        leaves = []
        flash(
            "No employee profile is linked to your account. Ask an admin to set up portal login.",
            "warning",
        )

    return render_template("leave.html", leaves=leaves, role=role)


@bp.route("/<int:leave_id>/action", methods=["POST"])
@login_required
@roles_required("super_admin", "admin")
def action(leave_id):
    act = request.form.get("action")
    if act not in ("approve", "reject"):
        flash("Invalid action.", "danger")
        return redirect(url_for("leave.index"))

    row = fetch_one(
        "SELECT LeaveID, Status FROM dbo.LeaveRequests WHERE LeaveID = ?",
        (leave_id,),
    )
    if not row:
        flash("Leave request not found.", "danger")
        return redirect(url_for("leave.index"))
    if row["Status"] != "Pending":
        flash("This request was already processed.", "warning")
        return redirect(url_for("leave.index"))

    uid = session.get("user_id")
    if act == "approve":
        execute(
            """
            UPDATE dbo.LeaveRequests
            SET Status = N'Approved', AdminDeclineReason = NULL,
                ProcessedByUserID = ?, ProcessedAt = SYSDATETIME()
            WHERE LeaveID = ?
            """,
            (uid, leave_id),
        )
        flash("Leave approved.", "success")
    else:
        decline_reason = (request.form.get("decline_reason") or "").strip()
        if not decline_reason:
            flash("Decline reason is required when rejecting leave.", "danger")
            return redirect(url_for("leave.index"))
        execute(
            """
            UPDATE dbo.LeaveRequests
            SET Status = N'Rejected', AdminDeclineReason = ?,
                ProcessedByUserID = ?, ProcessedAt = SYSDATETIME()
            WHERE LeaveID = ?
            """,
            (decline_reason, uid, leave_id),
        )
        flash("Leave declined.", "info")

    return redirect(url_for("leave.index"))
