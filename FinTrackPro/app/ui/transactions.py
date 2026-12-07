"""Transactions screen: live search, filters, sortable table, CRUD and CSV export."""
from __future__ import annotations
import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk

from app.config import COLORS, EXPORT_DIR, FONT
from app.ui.dialogs import TransactionDialog
from app.ui.widgets import HoverButton, Page, SortableTable
from app.utils import format_money


class TransactionsPage(Page):
    title = "Transactions"

    def __init__(self, master, service, app) -> None:
        super().__init__(master, service, app)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        self.search_var = tk.StringVar()
        self.kind_var = tk.StringVar(value="All")
        self.cat_var = tk.StringVar(value="All")
        self.period_var = tk.StringVar(value="All time")
        self.cat_ids = {"All": None, **{c["name"]: c["id"] for c in service.categories()}}
        self._rows = []

        bar = tk.Frame(self, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
        bar.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 8))
        inner = tk.Frame(bar, bg=COLORS["card"], padx=12, pady=10)
        inner.pack(fill="x")

        def field(label, widget):
            box = tk.Frame(inner, bg=COLORS["card"])
            box.pack(side="left", padx=(0, 12))
            tk.Label(box, text=label, bg=COLORS["card"], fg=COLORS["muted"], font=(FONT, 8, "bold")).pack(anchor="w")
            widget.pack(fill="x")

        field("SEARCH", ttk.Entry(inner, textvariable=self.search_var, width=24, font=(FONT, 10)))
        field("TYPE", ttk.Combobox(inner, textvariable=self.kind_var, values=["All", "Income", "Expense"],
                                   state="readonly", width=10))
        field("CATEGORY", ttk.Combobox(inner, textvariable=self.cat_var, values=list(self.cat_ids),
                                       state="readonly", width=15))
        field("PERIOD", ttk.Combobox(inner, textvariable=self.period_var, values=list(service.PERIODS),
                                     state="readonly", width=12))
        for var in (self.search_var, self.kind_var, self.cat_var, self.period_var):
            var.trace_add("write", lambda *_: self.refresh())
        HoverButton(inner, "Reset", self._reset, COLORS["gray_btn"], COLORS["gray_btn_hover"]).pack(side="left", pady=(14, 0))

        actions = tk.Frame(self, bg=COLORS["bg"])
        actions.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 8))
        HoverButton(actions, "＋ Add", self._add, COLORS["success"], "#059669").pack(side="left")
        HoverButton(actions, "✎ Edit", self._edit).pack(side="left", padx=8)
        HoverButton(actions, "🗑 Delete", self._delete, COLORS["danger"], "#DC2626").pack(side="left")
        HoverButton(actions, "⬇ Export CSV", self._export, COLORS["info"], "#2563EB").pack(side="right")
        self.summary = tk.Label(actions, text="", bg=COLORS["bg"], fg=COLORS["muted"], font=(FONT, 10))
        self.summary.pack(side="right", padx=16)

        self.table = SortableTable(self, [
            ("date", "Date", 100, "w"), ("title", "Title", 240, "w"), ("category", "Category", 130, "w"),
            ("type", "Type", 80, "w"), ("amount", "Amount", 120, "e"), ("notes", "Notes", 220, "w")],
            height=16, on_double_click=self._edit)
        self.table.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 16))

    def _reset(self) -> None:
        self.search_var.set("")
        self.kind_var.set("All")
        self.cat_var.set("All")
        self.period_var.set("All time")

    def refresh(self) -> None:
        start, end = self.service.period_range(self.period_var.get())
        kind = None if self.kind_var.get() == "All" else self.kind_var.get().lower()
        self._rows = self.service.search(self.search_var.get(), self.cat_ids.get(self.cat_var.get()),
                                         kind, start, end)
        self.table.set_rows([
            (r["id"], (r["date"], r["title"], r["category"], r["kind"].title(),
                       ("+" if r["kind"] == "income" else "-") + format_money(r["amount"]), r["notes"] or ""),
             r["kind"]) for r in self._rows])
        inc = sum(r["amount"] for r in self._rows if r["kind"] == "income")
        exp = sum(r["amount"] for r in self._rows if r["kind"] == "expense")
        self.summary.config(text=f"{len(self._rows)} records   |   Income {format_money(inc)}   "
                                 f"Expenses {format_money(exp)}   Net {format_money(inc - exp)}")

    def _saved(self, message: str) -> None:
        self.refresh()
        self.app.toast(message)

    def _add(self) -> None:
        TransactionDialog(self, self.service, self._saved)

    def _edit(self) -> None:
        txn_id = self.table.selected_id()
        if txn_id is None:
            self.app.toast("Select a transaction first", "info")
            return
        txn = self.service.get_transaction(txn_id)
        if txn:
            TransactionDialog(self, self.service, self._saved, txn)

    def _delete(self) -> None:
        txn_id = self.table.selected_id()
        if txn_id is None:
            self.app.toast("Select a transaction first", "info")
            return
        if messagebox.askyesno("Confirm delete", "Delete this transaction permanently?", parent=self):
            self.service.delete_transaction(txn_id)
            self._saved("Transaction deleted")

    def _export(self) -> None:
        if not self._rows:
            self.app.toast("Nothing to export", "info")
            return
        EXPORT_DIR.mkdir(exist_ok=True)
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv", filetypes=[("CSV files", "*.csv")],
            initialdir=str(EXPORT_DIR), initialfile=f"transactions_{date.today().isoformat()}.csv")
        if not path:
            return
        try:
            count = self.service.export_transactions_csv(self._rows, path)
            self.app.toast(f"Exported {count} rows")
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc), parent=self)
