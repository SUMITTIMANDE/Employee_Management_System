# # Employee Management System (EMS)

A responsive **Flask + Microsoft SQL Server** web application with **Bootstrap 5**, session-based login, **Werkzeug** password hashing, and **role-based access** (Super Admin, Admin, Employee). Includes dashboards with **Chart.js**, employee CRUD, admin management (Super Admin only), attendance, leave workflows, and profile updates.

## Tech stack

| Layer | Technology |
|--------|-------------|
| Backend | Python 3, Flask 3, pyodbc |
| Database | Microsoft SQL Server |
| Frontend | HTML5, CSS3, JavaScript, Bootstrap 5, Chart.js |
| Auth | Flask sessions, Werkzeug password hashes |

## Project layout

```
employee_management_system/
├── app.py                 # Application entry & factory
├── config.py              # Settings (SQL Server, uploads, secret)
├── seed.py                # Creates default Super Admin user
├── requirements.txt
├── blueprints/            # Route modules (auth, dashboard, CRUD, …)
├── utils/                 # DB helpers, auth decorators
├── templates/             # Jinja2 + Bootstrap UI
├── static/
│   ├── css/style.css
│   └── uploads/           # Profile images (created at runtime)
└── database/schema.sql    # Tables, FKs, seed departments
```

## Setup

### 1. Prerequisites

- Python 3.10+
- SQL Server instance and [ODBC Driver 17 or 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server)
- A database (script creates `EmployeeManagementDB` if missing)

### 2. Database

Run `database/schema.sql` in SQL Server Management Studio (or `sqlcmd`) against your server.

### 3. Configuration

Copy `.env.example` to `.env` and set server, database, credentials, and a strong `SECRET_KEY`.

### 4. Python environment

```bash
cd employee_management_system
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python seed.py
```

### 5. Run

```bash
flask --app app run --debug
```

Or: `python app.py`

Open http://127.0.0.1:5000 — choose **Admin sign in** or **Employee sign in**.

Default Super Admin (from `seed.py`): username `superadmin`, password `ChangeMe123!` — use the **Admin portal** at `/login/admin`.

## Sign-in

| URL | Purpose |
|-----|---------|
| `/login` | Choose Admin or Employee portal |
| `/login/admin` | Super Admin & Admin only |
| `/login/employee` | Employees only |

Passwords are set by Super Admin (for admins) or by an admin when creating an employee portal login. Forgot-password pages direct users to contact an administrator.

## Roles & permissions

| Capability | Super Admin | Admin | Employee |
|------------|-------------|-------|----------|
| Dashboard & analytics | Yes | Yes | Own stats & leave only |
| View all employees | Yes | Yes | **No** (own record only) |
| Employee CRUD | Yes | Yes | No |
| Admin CRUD | Yes | No | No |
| Mark attendance | Yes | Yes | No |
| View attendance | All | All | Own |
| Approve/reject leave | Yes | Yes | No |
| Apply leave | No | No | Yes |
| Profile / password | Yes | Yes | Yes |

## Security notes

- Change default passwords and `SECRET_KEY` before any production use.
- Run behind HTTPS in production; tune cookie flags as needed.
- `TrustServerCertificate=yes` in the ODBC string is convenient for local dev; tighten for production.

## Optional extensions

The specification also suggested exports, email, activity logs, REST APIs, JWT, or dark mode—these can be added incrementally without changing the core schema described above.
