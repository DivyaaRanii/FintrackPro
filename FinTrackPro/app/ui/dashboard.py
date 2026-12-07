"""Dashboard: KPI cards, income-vs-expense chart, category donut, recent activity."""
from __future__ import annotations
import calendar
import tkinter as tk

from matplotlib.ticker import FuncFormatter

from app.config import COLORS, FONT
from app.ui.widgets import Page, SortableTable, StatCard, chart_card
from app.utils import format_money, month_label


class DashboardPage(Page):
    title = "Dashboard"

    def __init__(self, master, service, app) -> None:
        super().__init__(master, service, app)
        self.columnconfigure((0, 1), weight=1, uniform="half")
        self.rowconfigure(1, weight=3)
        self.rowconfigure(2, weight=2)

        strip = tk.Frame(self, bg=COLORS["bg"])
        strip.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(18, 6))
        self.cards = {}
        spec = [("income", "Income (this month)", COLORS["success"]),
                ("expense", "Expenses (this month)", COLORS["danger"]),
                ("balance", "Net Balance", COLORS["primary"]),
                ("rate", "Savings Rate", COLORS["warning"])]
        for i, (key, title, accent) in enumerate(spec):
            card = StatCard(strip, title, accent)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 10, 0))
            strip.columnconfigure(i, weight=1, uniform="stat")
            self.cards[key] = card

        trend, self.trend_fig, self.trend_canvas = chart_card(self)
        trend.grid(row=1, column=0, sticky="nsew", padx=(20, 8), pady=8)
        donut, self.donut_fig, self.donut_canvas = chart_card(self)
        donut.grid(row=1, column=1, sticky="nsew", padx=(8, 20), pady=8)
        self.trend_ax = self.trend_fig.add_subplot(111)
        self.donut_ax = self.donut_fig.add_subplot(111)

        bottom = tk.Frame(self, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
        bottom.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=20, pady=(8, 16))
        bottom.columnconfigure(0, weight=1)
        bottom.rowconfigure(1, weight=1)
        head = tk.Frame(bottom, bg=COLORS["card"])
        head.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 4))
        tk.Label(head, text="Recent transactions", bg=COLORS["card"], fg=COLORS["text"],
                 font=(FONT, 11, "bold")).pack(side="left")
        self.alert_label = tk.Label(head, text="", bg=COLORS["card"], fg=COLORS["danger"], font=(FONT, 9, "bold"))
        self.alert_label.pack(side="right")
        self.table = SortableTable(bottom, [
            ("date", "Date", 100, "w"), ("title", "Title", 260, "w"), ("category", "Category", 140, "w"),
            ("amount", "Amount", 120, "e")], height=5)
        self.table.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

    def refresh(self) -> None:
        data = self.service.dashboard()
        self.cards["income"].set(format_money(data["income"]), month_label(data["month"]), COLORS["success"])
        self.cards["expense"].set(format_money(data["expense"]), month_label(data["month"]), COLORS["danger"])
        bal = data["balance"]
        self.cards["balance"].set(format_money(bal), "Income - Expenses",
                                  COLORS["success"] if bal >= 0 else COLORS["danger"])
        self.cards["rate"].set(f'{data["savings_rate"]:.1f}%', "Of income saved")
        self._draw_trend(data["series"])
        self._draw_donut(data["breakdown"], data["expense"])
        self.table.set_rows([
            (r["id"], (r["date"], r["title"], r["category"],
                       ("+" if r["kind"] == "income" else "-") + format_money(r["amount"])), r["kind"])
            for r in data["recent"]])
        over = [a["name"] for a in data["alerts"] if a["status"] == "over"]
        warn = [a["name"] for a in data["alerts"] if a["status"] == "warning"]
        self.alert_label.config(
            text=("⚠ Over budget: " + ", ".join(over) if over else "") +
                 ("   Near limit: " + ", ".join(warn) if warn else ""))

    def _draw_trend(self, series) -> None:
        ax = self.trend_ax
        ax.clear()
        x = list(range(len(series)))
        w = 0.38
        ax.bar([i - w / 2 for i in x], [s[1] for s in series], w, label="Income", color=COLORS["success"])
        ax.bar([i + w / 2 for i in x], [s[2] for s in series], w, label="Expenses", color=COLORS["danger"])
        ax.set_xticks(x)
        ax.set_xticklabels([calendar.month_abbr[int(s[0][5:])] for s in series], fontsize=8)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v / 1000:.0f}k"))
        ax.tick_params(axis="y", labelsize=8)
        ax.legend(frameon=False, fontsize=8, loc="upper left")
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.set_title("Income vs Expenses (6 months)", loc="left", fontsize=10, fontweight="bold")
        self.trend_canvas.draw_idle()

    def _draw_donut(self, breakdown, total: float) -> None:
        ax = self.donut_ax
        ax.clear()
        ax.set_title("Spending by category (this month)", loc="left", fontsize=10, fontweight="bold")
        if breakdown:
            wedges, _ = ax.pie([r["total"] for r in breakdown], colors=[r["color"] for r in breakdown],
                               startangle=90, wedgeprops={"width": 0.38, "edgecolor": "white"})
            ax.legend(wedges, [r["name"] for r in breakdown], loc="center left",
                      bbox_to_anchor=(1.0, 0.5), fontsize=8, frameon=False)
            ax.text(0, 0, format_money(total), ha="center", va="center", fontsize=9, fontweight="bold")
        else:
            ax.text(0.5, 0.5, "No expenses yet", ha="center", va="center", transform=ax.transAxes, color="gray")
            ax.axis("off")
        self.donut_canvas.draw_idle()
