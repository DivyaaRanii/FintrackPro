"""Main application window: header, sidebar navigation, page container and footer."""
from __future__ import annotations
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from app.config import APP_NAME, APP_VERSION, COLORS, FONT
from app.services import FinanceService
from app.ui.budgets import BudgetsPage
from app.ui.dashboard import DashboardPage
from app.ui.reports import ReportsPage
from app.ui.transactions import TransactionsPage
from app.ui.widgets import show_toast

NAV = [("dashboard", "▦   Dashboard", DashboardPage), ("transactions", "⇄   Transactions", TransactionsPage),
       ("budgets", "◎   Budgets", BudgetsPage), ("reports", "▤   Reports", ReportsPage)]


class MainWindow(tk.Tk):
    def __init__(self, service: FinanceService) -> None:
        super().__init__()
        self.service = service
        self.title(f"{APP_NAME} - Personal Finance Analytics")
        self.geometry("1280x780")
        self.minsize(1100, 680)
        self.configure(bg=COLORS["bg"])
        self._setup_style()
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        self._build_header()
        self._build_sidebar()
        self.content = tk.Frame(self, bg=COLORS["bg"])
        self.content.grid(row=1, column=1, sticky="nsew")
        self.content.rowconfigure(0, weight=1)
        self.content.columnconfigure(0, weight=1)
        self._build_footer()
        self.pages = {}
        for key, _label, cls in NAV:
            page = cls(self.content, service, self)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = page
        self.current = ""
        self.show_page("dashboard")
        self._tick()

    def _setup_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Treeview", background="#FFFFFF", fieldbackground="#FFFFFF", foreground=COLORS["text"],
                        rowheight=30, font=(FONT, 10), borderwidth=0)
        style.configure("Treeview.Heading", background="#F3F4F6", foreground=COLORS["text"],
                        font=(FONT, 10, "bold"), relief="flat", padding=(8, 8))
        style.map("Treeview", background=[("selected", COLORS["primary"])], foreground=[("selected", "white")])
        style.map("Treeview.Heading", background=[("active", "#E5E7EB")])
        style.configure("TCombobox", padding=4)
        style.configure("TEntry", padding=5)
        for name, color in (("Green", COLORS["success"]), ("Amber", COLORS["warning"]), ("Red", COLORS["danger"])):
            style.configure(f"{name}.Horizontal.TProgressbar", troughcolor="#E5E7EB", background=color,
                            lightcolor=color, darkcolor=color, bordercolor="#E5E7EB", thickness=12)

    def _build_header(self) -> None:
        header = tk.Frame(self, bg=COLORS["card"], height=60, highlightbackground=COLORS["border"], highlightthickness=1)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_propagate(False)
        tk.Label(header, text="◆ " + APP_NAME, bg=COLORS["sidebar"], fg="white", width=18,
                 font=(FONT, 14, "bold")).pack(side="left", fill="y")
        self.page_title = tk.Label(header, text="", bg=COLORS["card"], fg=COLORS["text"], font=(FONT, 16, "bold"))
        self.page_title.pack(side="left", padx=24)
        self.date_label = tk.Label(header, text=datetime.now().strftime("%A, %d %B %Y"), bg=COLORS["card"],
                                   fg=COLORS["muted"], font=(FONT, 10))
        self.date_label.pack(side="right", padx=24)

    def _build_sidebar(self) -> None:
        side = tk.Frame(self, bg=COLORS["sidebar"], width=200)
        side.grid(row=1, column=0, sticky="ns")
        side.grid_propagate(False)
        tk.Label(side, text="MENU", bg=COLORS["sidebar"], fg="#6B7280", font=(FONT, 8, "bold")).pack(anchor="w", padx=20, pady=(22, 6))
        self.nav_buttons = {}
        for key, label, _cls in NAV:
            btn = tk.Button(side, text=label, anchor="w", relief="flat", bd=0, cursor="hand2", padx=20, pady=11,
                            bg=COLORS["sidebar"], fg="#D1D5DB", activebackground=COLORS["sidebar_hover"],
                            activeforeground="white", font=(FONT, 11), command=lambda k=key: self.show_page(k))
            btn.pack(fill="x")
            btn.bind("<Enter>", lambda _e, b=btn, k=key: b.config(bg=COLORS["sidebar_hover"]) if k != self.current else None)
            btn.bind("<Leave>", lambda _e, b=btn, k=key: b.config(bg=COLORS["sidebar"]) if k != self.current else None)
            self.nav_buttons[key] = btn

    def _build_footer(self) -> None:
        footer = tk.Frame(self, bg=COLORS["card"], height=28, highlightbackground=COLORS["border"], highlightthickness=1)
        footer.grid(row=2, column=0, columnspan=2, sticky="ew")
        footer.grid_propagate(False)
        tk.Label(footer, text=f"{APP_NAME} v{APP_VERSION}  •  Data stored locally in SQLite", bg=COLORS["card"],
                 fg=COLORS["muted"], font=(FONT, 9)).pack(side="left", padx=14)
        self.clock = tk.Label(footer, text="", bg=COLORS["card"], fg=COLORS["muted"], font=(FONT, 9))
        self.clock.pack(side="right", padx=14)

    def show_page(self, key: str) -> None:
        """Raise a page, refresh its data and highlight its nav button."""
        self.current = key
        for k, btn in self.nav_buttons.items():
            active = k == key
            btn.config(bg=COLORS["primary"] if active else COLORS["sidebar"], fg="white" if active else "#D1D5DB",
                       font=(FONT, 11, "bold" if active else "normal"))
        page = self.pages[key]
        page.tkraise()
        page.refresh()
        self.page_title.config(text=page.title)

    def toast(self, message: str, kind: str = "success") -> None:
        show_toast(self, message, kind)

    def _tick(self) -> None:
        self.clock.config(text=datetime.now().strftime("%d %b %Y  %H:%M:%S"))
        self.after(1000, self._tick)
