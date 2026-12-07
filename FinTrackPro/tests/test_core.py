"""Automated tests for the database and service layers (no GUI needed)."""
import csv
import tempfile
import unittest
from pathlib import Path

from app.database import Database
from app.services import FinanceService, ValidationError


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.svc = FinanceService(Database(Path(self.tmp.name) / "t.db"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_seed_and_tables(self):
        self.assertGreater(len(self.svc.search()), 100)
        self.assertEqual(len(self.svc.categories("income")), 3)
        self.assertEqual(len(self.svc.budget_status()), 6)

    def test_crud(self):
        cat = self.svc.categories("expense")[0]["id"]
        tid = self.svc.save_transaction(None, cat, "Test item", "₹1,234.50", "2025-01-15", "n")
        self.assertEqual(self.svc.get_transaction(tid)["amount"], 1234.5)
        self.svc.save_transaction(tid, cat, "Renamed", "99", "2025-01-16")
        self.assertEqual(self.svc.get_transaction(tid)["title"], "Renamed")
        self.svc.delete_transaction(tid)
        self.assertIsNone(self.svc.get_transaction(tid))

    def test_validation(self):
        cat = self.svc.categories("expense")[0]["id"]
        for args in [(cat, "", "10", "2025-01-01"), (cat, "x", "abc", "2025-01-01"),
                     (cat, "x", "-5", "2025-01-01"), (cat, "x", "10", "2025-13-45"),
                     (cat, "x", "10", "2999-01-01"), (None, "x", "10", "2025-01-01")]:
            with self.assertRaises(ValidationError):
                self.svc.save_transaction(None, *args)

    def test_search_filter(self):
        self.assertTrue(all("zomato" in r["title"].lower() or "zomato" in (r["notes"] or "").lower()
                            or "zomato" in r["category"].lower() for r in self.svc.search("zomato")))
        self.assertTrue(all(r["kind"] == "income" for r in self.svc.search(kind="income")))

    def test_budget_and_dashboard(self):
        cat = self.svc.categories("expense")[0]["id"]
        self.svc.save_budget(cat, "1000")
        with self.assertRaises(ValidationError):
            self.svc.save_budget(cat, "0")
        data = self.svc.dashboard()
        self.assertEqual(len(data["series"]), 6)
        self.assertAlmostEqual(data["balance"], data["income"] - data["expense"])

    def test_export(self):
        rows = self.svc.search(limit=5)
        path = Path(self.tmp.name) / "o.csv"
        self.assertEqual(self.svc.export_transactions_csv(rows, str(path)), 5)
        with open(path, encoding="utf-8-sig") as fh:
            self.assertEqual(len(list(csv.reader(fh))), 6)


if __name__ == "__main__":
    unittest.main()
