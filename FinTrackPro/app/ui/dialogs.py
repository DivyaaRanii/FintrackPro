"""Modal dialogs for creating/editing transactions and budgets."""
from __future__ import annotations
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk
from typing import Callable, List, Optional

from app.config import COLORS, FONT
from app.services import FinanceService, ValidationError
from app.ui.widgets import HoverButton


class ModalDialog(tk.Toplevel):
    """Centered modal window with simple form helpers."""

    def __init__(self, parent: tk.Misc, title: str, width: int, height: int) -> None:
        super().__init__(parent)
        root = parent.winfo_toplevel()
        self.title(title)
        self.configure(bg=COLORS["card"])
        self.resizable(False, False)
        self.transient(root)
        x = root.winfo_rootx() + (root.winfo_width() - width) // 2
        y = root.winfo_rooty() + (root.winfo_height() - height) // 3
        self.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
        self.body = tk.Frame(self, bg=COLORS["card"], padx=26, pady=20)
        self.body.pack(fill="both", expand=True)
        tk.Label(self.body, text=title, bg=COLORS["card"], fg=COLORS["text"],
                 font=(FONT, 15, "bold")).pack(anchor="w", pady=(0, 10))
        self.bind("<Escape>", lambda _e: self.destroy())
        self.after(50, self._grab)

    def _grab(self) -> None:
        try:
            self.grab_set()
            self.focus_set()
        except tk.TclError:
            pass

    def _label(self, text: str) -> None:
        tk.Label(self.body, text=text, bg=COLORS["card"], fg=COLORS["muted"],
                 font=(FONT, 9, "bold")).pack(anchor="w", pady=(8, 2))

    def _entry(self, label: str, var: tk.StringVar) -> ttk.Entry:
        self._label(label)
        entry = ttk.Entry(self.body, textvariable=var, font=(FONT, 10))
        entry.pack(fill="x")
        return entry

    def _combo(self, label: str, var: tk.StringVar, values: List[str], state: str = "readonly") -> ttk.Combobox:
        self._label(label)
        combo = ttk.Combobox(self.body, textvariable=var, values=values, state=state, font=(FONT, 10))
        combo.pack(fill="x")
        return combo

    def _buttons(self, save: Callable[[], None]) -> None:
        row = tk.Frame(self.body, bg=COLORS["card"])
        row.pack(fill="x", pady=(20, 0))
        HoverButton(row, "Save", save).pack(side="right")
        HoverButton(row, "Cancel", self.destroy, COLORS["gray_btn"], COLORS["gray_btn_hover"]).pack(side="right", padx=8)
        self.bind("<Return>", lambda _e: save())


class TransactionDialog(ModalDialog):
    """Add a new transaction or edit an existing one (pass ``txn``)."""

    def __init__(self, parent: tk.Misc, service: FinanceService,
                 on_saved: Callable[[str], None], txn=None) -> None:
        super().__init__(parent, "Edit Transaction" if txn else "New Transaction", 460, 520)
        self.service, self.on_saved, self.txn = service, on_saved, txn
        self.kind_var = tk.StringVar(value=txn["kind"].title() if txn else "Expense")
        self.cat_var = tk.StringVar()
        self.title_var = tk.StringVar(value=txn["title"] if txn else "")
        self.amount_var = tk.StringVar(value=f'{txn["amount"]:.2f}' if txn else "")
        self.date_var = tk.StringVar(value=txn["date"] if txn else date.today().isoformat())
        self.notes_var = tk.StringVar(value=(txn["notes"] or "") if txn else "")
        self._cat_ids: dict = {}

        kind_cb = self._combo("TYPE", self.kind_var, ["Expense", "Income"])
        self.cat_cb = self._combo("CATEGORY", self.cat_var, [])
        kind_cb.bind("<<ComboboxSelected>>", lambda _e: self._load_categories())
        title_entry = self._entry("TITLE", self.title_var)
        self._entry("AMOUNT (₹)", self.amount_var)
        self._entry("DATE (YYYY-MM-DD)", self.date_var)
        self._entry("NOTES (OPTIONAL)", self.notes_var)
        self._load_categories(txn["category"] if txn else None)
        self._buttons(self._save)
        title_entry.focus_set()

    def _load_categories(self, select: Optional[str] = None) -> None:
        cats = self.service.categories(self.kind_var.get().lower())
        self._cat_ids = {c["name"]: c["id"] for c in cats}
        names = list(self._cat_ids)
        self.cat_cb["values"] = names
        self.cat_var.set(select if select in self._cat_ids else (names[0] if names else ""))

    def _save(self) -> None:
        try:
            self.service.save_transaction(
                self.txn["id"] if self.txn else None, self._cat_ids.get(self.cat_var.get()),
                self.title_var.get(), self.amount_var.get(), self.date_var.get(), self.notes_var.get())
        except ValidationError as exc:
            messagebox.showerror("Invalid input", str(exc), parent=self)
            return
        except Exception as exc:  # unexpected DB/OS error
            messagebox.showerror("Error", f"Could not save: {exc}", parent=self)
            return
        self.destroy()
        self.on_saved("Transaction updated" if self.txn else "Transaction added")


class BudgetDialog(ModalDialog):
    """Create or change the monthly limit for an expense category."""

    def __init__(self, parent: tk.Misc, service: FinanceService,
                 on_saved: Callable[[str], None], budget=None) -> None:
        super().__init__(parent, "Edit Budget" if budget else "New Budget", 420, 320)
        self.service, self.on_saved = service, on_saved
        cats = service.categories("expense")
        self._cat_ids = {c["name"]: c["id"] for c in cats}
        self.cat_var = tk.StringVar(value=budget["name"] if budget else (cats[0]["name"] if cats else ""))
        self.limit_var = tk.StringVar(value=f'{budget["monthly_limit"]:.2f}' if budget else "")
        combo = self._combo("CATEGORY", self.cat_var, list(self._cat_ids))
        if budget:
            combo.config(state="disabled")
        entry = self._entry("MONTHLY LIMIT (₹)", self.limit_var)
        self._buttons(self._save)
        entry.focus_set()

    def _save(self) -> None:
        try:
            self.service.save_budget(self._cat_ids.get(self.cat_var.get()), self.limit_var.get())
        except ValidationError as exc:
            messagebox.showerror("Invalid input", str(exc), parent=self)
            return
        self.destroy()
        self.on_saved("Budget saved")
