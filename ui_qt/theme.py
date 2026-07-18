"""Centralized colors, typography, and a global stylesheet for the Qt UI.

The Tkinter version had ~193 raw hex color literals scattered across app.py with
no single source of truth (see update-checklist.md Phase 5, still open for the
engine-side config). This is the Qt-side equivalent, done as part of building the
UI itself rather than patched on afterward.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel
from PySide6.QtGui import QFont

LIGHT_COLORS = {
    "primary": "#1d4ed8",
    "primary_hover": "#1e40af",
    "success": "#15803d",
    "danger": "#b91c1c",
    "warning": "#b45309",
    "background": "#f4f5f7",
    "surface": "#ffffff",
    "text": "#1f2937",
    "text_muted": "#6b7280",
    "border": "#d1d5db",
}

DARK_COLORS = {
    "primary": "#3b82f6",
    "primary_hover": "#60a5fa",
    "success": "#4ade80",
    "danger": "#f87171",
    "warning": "#fbbf24",
    "background": "#111827",
    "surface": "#1f2937",
    "text": "#f3f4f6",
    "text_muted": "#9ca3af",
    "border": "#374151",
}

# COLORS is mutated in place (never reassigned) by apply_theme() — every module
# that does `from ui_qt.theme import COLORS` (results_screen.py, preview_screen.py)
# holds a reference to this same dict object, so switching palettes here is visible
# to their already-built inline stylesheets too, as long as apply_theme() runs
# before those widgets are constructed (true today: app_qt.py calls apply_theme()
# before building FootballAppQt()). Starts as the light palette so anything that
# happens to read COLORS before apply_theme() runs still gets sane values.
COLORS = dict(LIGHT_COLORS)

FONT_SIZES = {
    "h1": 20,
    "h2": 16,
    "h3": 14,
    "body": 11,
    "caption": 10,
}


def heading_label(text: str, level: int = 1) -> QLabel:
    """A QLabel styled consistently for the given heading level (1 = largest)."""
    label = QLabel(text)
    size_key = f"h{level}" if level <= 3 else "body"
    font = QFont()
    font.setPointSize(FONT_SIZES[size_key])
    font.setBold(True)
    label.setFont(font)
    return label


def _build_stylesheet() -> str:
    """Built from the current COLORS values at call time (not at import time), so
    it reflects whichever palette apply_theme() just selected."""
    return f"""
QWidget {{
    background-color: {COLORS["background"]};
    color: {COLORS["text"]};
    font-size: {FONT_SIZES["body"]}pt;
}}

QMainWindow, QDialog {{
    background-color: {COLORS["background"]};
}}

QGroupBox {{
    background-color: {COLORS["surface"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: bold;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}}

QPushButton {{
    background-color: {COLORS["primary"]};
    color: white;
    border: none;
    border-radius: 4px;
    padding: 8px 16px;
    font-weight: bold;
}}
QPushButton:hover {{
    background-color: {COLORS["primary_hover"]};
}}
QPushButton:disabled {{
    background-color: {COLORS["border"]};
    color: {COLORS["text_muted"]};
}}

QTabWidget::pane {{
    border: 1px solid {COLORS["border"]};
    background-color: {COLORS["surface"]};
}}
QTabBar::tab {{
    padding: 6px 12px;
}}
QTabBar::tab:selected {{
    background-color: {COLORS["primary"]};
    color: white;
}}

QLineEdit, QSpinBox, QComboBox, QTextEdit, QListWidget {{
    background-color: {COLORS["surface"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 4px;
    padding: 3px 6px;
}}

QProgressDialog {{
    background-color: {COLORS["surface"]};
}}
"""


def _system_prefers_dark(app: QApplication) -> bool:
    try:
        return app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:
        return False  # Qt < 6.5 has no colorScheme() API — default to light


def apply_theme(app: QApplication, dark: bool = None):
    """dark=None (default) follows the OS color-scheme preference where Qt can
    detect it (Qt 6.5+'s QStyleHints.colorScheme()); pass True/False to force a
    specific palette regardless of the system setting."""
    if dark is None:
        dark = _system_prefers_dark(app)
    COLORS.clear()
    COLORS.update(DARK_COLORS if dark else LIGHT_COLORS)
    app.setStyleSheet(_build_stylesheet())
