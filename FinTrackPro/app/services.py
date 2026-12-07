"""Business logic: validation, aggregation and export. No Tk, no raw SQL."""
from __future__ import annotations
import csv
import logging
import math
import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Sequence

from app.database import Database
from app.utils import last_months, month_key, month_range

log = logging.getLogger(__name__)


class ValidationError(ValueError):
    """Raised when user input fails validation; the message is shown to the user."""


class FinanceService:
    """Facade used by the UI layer."""

    PERIODS = ("All time", "This month", "Last 30 days", "This year")

    def __init__(self, db: Database) -> None:
        self.db = db

    # ---- validation helpers ----
    @staticmethod
    def parse_amount(text: Any, field: str = "Amount") -> float:
        cleaned = re.sub(r"[₹,\s]", "", str(text))
        if not cleaned:
            raise ValidationError(f"{field} is required.")
        try:
            value = float(cleaned)
        except ValueError:
            raise ValidationError(f"{field} must be a number.") from None
        if not math.isfinite(value) or value <= 0:
            raise ValidationError(f"{field} must be greater than zero.")
        if value > 1_000_000_000:
            raise ValidationError(f"{field} is unrealistically large.")
        return round(value, 2)

    @staticmethod
    def parse_date(text: str) -> str:
        try:
            parsed = datetime.strptime(text.strip(), "%Y-%m-%d").date()
        except ValueError:
            raise ValidationError("Date must be a valid date in YYYY-MM-DD format.") from None
        if parsed > date.today():
            raise ValidationError("Date cannot be in the future.")
        return parsed.isoformat()

    # ---- categories / transactions ----
    def categories(self, kind: Optional[str] = None):
        return self.db.get_categories(kind)

    def save_transaction(self, txn_id: Optional[int], category_id: Optional[int], title: str,
                         amount_text: str, date_text: str, notes: str = "") -> int:
        """Validate and insert (txn_id None) or update a transaction."""
        title = title.strip()
        if not category_id:
            raise ValidationError("Please choose a category.")
        if not title:
            raise ValidationError("Title is required.")
        if len(title) > 80:
            raise ValidationError("Title must be 80 characters or fewer.")
        amount = self.parse_amount(amount_text)
        iso_date = self.parse_date(date_text)
        notes = notes.strip()[:200]
        if txn_id is None:
            new_id = self.db.insert_transaction(iso_date, title, amount, category_id, notes)
            log.info("Added transaction %s (%s %.2f)", new_id, title, amount)
            return new_id
        self.db.update_transaction(txn_id, iso_date, title, amount, category_id, notes)
        log.info("Updated transaction %s", txn_id)
        return txn_id

    def delete_transaction(self, txn_id: int) -> None:
        self.db.delete_transaction(txn_id)
        log.info("Deleted transaction %s", txn_id)

    def get_transaction(self, txn_id: int):
        return self.db.get_transaction(txn_id)

    @staticmethod
    def period_range(period: str) -> tuple[Optional[str], Optional[str]]:
        today = date.today()
        if period == "This month":
            return today.replace(day=1).isoformat(), today.isoformat()
        if period == "Last 30 days":
            return (today - timedelta(days=30)).isoformat(), today.isoformat()
        if period == "This year":
            return today.replace(month=1, day=1).isoformat(), today.isoformat()
        return None, None

    def search(self, search: str = "", category_id: Optional[int] = None, kind: Optional[str] = None,
               date_from: Optional[str] = None, date_to: Optional[str] = None, limit: Optional[int] = None):
        return self.db.query_transactions(search.strip(), category_id, kind, date_from, date_to, limit)

    # ---- budgets ----
    def save_budget(self, category_id: Optional[int], limit_text: str) -> None:
        if not category_id:
            raise ValidationError("Please choose a category.")
        self.db.upsert_budget(category_id, self.parse_amount(limit_text, "Monthly limit"))
        log.info("Saved budget for category %s", category_id)

    def delete_budget(self, budget_id: int) -> None:
        self.db.delete_budget(budget_id)

    def budget_status(self, month: Optional[str] = None) -> List[Dict[str, Any]]:
        """Budgets with spent amount, percentage used and a status of ok/warning/over."""
        month = month or month_key(date.today())
        result = []
        for r in self.db.budget_rows(month):
            pct = r["spent"] / r["monthly_limit"] * 100
            status = "over" if pct >= 100 else "warning" if pct >= 75 else "ok"
            result.append({**dict(r), "pct": pct, "status": status,
                           "remaining": r["monthly_limit"] - r["spent"]})
        return result

    # ---- analytics ----
    def dashboard(self) -> Dict[str, Any]:
        month = month_key(date.today())
        income, expense = self.db.month_totals(month)
        series = [(m, *self.db.month_totals(m)) for m in last_months(6)]
        return {
            "month": month, "income": income, "expense": expense, "balance": income - expense,
            "savings_rate": ((income - expense) / income * 100) if income else 0.0,
            "series": series, "breakdown": self.db.spend_by_category(month),
            "recent": self.db.query_transactions(limit=8),
            "alerts": [b for b in self.budget_status(month) if b["status"] != "ok"],
        }

    def month_report(self, month: str) -> Dict[str, Any]:
        income, expense = self.db.month_totals(month)
        breakdown = [{"name": r["name"], "color": r["color"], "total": r["total"],
                      "pct": (r["total"] / expense * 100) if expense else 0.0}
                     for r in self.db.spend_by_category(month)]
        return {"income": income, "expense": expense, "balance": income - expense, "breakdown": breakdown}

    def month_transactions(self, month: str):
        start, end = month_range(month)
        return self.db.query_transactions(date_from=start, date_to=end)

    # ---- export ----
    @staticmethod
    def export_transactions_csv(rows: Sequence, path: str) -> int:
        """Write transactions to a CSV file (Excel-friendly UTF-8). Returns row count."""
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh)
            writer.writerow(["Date", "Title", "Category", "Type", "Amount", "Notes"])
            for r in rows:
                writer.writerow([r["date"], r["title"], r["category"], r["kind"].title(),
                                 f'{r["amount"]:.2f}', r["notes"] or ""])
        log.info("Exported %d rows to %s", len(rows), path)
        return len(rows)
