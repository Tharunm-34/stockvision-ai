"""SQLite persistence layer with proper connection closing and WAL mode."""

from contextlib import contextmanager
import hashlib
import re
import secrets
import sqlite3
import pandas as pd

from core.config import DB_PATH

_USERNAME_RE = re.compile(r"^[a-z0-9._-]{3,32}$")
_ALLOWED_USER_TABLES = {"holdings", "watchlist", "alerts"}


@contextmanager
def db_connection():
    """Yield a SQLite connection that commits on success and always closes."""
    con = sqlite3.connect(DB_PATH, timeout=15, check_same_thread=False)
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA foreign_keys=ON")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init_db() -> None:
    """Create database tables if they do not already exist."""
    with db_connection() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'user',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS holdings(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                quantity REAL NOT NULL,
                avg_price REAL NOT NULL,
                UNIQUE(user_id, symbol)
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS watchlist(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                UNIQUE(user_id, symbol)
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                direction TEXT NOT NULL,
                target REAL NOT NULL,
                active INTEGER DEFAULT 1
            )
            """
        )
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS activity(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def hash_password(password: str, salt: str) -> str:
    """Hash a password with PBKDF2-HMAC-SHA256."""
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        200_000,
    ).hex()


def register_user(username: str, password: str) -> tuple[bool, str]:
    """Create a new user account. First account receives admin role."""
    clean_user = username.strip().lower()
    if not _USERNAME_RE.match(clean_user):
        return False, "Username must be 3–32 characters using letters, numbers, '.', '_' or '-'."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."

    salt = secrets.token_hex(16)
    hashed = hash_password(password, salt)
    try:
        with db_connection() as con:
            count = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            role = "admin" if count == 0 else "user"
            con.execute(
                "INSERT INTO users(username, salt, password_hash, role) VALUES(?,?,?,?)",
                (clean_user, salt, hashed, role),
            )
        return True, f"Account '{clean_user}' created ({role}). You can now log in."
    except sqlite3.IntegrityError:
        return False, "That username already exists."


def authenticate(username: str, password: str) -> dict | None:
    """Validate credentials and return user dict or None."""
    clean_user = username.strip().lower()
    if not clean_user or not password:
        return None
    with db_connection() as con:
        row = con.execute(
            "SELECT id, username, salt, password_hash, role FROM users WHERE username=?",
            (clean_user,),
        ).fetchone()
    if not row:
        return None
    if secrets.compare_digest(hash_password(password, row[2]), row[3]):
        return {"id": row[0], "username": row[1], "role": row[4]}
    return None


def log_activity(user_id: int, action: str) -> None:
    """Record a user action in the activity log."""
    with db_connection() as con:
        con.execute("INSERT INTO activity(user_id, action) VALUES(?,?)", (int(user_id), action))


def read_user_table(table: str, user_id: int) -> pd.DataFrame:
    """Read a user-scoped table safely."""
    if table not in _ALLOWED_USER_TABLES:
        raise ValueError(f"Invalid table: {table}")
    with db_connection() as con:
        return pd.read_sql_query(f"SELECT * FROM {table} WHERE user_id=?", con, params=(int(user_id),))


def save_holding(user_id: int, symbol: str, quantity: float, price: float) -> None:
    """Insert or update a holding for a user."""
    with db_connection() as con:
        con.execute(
            """
            INSERT INTO holdings(user_id, symbol, quantity, avg_price)
            VALUES(?,?,?,?)
            ON CONFLICT(user_id, symbol)
            DO UPDATE SET quantity=excluded.quantity, avg_price=excluded.avg_price
            """,
            (int(user_id), symbol.upper().strip(), float(quantity), float(price)),
        )


def delete_holding(user_id: int, row_id: int) -> None:
    """Delete a user's holding by id."""
    with db_connection() as con:
        con.execute("DELETE FROM holdings WHERE id=? AND user_id=?", (int(row_id), int(user_id)))


def add_watchlist(user_id: int, symbol: str) -> None:
    """Add a stock symbol to the user's watchlist."""
    with db_connection() as con:
        con.execute(
            "INSERT OR IGNORE INTO watchlist(user_id, symbol) VALUES(?,?)",
            (int(user_id), symbol.upper().strip()),
        )


def remove_watchlist(user_id: int, row_id: int) -> None:
    """Remove a stock from the user's watchlist."""
    with db_connection() as con:
        con.execute("DELETE FROM watchlist WHERE id=? AND user_id=?", (int(row_id), int(user_id)))


def add_alert(user_id: int, symbol: str, direction: str, target: float) -> None:
    """Create a price alert."""
    with db_connection() as con:
        con.execute(
            "INSERT INTO alerts(user_id, symbol, direction, target) VALUES(?,?,?,?)",
            (int(user_id), symbol.upper().strip(), direction, float(target)),
        )


def toggle_alert(user_id: int, row_id: int, active: bool) -> None:
    """Enable or disable a price alert."""
    with db_connection() as con:
        con.execute(
            "UPDATE alerts SET active=? WHERE id=? AND user_id=?",
            (1 if active else 0, int(row_id), int(user_id)),
        )


def delete_alert(user_id: int, row_id: int) -> None:
    """Delete a price alert."""
    with db_connection() as con:
        con.execute("DELETE FROM alerts WHERE id=? AND user_id=?", (int(row_id), int(user_id)))


def get_admin_snapshot() -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Return (users_df, recent_activity_df, total_activity_count)."""
    with db_connection() as con:
        users = pd.read_sql_query(
            "SELECT id, username, role, created_at FROM users ORDER BY id",
            con,
        )
        total_activity = con.execute("SELECT COUNT(*) FROM activity").fetchone()[0]
        activity = pd.read_sql_query(
            """
            SELECT a.id, u.username, a.action, a.created_at
            FROM activity a
            LEFT JOIN users u ON u.id = a.user_id
            ORDER BY a.id DESC
            LIMIT 100
            """,
            con,
        )
    return users, activity, int(total_activity)
