"""Read-only connection to the local analytical DB.

Password: read from the Windows Credential Manager (keyring service "wds-research-reader"),
never from files or the repo. Store it once, interactively:
    python connect.py --store
Falls back to a getpass prompt if nothing is stored.
Server/database/user come from WDS_SQL_SERVER, WDS_SQL_DATABASE, WDS_SQL_USER.
"""
import getpass
import os
import sys

import keyring
import pyodbc

SERVICE = "wds-research-reader"


def _q(s):
    return "{" + str(s).replace("}", "}}") + "}"


def connect():
    user = os.environ["WDS_SQL_USER"]
    pwd = keyring.get_password(SERVICE, user) or getpass.getpass("SQL password: ")
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f'SERVER={_q(os.environ["WDS_SQL_SERVER"])};'
        f'DATABASE={_q(os.environ["WDS_SQL_DATABASE"])};'
        f"UID={_q(user)};PWD={_q(pwd)};"
        "Encrypt=yes;TrustServerCertificate=yes;",
        autocommit=True,
        timeout=15,
    )


if __name__ == "__main__":
    if "--store" in sys.argv:
        user = os.environ.get("WDS_SQL_USER", "wds_research_reader")
        keyring.set_password(SERVICE, user, getpass.getpass(f"Password for {user}: "))
        print("Stored in Windows Credential Manager.")
    else:
        c = connect()
        print(c.cursor().execute("SELECT DB_NAME(), USER_NAME()").fetchone())
