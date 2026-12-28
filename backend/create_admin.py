"""Create the first admin account (run once on your own machine).

    python -m backend.create_admin admin@polisense.pk
It asks for the password, so it is never stored in the repo or in your shell history.
"""
import getpass
import os
import sqlite3
import sys

from backend.auth import create_admin, init_auth_table

if __name__ == "__main__":
    email = sys.argv[1] if len(sys.argv) > 1 else input("Admin email: ")
    password = getpass.getpass("Password: ")
    conn = sqlite3.connect(os.environ.get("POLISENSE_DB", "polisense.sqlite3"))
    init_auth_table(conn)
    create_admin(conn, email, password)
    print("Admin created.")
