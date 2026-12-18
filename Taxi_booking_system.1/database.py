"""database.py - MySQL (Workbench) connection and shared helpers for the RideEasy Tkinter app."""
import os
import sqlite3
import hashlib
import secrets
from datetime import datetime

DB_TYPE = os.environ.get("RIDEEASY_DB", "mysql")          # "mysql" or "sqlite"
SQLITE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rideeasy.db")

# ===== PUT YOUR MYSQL WORKBENCH LOGIN HERE =====
MYSQL = dict(host="localhost", port=3306, user="root", password="NewPassword@123", database="rideeasy")
# ===============================================

if DB_TYPE == "mysql":
    import pymysql
    import pymysql.cursors
    IntegrityError = pymysql.err.IntegrityError
else:
    IntegrityError = sqlite3.IntegrityError

_conn = None


def conn():
    """One shared connection (the GUI is single-threaded)."""
    global _conn
    if DB_TYPE == "mysql":
        if _conn is None:
            _conn = pymysql.connect(**MYSQL, cursorclass=pymysql.cursors.DictCursor, autocommit=True)
        else:
            _conn.ping(reconnect=True)
    elif _conn is None:
        _conn = sqlite3.connect(SQLITE_FILE)
        _conn.row_factory = sqlite3.Row
    return _conn


def _exec(sql, args=()):
    c = conn()
    if DB_TYPE == "mysql":
        cur = c.cursor()
        cur.execute(sql.replace("?", "%s"), args)          # code below uses ? placeholders
        return cur
    cur = c.execute(sql, args)
    c.commit()
    return cur


def q(sql, args=()):
    return [dict(r) for r in _exec(sql, args).fetchall()]


def one(sql, args=()):
    r = _exec(sql, args).fetchone()
    return dict(r) if r else None


def run(sql, args=()):
    return _exec(sql, args)


VEHICLE_COLS = {"vehicle_model": "VARCHAR(80)", "vehicle_plate": "VARCHAR(30)", "vehicle_type": "VARCHAR(30)",
                "vehicle_color": "VARCHAR(30)", "license_no": "VARCHAR(40)"}


def init():
    """Create the database/tables if missing, and add the vehicle columns to older databases."""
    if DB_TYPE == "mysql":
        cfg = {k: v for k, v in MYSQL.items() if k != "database"}
        c = pymysql.connect(**cfg, autocommit=True)
        cur = c.cursor()
        cur.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL['database']}` CHARACTER SET utf8mb4")
        cur.execute(f"USE `{MYSQL['database']}`")
        cur.execute("""CREATE TABLE IF NOT EXISTS users(
            id INT AUTO_INCREMENT PRIMARY KEY, role VARCHAR(20), name VARCHAR(120),
            email VARCHAR(190) UNIQUE, phone VARCHAR(40), address VARCHAR(255), pw VARCHAR(255))""")
        cur.execute("""CREATE TABLE IF NOT EXISTS bookings(
            id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT, pickup VARCHAR(255),
            dropoff VARCHAR(255), date VARCHAR(10), time VARCHAR(5), driver_id INT NULL,
            status VARCHAR(20) DEFAULT 'Pending')""")
        cur.execute("SHOW COLUMNS FROM users")
        have = {r[0] for r in cur.fetchall()}
        for col, typ in VEHICLE_COLS.items():
            if col not in have:
                cur.execute(f"ALTER TABLE users ADD COLUMN {col} {typ} NULL")
        c.close()
    else:
        with sqlite3.connect(SQLITE_FILE) as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, role TEXT, name TEXT,
              email TEXT UNIQUE, phone TEXT, address TEXT, pw TEXT);
            CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, customer_id INT,
              pickup TEXT, dropoff TEXT, date TEXT, time TEXT, driver_id INT,
              status TEXT DEFAULT 'Pending');""")
            have = {r[1] for r in c.execute("PRAGMA table_info(users)")}
            for col in VEHICLE_COLS:
                if col not in have:
                    c.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT")


def vehicle_error(v, driver_id=None):
    """Return an error message if the vehicle details are incomplete or the plate is taken, else ''."""
    for key, label in (("vehicle_model", "vehicle model"), ("vehicle_plate", "number plate"),
                       ("license_no", "driving licence number"), ("vehicle_type", "vehicle type")):
        if not (v.get(key) or "").strip():
            return f"Enter the {label}."
    row = one("SELECT id FROM users WHERE role='driver' AND UPPER(vehicle_plate)=? AND id!=?",
              (v["vehicle_plate"].strip().upper(), driver_id or 0))
    return "That number plate is already registered." if row else ""


# ---- passwords (also accepts hashes made by the Flask version of RideEasy)
def hash_pw(pw):
    salt = secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100000).hex()
    return f"pbkdf2tk${salt}${h}"


def check_pw(stored, pw):
    if stored.startswith("pbkdf2tk$"):
        _, salt, h = stored.split("$")
        return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 100000).hex() == h
    try:
        from werkzeug.security import check_password_hash
        return check_password_hash(stored, pw)
    except ImportError:
        return False


# ---- shared booking helpers
BOOKING_SQL = """SELECT b.*, c.name cname, d.name dname, d.vehicle_model dmodel,
  d.vehicle_plate dplate, d.vehicle_color dcolor FROM bookings b
  JOIN users c ON c.id=b.customer_id LEFT JOIN users d ON d.id=b.driver_id """


def driver_label(b):
    """'Ram (BA 1 KHA 1234)' or 'Not assigned'."""
    if not b.get("dname"):
        return "Not assigned"
    return f"{b['dname']} ({b['dplate']})" if b.get("dplate") else b["dname"]


def trip_id(i):
    return f"T{1000 + i}"


def status(b):
    """Pending / Assigned / Cancelled / Completed."""
    if b["status"] == "Cancelled":
        return "Cancelled"
    if not b["driver_id"]:
        return "Pending"
    when = datetime.strptime(b["date"] + " " + b["time"], "%Y-%m-%d %H:%M")
    return "Completed" if when < datetime.now() else "Assigned"


def rows(sql, args=()):
    out = q(sql, args)
    for b in out:
        b["st"] = status(b)
    return out