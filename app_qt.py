"""PySide6 (Qt) entry point.

Originally built alongside a Tkinter UI (app.py) as a strangler-fig migration;
app.py was retired once this UI reached full feature parity — see
update-checklist.md for the migration history.
"""

import sys

from PySide6.QtWidgets import QApplication

from ui_qt.main_window import FootballAppQt
from ui_qt.theme import apply_theme


def main():
    app = QApplication(sys.argv)
    apply_theme(app)
    window = FootballAppQt()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
