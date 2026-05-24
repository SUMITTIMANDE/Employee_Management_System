import pyodbc
from flask import g

from config import Config


def get_connection():
    if "db_conn" not in g:
        conn = pyodbc.connect(Config.odbc_connection_string())
        conn.autocommit = True
        g.db_conn = conn
    return g.db_conn


def close_db(_e=None):
    conn = g.pop("db_conn", None)
    if conn is not None:
        conn.close()


def init_app(app):
    app.teardown_appcontext(close_db)


def fetch_all(sql, params=()):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, params)
    columns = [c[0] for c in cur.description] if cur.description else []
    rows = cur.fetchall()
    cur.close()
    return [dict(zip(columns, row)) for row in rows]


def fetch_one(sql, params=()):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, params)
    if not cur.description:
        cur.close()
        return None
    columns = [c[0] for c in cur.description]
    row = cur.fetchone()
    cur.close()
    return dict(zip(columns, row)) if row else None


def execute(sql, params=(), commit=True):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, params)
    if commit:
        conn.commit()
    cur.close()
