"""FinTrack Pro entry point. Run with:  python main.py"""
from __future__ import annotations
import ctypes
import logging
import sys

from app.config import DATA_DIR, LOG_PATH


def setup_logging() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                        handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler()])


def enable_dpi_awareness() -> None:
    """Crisp text on high-DPI Windows displays (no-op elsewhere)."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def main() -> None:
    setup_logging()
    enable_dpi_awareness()
    from app.database import Database
    from app.services import FinanceService
    from app.ui.main_window import MainWindow
    logging.getLogger(__name__).info("Starting FinTrack Pro")
    MainWindow(FinanceService(Database())).mainloop()


if __name__ == "__main__":
    main()
