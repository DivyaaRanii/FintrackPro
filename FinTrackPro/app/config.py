"""Application-wide constants: paths, theme colours and fonts."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
EXPORT_DIR = BASE_DIR / "exports"
DB_PATH = DATA_DIR / "fintrack.db"
LOG_PATH = DATA_DIR / "app.log"

APP_NAME = "FinTrack Pro"
APP_VERSION = "1.0.0"
CURRENCY = "₹"
FONT = "Segoe UI"

COLORS = {
    "bg": "#F4F6FB", "card": "#FFFFFF", "border": "#E5E7EB",
    "sidebar": "#111827", "sidebar_hover": "#1F2937",
    "primary": "#4F46E5", "primary_dark": "#4338CA",
    "text": "#111827", "muted": "#6B7280",
    "success": "#10B981", "danger": "#EF4444", "warning": "#F59E0B", "info": "#3B82F6",
    "gray_btn": "#6B7280", "gray_btn_hover": "#4B5563",
}
