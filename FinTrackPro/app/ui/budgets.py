"""Budgets screen: per-category monthly limits with colour-coded progress bars."""
from __future__ import annotations
import tkinter as tk
from tkinter import messagebox, ttk

from app.config import COLORS, FONT
from app.ui.dialogs import BudgetDialog
from app.ui.widgets import HoverButton, Page
from app.utils import format_money

STATUS_STYLE = {"ok": ("Green.Horizontal.TProgressbar", COLORS["success"], "On track"),
                "warning": ("Amber.Horizontal.TProgressbar", COLORS["warning"], "Approaching limit"),
                "over": ("Red.Horizontal.TProgressbar", COLORS["danger"], "Over budget")}


class BudgetsPage(Page):
    title = "Budgets"

    def __init__(self, master, service, app) -> None:
        super().__init__(master, service, app)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        top = tk.Frame(self, bg=COLORS["bg"])
        top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(18, 8))
        self.heading = tk.Label(top, text="", bg=COLORS["bg"], fg=COLORS["muted"], font=(FONT, 10))
        self.heading.pack(side="left")
        HoverButton(top, "＋ Add / Update Budget", self._add).pack(side="right")

        self.canvas = tk.Canvas(self, bg=COLORS["bg"], highlightthickness=0)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.grid(row=1, column=0, sticky="nsew", padx=(20, 0), pady=(0, 16))
        scroll.grid(row=1, column=1, sticky="ns", pady=(0, 16), padx=(0, 8))
        self.inner = tk.Frame(self.canvas, bg=COLORS["bg"])
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.canvas.bind("<Enter>", lambda _e: self.canvas.bind_all("<MouseWheel>", self._wheel))
        self.canvas.bind("<Leave>", lambda _e: self.canvas.unbind_all("<MouseWheel>"))

    def _wheel(self, event) -> None:
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def refresh(self) -> None:
        for child in self.inner.winfo_children():
            child.destroy()
        budgets = self.service.budget_status()
        self.heading.config(text=f"Tracking {len(budgets)} categories for the current month")
        if not budgets:
            tk.Label(self.inner, text="No budgets yet - click 'Add / Update Budget'.", bg=COLORS["bg"],
                     fg=COLORS["muted"], font=(FONT, 11)).pack(pady=40)
        for b in budgets:
            self._row(b)

    def _row(self, b: dict) -> None:
        style, color, label = STATUS_STYLE[b["status"]]
        card = tk.Frame(self.inner, bg=COLORS["card"], highlightbackground=COLORS["border"],
                        highlightthickness=1, padx=18, pady=12)
        card.pack(fill="x", pady=5, padx=(0, 12))
        head = tk.Frame(card, bg=COLORS["card"])
        head.pack(fill="x")
        tk.Label(head, text="●", fg=b["color"], bg=COLORS["card"], font=(FONT, 12)).pack(side="left")
        tk.Label(head, text=" " + b["name"], bg=COLORS["card"], fg=COLORS["text"],
                 font=(FONT, 12, "bold")).pack(side="left")
        tk.Label(head, text=f'{format_money(b["spent"])} / {format_money(b["monthly_limit"])}',
                 bg=COLORS["card"], fg=COLORS["text"], font=(FONT, 11)).pack(side="right")
        ttk.Progressbar(card, style=style, maximum=100, value=min(b["pct"], 100)).pack(fill="x", pady=8)
        foot = tk.Frame(card, bg=COLORS["card"])
        foot.pack(fill="x")
        remaining = (f'{format_money(b["remaining"])} left' if b["remaining"] >= 0
                     else f'{format_money(-b["remaining"])} over')
        tk.Label(foot, text=f'{b["pct"]:.0f}% used  •  {label}  •  {remaining}', bg=COLORS["card"],
                 fg=color, font=(FONT, 9, "bold")).pack(side="left")
        for text, cmd in (("Remove", lambda x=b: self._remove(x)), ("Edit", lambda x=b: self._edit(x))):
            tk.Button(foot, text=text, command=cmd, relief="flat", bd=0, cursor="hand2", bg=COLORS["card"],
                      fg=COLORS["primary"], activeforeground=COLORS["primary_dark"],
                      font=(FONT, 9, "bold")).pack(side="right", padx=6)

    def _saved(self, message: str) -> None:
        self.refresh()
        self.app.toast(message)

    def _add(self) -> None:
        BudgetDialog(self, self.service, self._saved)

    def _edit(self, b: dict) -> None:
        BudgetDialog(self, self.service, self._saved, b)

    def _remove(self, b: dict) -> None:
        if messagebox.askyesno("Confirm", f'Remove the budget for {b["name"]}?', parent=self):
            self.service.delete_budget(b["id"])
            self._saved("Budget removed")
