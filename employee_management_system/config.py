import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-change-me-in-production"
    UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

    MSSQL_SERVER = os.environ.get("MSSQL_SERVER", "localhost")
    MSSQL_DATABASE = os.environ.get("MSSQL_DATABASE", "EmployeeManagementDB")
    MSSQL_USER = os.environ.get("MSSQL_USER", "sa")
    MSSQL_PASSWORD = os.environ.get("MSSQL_PASSWORD", "")
    MSSQL_DRIVER = os.environ.get("MSSQL_DRIVER", "ODBC Driver 17 for SQL Server")

    # @classmethod
    # def odbc_connection_string(cls):
    #     """Build pyodbc connection string for SQL Server."""
    #     return (
    #         f"DRIVER={{{cls.MSSQL_DRIVER}}};"
    #         f"SERVER={cls.MSSQL_SERVER};"
    #         f"DATABASE={cls.MSSQL_DATABASE};"
    #         f"UID={cls.MSSQL_USER};"
    #         f"PWD={cls.MSSQL_PASSWORD};"
    #         "TrustServerCertificate=yes;"
    #     )

    @classmethod
    def odbc_connection_string(cls):
        return (
            f"DRIVER={{{cls.MSSQL_DRIVER}}};"
            f"SERVER={cls.MSSQL_SERVER};"
            f"DATABASE={cls.MSSQL_DATABASE};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
    )
