# FinTrack Pro - Personal Finance & Budget Analytics Studio

## Run on Windows (PowerShell / CMD)
```
cd FinTrackPro
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```
Run tests: `python -m unittest discover -s tests -v`
(Tkinter ships with the python.org Windows installer; tick "tcl/tk and IDLE" if you customise the install.)

## Problem statement
People track money in scattered notes and spreadsheets and only discover overspending after the month ends.
FinTrack Pro records income/expenses, enforces per-category budgets with live alerts, and visualises trends.

## Architecture (3 layers, UI never touches SQL)
```
main.py                  entry point, logging, DPI awareness
app/config.py            paths, theme, constants
app/utils.py             money/date helpers
app/seed.py              demo data (6 months, 12 categories, 6 budgets)
app/database.py          DATA layer  - SQLite queries, schema, transactions/rollback
app/services.py          LOGIC layer - validation, budget status, analytics, CSV export
app/ui/widgets.py        HoverButton, StatCard, SortableTable, chart_card, toast
app/ui/dialogs.py        Transaction / Budget modal forms
app/ui/dashboard.py transactions.py budgets.py reports.py   screens
app/ui/main_window.py    header, sidebar, footer, page switching
tests/test_core.py       unit tests (DB + services)
```

## Database schema
- categories(id PK, name UNIQUE, kind CHECK income|expense, color)
- transactions(id PK, date TEXT ISO, title, amount REAL CHECK >0, category_id FK->categories RESTRICT, notes, created_at)
- budgets(id PK, category_id UNIQUE FK->categories CASCADE, monthly_limit REAL CHECK >0)
- Indexes on transactions(date) and transactions(category_id)

## Features
Dashboard KPI cards, 6-month income-vs-expense chart, spending donut, recent activity, budget alerts;
transactions CRUD with live search + type/category/period filters, sortable columns, CSV export;
budgets with colour-coded progress (green <75%, amber 75-100%, red >=100%);
monthly reports with chart and CSV export; validation, confirmations, toasts, logging (data/app.log), auto DB creation + demo data.

## Manual test checklist
1. First launch shows populated dashboard (DB auto-created in data/fintrack.db).
2. Click each sidebar item - every screen loads.
3. Transactions: type "zomato" -> list filters live; set Type=Income, Period=This year -> narrows; Reset restores.
4. Click a column header twice -> sorts ascending then descending.
5. Add: amount "abc" -> error dialog; amount "500" -> row appears + green toast.
6. Select row -> Edit (or double-click) -> change title -> saved. Delete -> confirm -> removed.
7. Date "2999-01-01" or "31-12-2025" -> rejected.
8. Budgets: Add/Update "Dining" 1000 -> bar turns red. Edit/Remove work.
9. Export CSV -> open in Excel; rows match the filtered table.
10. Reports: change month -> cards/table/chart update.

## Python concepts demonstrated
Type hints, dataclass-free layered design, context managers (`@contextmanager` DB connection), custom exceptions,
list/dict comprehensions, closures & lambdas for callbacks, inheritance (Page, ModalDialog, HoverButton),
f-strings, `pathlib`, `csv`, `logging`, `unittest`, parameterised SQL, UPSERT, Tkinter variable tracing, Matplotlib embedding.

## Future enhancements
Recurring transactions, multi-currency, PDF reports, CSV import, user accounts/PIN lock, forecasting with linear regression, dark mode, packaging with PyInstaller.

## Interview Q&A
**Why separate database/services/UI?** Testability and replaceability - tests run without a GUI; SQLite could become PostgreSQL by changing one file.
**How do you prevent SQL injection?** All queries use `?` parameter binding; only whitelisted SQL fragments are concatenated.
**How is data integrity ensured?** CHECK constraints, foreign keys (PRAGMA foreign_keys=ON), service-level validation, rollback on exceptions.
**Why store dates as ISO text?** Lexicographic order equals chronological order, so range queries and `substr(date,1,7)` month grouping are simple and indexed.
**How does live search work?** `StringVar.trace_add` triggers `refresh()` which re-queries with a LIKE filter.
**How would you scale it?** Pagination/LIMIT, background threads for heavy exports, move to a server DB, add caching of aggregates.
**Why float for money?** Acceptable for a demo with 2-dp rounding; production would use integer paise or `Decimal`.
