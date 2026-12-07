"""Reusable, themed widgets: buttons, stat cards, sortable table, chart card, toast."""
from __future__ import annotations
import re
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional, Sequence

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.config import COLORS, FONT


class HoverButton(tk.Button):
    """Flat button that changes colour on hover."""

    def __init__(self, master, text: str, command: Optional[Callable] = None,
                 bg: str = COLORS["primary"], hover: str = COLORS["primary_dark"], **kw) -> None:
        super().__init__(master, text=text, command=command, bg=bg, fg="white",
                         activebackground=hover, activeforeground="white", relief="flat", bd=0,
                         cursor="hand2", font=(FONT, 10, "bold"), padx=14, pady=7, **kw)
        self._bg, self._hover = bg, hover
        self.bind("<Enter>", lambda _e: self.config(bg=self._hover))
        self.bind("<Leave>", lambda _e: self.config(bg=self._bg))


class StatCard(tk.Frame):
    """Dashboard metric card with an accent strip."""

    def __init__(self, master, title: str, accent: str) -> None:
        super().__init__(master, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
        tk.Frame(self, bg=accent, width=5).pack(side="left", fill="y")
        inner = tk.Frame(self, bg=COLORS["card"], padx=16, pady=12)
        inner.pack(side="left", fill="both", expand=True)
        tk.Label(inner, text=title, bg=COLORS["card"], fg=COLORS["muted"], font=(FONT, 10)).pack(anchor="w")
        self.value = tk.Label(inner, text="-", bg=COLORS["card"], fg=COLORS["text"], font=(FONT, 20, "bold"))
        self.value.pack(anchor="w")
        self.sub = tk.Label(inner, text="", bg=COLORS["card"], fg=COLORS["muted"], font=(FONT, 9))
        self.sub.pack(anchor="w")

    def set(self, value: str, sub: str = "", color: str = COLORS["text"]) -> None:
        self.value.config(text=value, fg=color)
        self.sub.config(text=sub)


class SortableTable(ttk.Frame):
    """Treeview with striped rows, scrollbar and click-to-sort headers.

    ``columns`` is a sequence of (key, heading, width, anchor).
    """

    def __init__(self, master, columns: Sequence[tuple], height: int = 10,
                 on_double_click: Optional[Callable[[], None]] = None) -> None:
        super().__init__(master)
        self.columns = {c[0]: c[1] for c in columns}
        self._sort_col: Optional[str] = None
        self._reverse = False
        self.tree = ttk.Treeview(self, columns=[c[0] for c in columns], show="headings",
                                 height=height, selectmode="browse")
        for key, head, width, anchor in columns:
            self.tree.heading(key, text=head, command=lambda k=key: self._sort_by(k))
            self.tree.column(key, width=width, anchor=anchor, stretch=True)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.tree.tag_configure("odd", background="#F9FAFB")
        self.tree.tag_configure("even", background="#FFFFFF")
        self.tree.tag_configure("income", foreground="#047857")
        self.tree.tag_configure("expense", foreground="#B91C1C")
        if on_double_click:
            self.tree.bind("<Double-1>", lambda _e: on_double_click())

    def set_rows(self, rows: Sequence[tuple]) -> None:
        """rows: (iid, values_tuple, optional_tag)."""
        self.tree.delete(*self.tree.get_children())
        for i, (iid, values, tag) in enumerate(rows):
            tags = ("odd" if i % 2 else "even",) + ((tag,) if tag else ())
            self.tree.insert("", "end", iid=str(iid), values=values, tags=tags)
        self._apply_sort()

    def selected_id(self) -> Optional[int]:
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    @staticmethod
    def _key(text: str):
        try:
            return (0, float(re.sub(r"[₹,+\s%]", "", text)), "")
        except ValueError:
            return (1, 0.0, text.lower())

    def _sort_by(self, col: str) -> None:
        self._reverse = (not self._reverse) if self._sort_col == col else False
        self._sort_col = col
        self._apply_sort()

    def _apply_sort(self) -> None:
        for key, head in self.columns.items():
            arrow = (" ▼" if self._reverse else " ▲") if key == self._sort_col else ""
            self.tree.heading(key, text=head + arrow)
        if not self._sort_col:
            return
        items = sorted(((self._key(self.tree.set(i, self._sort_col)), i)
                        for i in self.tree.get_children("")), reverse=self._reverse)
        for idx, (_, iid) in enumerate(items):
            self.tree.move(iid, "", "end")
            tags = [t for t in self.tree.item(iid, "tags") if t not in ("odd", "even")]
            self.tree.item(iid, tags=tags + ["odd" if idx % 2 else "even"])


def chart_card(master, figsize: tuple = (4.5, 2.8)):
    """Return (frame, figure, canvas) for an embedded Matplotlib chart."""
    card = tk.Frame(master, bg=COLORS["card"], highlightbackground=COLORS["border"], highlightthickness=1)
    fig = Figure(figsize=figsize, dpi=100, facecolor=COLORS["card"], layout="constrained")
    canvas = FigureCanvasTkAgg(fig, master=card)
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)
    return card, fig, canvas


def show_toast(root: tk.Misc, message: str, kind: str = "success", ms: int = 2800) -> None:
    """Non-blocking notification in the bottom-right corner."""
    color = {"success": COLORS["success"], "error": COLORS["danger"], "info": COLORS["info"]}[kind]
    label = tk.Label(root, text=f"  {message}  ", bg=color, fg="white", font=(FONT, 10, "bold"), padx=14, pady=10)
    label.place(relx=1.0, rely=1.0, x=-24, y=-48, anchor="se")
    label.lift()
    root.after(ms, label.destroy)


class Page(tk.Frame):
    """Base class for screens shown in the content area."""
    title = ""

    def __init__(self, master, service, app) -> None:
        super().__init__(master, bg=COLORS["bg"])
        self.service, self.app = service, app

    def refresh(self) -> None:  # pragma: no cover - overridden
        """Reload data from the service."""
