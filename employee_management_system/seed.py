"""
One-time database seed: creates default Super Admin if not present.
Run from project root after installing requirements and applying schema.sql:

    pip install -r requirements.txt
    python seed.py

Default credentials (change immediately after first login):
    Username: superadmin
    Password: ChangeMe123!
"""
import os
import sys

import pyodbc
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()

BASE = os.path.dirname(os.path.abspath(__file__))
if BASE not in sys.path:
    sys.path.insert(0, BASE)

from config import Config  # noqa: E402


def main():
    conn_str = Config.odbc_connection_string()
    pwd = generate_password_hash(os.environ.get("SEED_SUPERADMIN_PASSWORD", "ChangeMe123!"))
    username = os.environ.get("SEED_SUPERADMIN_USERNAME", "superadmin")
    email = os.environ.get("SEED_SUPERADMIN_EMAIL", "superadmin@example.com")

    conn = pyodbc.connect(conn_str)
    cur = conn.cursor()
    cur.execute("SELECT UserID FROM dbo.Users WHERE Username = ?", (username,))
    if cur.fetchone():
        print(f"User '{username}' already exists. Nothing to do.")
        cur.close()
        conn.close()
        return

    # cur.execute(
    #     """
    #     INSERT INTO dbo.Users (Username, Email, PasswordHash, Role)
    #     VALUES (?, ?, ?, N'super_admin')
    #     """,
    #     (username, email, pwd),
    # )

    # cur.execute("SELECT CAST(SCOPE_IDENTITY() AS INT);")
    # uid = cur.fetchone()[0]
    cur.execute(
    """
    INSERT INTO dbo.Users (Username, Email, PasswordHash, Role)
    OUTPUT INSERTED.UserID
    VALUES (?, ?, ?, N'super_admin')
    """,
    (username, email, pwd),
)
    uid = cur.fetchone()[0]
    cur.execute(
        """
        INSERT INTO dbo.Admins (UserID, FullName, AdminRole)
        VALUES (?, N'System Super Admin', N'super_admin')
        """,
        (uid,),
    )
    conn.commit()
    cur.close()
    conn.close()
    print("Super Admin created.")
    print(f"  Username: {username}")
    print("  Password: (value from SEED_SUPERADMIN_PASSWORD or default ChangeMe123!)")


if __name__ == "__main__":
    main()
