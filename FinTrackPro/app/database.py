"""SQLite data-access layer. Contains SQL only - no business rules, no UI."""
from __future__ import annotations
import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List, Optional

from app.config import DB_PATH
from app.seed import seed_database

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL CHECK (kind IN ('income', 'expense')),
    color TEXT NOT NULL DEFAULT '#6366F1'
);
CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    title TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount > 0),
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL UNIQUE REFERENCES categories(id) ON DELETE CASCADE,
    monthly_limit REAL NOT NULL CHECK (monthly_limit > 0)
);
CREATE INDEX IF NOT EXISTS idx_txn_date ON transactions(date);
CREATE INDEX IF NOT EXISTS idx_txn_category ON transactions(category_id);
"""

_TXN_SELECT = """
SELECT t.id, t.date, t.title, t.amount, t.notes,
       c.id AS category_id, c.name AS category, c.kind AS kind, c.color AS color
FROM transactions t JOIN categories c ON c.id = t.category_id
"""


class Database:
    """Thin wrapper around sqlite3 offering the queries the app needs."""

    def __init__(self, path: Path = DB_PATH) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Yield a connection that commits on success and rolls back on error."""
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            log.exception("Database error - transaction rolled back")
            raise
        finally:
            conn.close()

    def initialize(self) -> None:
        """Create tables and seed demo data on first run."""
        with self.connect() as conn:
            conn.executescript(SCHEMA)
            if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
                seed_database(conn)
                log.info("Database created and seeded with demo data at %s", self.path)

    # ---- categories ----
    def get_categories(self, kind: Optional[str] = None) -> List[sqlite3.Row]:
        with self.connect() as conn:
            if kind:
                return conn.execute("SELECT * FROM categories WHERE kind=? ORDER BY name", (kind,)).fetchall()
            return conn.execute("SELECT * FROM categories ORDER BY kind DESC, name").fetchall()

    # ---- transactions ----
    def insert_transaction(self, date: str, title: str, amount: float, category_id: int, notes: str) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO transactions(date, title, amount, category_id, notes) VALUES (?,?,?,?,?)",
                (date, title, amount, category_id, notes))
            return int(cur.lastrowid)

    def update_transaction(self, txn_id: int, date: str, title: str, amount: float,
                           category_id: int, notes: str) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE transactions SET date=?, title=?, amount=?, category_id=?, notes=? WHERE id=?",
                (date, title, amount, category_id, notes, txn_id))

    def delete_transaction(self, txn_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM transactions WHERE id=?", (txn_id,))

    def get_transaction(self, txn_id: int) -> Optional[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(_TXN_SELECT + " WHERE t.id=?", (txn_id,)).fetchone()

    def query_transactions(self, search: str = "", category_id: Optional[int] = None,
                           kind: Optional[str] = None, date_from: Optional[str] = None,
                           date_to: Optional[str] = None, limit: Optional[int] = None) -> List[sqlite3.Row]:
        """Filtered transactions, newest first. All filters are optional and combinable."""
        sql, params = _TXN_SELECT + " WHERE 1=1", []
        if search:
            sql += " AND (t.title LIKE ? OR t.notes LIKE ? OR c.name LIKE ?)"
            params += [f"%{search}%"] * 3
        if category_id:
            sql += " AND c.id = ?"
            params.append(category_id)
        if kind:
            sql += " AND c.kind = ?"
            params.append(kind)
        if date_from:
            sql += " AND t.date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND t.date <= ?"
            params.append(date_to)
        sql += " ORDER BY t.date DESC, t.id DESC"
        if limit:
            sql += " LIMIT ?"
            params.append(limit)
        with self.connect() as conn:
            return conn.execute(sql, params).fetchall()

    # ---- analytics ----
    def month_totals(self, month: str) -> tuple[float, float]:
        """Return (income, expense) totals for a 'YYYY-MM' month."""
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT c.kind, COALESCE(SUM(t.amount),0) AS total FROM transactions t "
                "JOIN categories c ON c.id=t.category_id WHERE substr(t.date,1,7)=? GROUP BY c.kind",
                (month,)).fetchall()
        totals = {r["kind"]: r["total"] for r in rows}
        return totals.get("income", 0.0), totals.get("expense", 0.0)

    def spend_by_category(self, month: str) -> List[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                "SELECT c.id, c.name, c.color, SUM(t.amount) AS total FROM transactions t "
                "JOIN categories c ON c.id=t.category_id "
                "WHERE c.kind='expense' AND substr(t.date,1,7)=? GROUP BY c.id ORDER BY total DESC",
                (month,)).fetchall()

    # ---- budgets ----
    def upsert_budget(self, category_id: int, limit: float) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO budgets(category_id, monthly_limit) VALUES (?,?) "
                "ON CONFLICT(category_id) DO UPDATE SET monthly_limit=excluded.monthly_limit",
                (category_id, limit))

    def delete_budget(self, budget_id: int) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM budgets WHERE id=?", (budget_id,))

    def budget_rows(self, month: str) -> List[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                "SELECT b.id, b.category_id, c.name, c.color, b.monthly_limit, "
                "COALESCE((SELECT SUM(t.amount) FROM transactions t WHERE t.category_id=b.category_id "
                "AND substr(t.date,1,7)=?),0) AS spent "
                "FROM budgets b JOIN categories c ON c.id=b.category_id ORDER BY c.name",
                (month,)).fetchall()
