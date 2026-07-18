"""Match history dialog: past results plus all-time player totals (goals,
assists, shots, set-piece goals) aggregated from the stored event timelines —
the season-scale view Hattrick/Top Eleven players take for granted, backed by
persistence.match_history's SQLite store.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem, QTabWidget, QWidget,
    QPushButton, QHBoxLayout,
)
from PySide6.QtCore import Qt

from ui_qt.theme import heading_label


def _fill_table(table: QTableWidget, headers: list, rows: list):
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            item = QTableWidgetItem(str(value))
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            table.setItem(r, c, item)
    table.resizeColumnsToContents()


class MatchHistoryDialog(QDialog):
    def __init__(self, history, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Match History")
        self.resize(640, 480)

        layout = QVBoxLayout(self)
        layout.addWidget(heading_label("📜 Match History", level=2))

        tabs = QTabWidget()
        layout.addWidget(tabs)

        matches_tab = QWidget()
        matches_layout = QVBoxLayout(matches_tab)
        matches_table = QTableWidget()
        matches = history.list_matches()
        _fill_table(
            matches_table,
            ["Date (UTC)", "Match", "Score", "Formations", "Optimized"],
            [
                (
                    m["played_at"].replace("T", " ").replace("+00:00", ""),
                    f'{m["team1_name"]} vs {m["team2_name"]}',
                    f'{m["team1_goals"]} - {m["team2_goals"]}',
                    f'{m["team1_formation"] or "?"} / {m["team2_formation"] or "?"}',
                    "GA+PSO" if m["optimized"] else "—",
                )
                for m in matches
            ],
        )
        matches_layout.addWidget(matches_table)
        tabs.addTab(matches_tab, f"Matches ({len(matches)})")

        players_tab = QWidget()
        players_layout = QVBoxLayout(players_tab)
        players_table = QTableWidget()
        totals = history.player_totals()
        _fill_table(
            players_table,
            ["Player", "Goals", "Assists", "Shots", "Set-piece Goals"],
            [
                (t["player"], t["goals"], t["assists"], t["shots"], t["set_piece_goals"])
                for t in totals
            ],
        )
        players_layout.addWidget(players_table)
        tabs.addTab(players_tab, "All-time Player Totals")

        button_row = QHBoxLayout()
        button_row.addStretch()
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        button_row.addWidget(close_btn)
        layout.addLayout(button_row)
