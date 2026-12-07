"""Reports screen: monthly category breakdown, bar chart and CSV export."""
from __future__ import annotations
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from matplotlib.ticker import FuncFormatter

from app.config import COLORS, EXPORT_DIR, FONT
from app.ui.widgets import HoverButton, Page, SortableTable, StatCard, chart_card
from app.utils import format_money, last_months, month_label


class ReportsPage(Page):
    title = "Reports"

    def __init__(self, master, service, app) -> None:
        super().__init__(master, service, app)
        self.columnconfigure((0, 1), weight=1, uniform="half")
        self.rowconfigure(2, weight=1)
        self.months = {month_label(m): m for m in reversed(last_months(12))}
        self.month_var = tk.StringVar(value=next(iter(self.months)))

        top = tk.Frame(self, bg=COLORS["bg"])
        top.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(18, 8))
        tk.Label(top, text="Month:", bg=COLORS["bg"], fg=COLORS["muted"], font=(FONT, 10, "bold")).pack(side="left")
        combo = ttk.Combobox(top, textvariable=self.month_var, values=list(self.months), state="readonly", width=18)
        combo.pack(side="left", padx=8)
        combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        HoverButton(top, "⬇ Export Month CSV", self._export, COLORS["info"], "#2563EB").pack(side="right")

        strip = tk.Frame(self, bg=COLORS["bg"])
        strip.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=4)
        self.cards = {}
        for i, (key, title, accent) in enumerate([("income", "Total Income", COLORS["success"]),
                                                  ("expense", "Total Expenses", COLORS["danger"]),
                                                  ("balance", "Net Savings", COLORS["primary"])]):
            card = StatCard(strip, title, accent)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
            strip.columnconfigure(i, weight=1, uniform="r")
            self.cards[key] = card

        holder = tk.Frame(self, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
        holder.grid(row=2, column=0, sticky="nsew", padx=(20, 8), pady=(8, 16))
        holder.rowconfigure(0, weight=1)
        holder.columnconfigure(0, weight=1)
        self.table = SortableTable(holder, [("name", "Category", 160, "w"), ("total", "Spent", 120, "e"),
                                            ("pct", "Share", 80, "e")], height=10)
        self.table.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        chart, self.fig, self.canvas = chart_card(self)
        chart.grid(row=2, column=1, sticky="nsew", padx=(8, 20), pady=(8, 16))
        self.ax = self.fig.add_subplot(111)

    def _month(self) -> str:
        return self.months[self.month_var.get()]

    def refresh(self) -> None:
        rep = self.service.month_report(self._month())
        self.cards["income"].set(format_money(rep["income"]), self.month_var.get(), COLORS["success"])
        self.cards["expense"].set(format_money(rep["expense"]), self.month_var.get(), COLORS["danger"])
        self.cards["balance"].set(format_money(rep["balance"]), "Income - Expenses",
                                  COLORS["success"] if rep["balance"] >= 0 else COLORS["danger"])
        rows = rep["breakdown"]
        self.table.set_rows([(i, (r["name"], format_money(r["total"]), f'{r["pct"]:.1f}%'), None)
                             for i, r in enumerate(rows)])
        ax = self.ax
        ax.clear()
        ax.set_title("Expenses by category", loc="left", fontsize=10, fontweight="bold")
        if rows:
            ax.barh([r["name"] for r in rows], [r["total"] for r in rows], color=[r["color"] for r in rows])
            ax.invert_yaxis()
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v / 1000:.0f}k"))
            ax.tick_params(labelsize=8)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
        else:
            ax.text(0.5, 0.5, "No expenses this month", ha="center", va="center",
                    transform=ax.transAxes, color="gray")
            ax.axis("off")
        self.canvas.draw_idle()

    def _export(self) -> None:
        rows = self.service.month_transactions(self._month())
        if not rows:
            self.app.toast("No transactions in this month", "info")
            return
        EXPORT_DIR.mkdir(exist_ok=True)
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv", filetypes=[("CSV files", "*.csv")],
            initialdir=str(EXPORT_DIR), initialfile=f"report_{self._month()}.csv")
        if not path:
            return
        try:
            self.app.toast(f"Exported {self.service.export_transactions_csv(rows, path)} rows")
        except OSError as exc:
            messagebox.showerror("Export failed", str(exc), parent=self)
