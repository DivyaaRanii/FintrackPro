"""Demo data so the application looks populated on first launch."""
from __future__ import annotations
import random
import sqlite3
from datetime import date

from app.utils import last_months, month_key

CATEGORIES = [
    ("Salary", "income", "#10B981"), ("Freelance", "income", "#14B8A6"),
    ("Investments", "income", "#22C55E"), ("Rent", "expense", "#EF4444"),
    ("Groceries", "expense", "#F59E0B"), ("Dining", "expense", "#F97316"),
    ("Transport", "expense", "#3B82F6"), ("Utilities", "expense", "#8B5CF6"),
    ("Shopping", "expense", "#EC4899"), ("Entertainment", "expense", "#06B6D4"),
    ("Health", "expense", "#84CC16"), ("Education", "expense", "#6366F1"),
]
BUDGETS = {"Groceries": 9000, "Dining": 5000, "Transport": 4000,
           "Shopping": 6000, "Entertainment": 3000, "Utilities": 4500}
# (category, sample titles, (min, max) amount, transactions per month)
EXPENSE_PLAN = [
    ("Groceries", ["BigBasket order", "Local market", "Reliance Fresh", "Blinkit"], (700, 2600), 4),
    ("Dining", ["Zomato", "Cafe Coffee Day", "Dinner out", "Swiggy"], (250, 1500), 3),
    ("Transport", ["Metro recharge", "Uber ride", "Fuel", "Auto rickshaw"], (80, 1200), 4),
    ("Shopping", ["Amazon", "Myntra", "Electronics", "Home decor"], (500, 4000), 2),
    ("Entertainment", ["Netflix", "Movie tickets", "Spotify", "Concert"], (200, 1200), 2),
    ("Health", ["Pharmacy", "Doctor consult", "Gym membership"], (300, 2500), 1),
]


def seed_database(conn: sqlite3.Connection) -> None:
    """Insert categories, six months of transactions and budgets."""
    rng, today = random.Random(42), date.today()
    conn.executemany("INSERT INTO categories(name, kind, color) VALUES (?, ?, ?)", CATEGORIES)
    ids = {r["name"]: r["id"] for r in conn.execute("SELECT id, name FROM categories")}
    rows = []

    def add(month: str, day: int, title: str, amount: float, cat: str, notes: str = "") -> None:
        last_day = today.day if month == month_key(today) else 28
        d = date(int(month[:4]), int(month[5:]), max(1, min(day, last_day)))
        rows.append((d.isoformat(), title, round(amount, 2), ids[cat], notes))

    for m in last_months(6):
        add(m, 1, "Monthly salary", 85000, "Salary", "Net pay")
        add(m, 3, "House rent", 22000, "Rent")
        add(m, 8, "Electricity & internet", rng.uniform(2200, 3800), "Utilities")
        if rng.random() < 0.6:
            add(m, rng.randint(10, 25), "Freelance project", rng.uniform(8000, 20000), "Freelance")
        if rng.random() < 0.5:
            add(m, 15, "Mutual fund dividend", rng.uniform(1500, 4000), "Investments")
        if rng.random() < 0.4:
            add(m, rng.randint(5, 20), "Online course", rng.uniform(1500, 5000), "Education")
        for cat, titles, (lo, hi), count in EXPENSE_PLAN:
            for _ in range(count):
                add(m, rng.randint(2, 28), rng.choice(titles), rng.uniform(lo, hi), cat)

    conn.executemany(
        "INSERT INTO transactions(date, title, amount, category_id, notes) VALUES (?, ?, ?, ?, ?)", rows)
    conn.executemany("INSERT INTO budgets(category_id, monthly_limit) VALUES (?, ?)",
                     [(ids[name], limit) for name, limit in BUDGETS.items()])
