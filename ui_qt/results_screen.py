"""Match results screen: final score, advice log, statistics comparison chart, and
the full advanced report (player ratings, tactical analysis, coaching
recommendations).

Uses matplotlib's official Qt backend (FigureCanvasQTAgg) — no new charting
dependency needed, same matplotlib the Tkinter version already used.

The advanced-report section (Phase 4.9, see update-checklist.md) closes what was
the last real parity gap between this screen and app.py's Tkinter ResultsView:
reporting.advanced_reporting.build_full_report is the same UI-agnostic module the
Tkinter side effectively duplicated inline — this screen is now the second (and
intended long-term only) consumer of it.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView,
)
from PySide6.QtCore import Qt, Signal

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from reporting.advanced_reporting import build_full_report
from ui_qt.field_widget import FootballFieldWidget
from ui_qt.timeline_widget import MatchTimelineWidget
from ui_qt.theme import heading_label, COLORS

STATS_TO_COMPARE = [
    ("possession", "Possession (%)"),
    ("shots", "Shots"),
    ("shots_on_target", "Shots on Target"),
    ("fouls", "Fouls"),
]


def _format_modifier_pct(modifier: float) -> str:
    """1.0 is neutral (no effect); this renders it as a signed percent delta,
    e.g. 1.08 -> '+8%', 0.94 -> '-6%'."""
    pct = (modifier - 1.0) * 100
    sign = "+" if pct >= 0 else ""
    return f"{sign}{pct:.0f}%"


def _format_strength_breakdown(match_stats: dict) -> str:
    """Renders *why* each team's strength ended up where it did — player quality
    vs. tactical modifier vs. preparation modifier — instead of only the final
    number. Inspired by Hattrick's per-sector rating transparency (see
    update-checklist.md Phase 10); the underlying data comes from
    engine.simulation.calculate_team_strength_breakdown via match_stats."""
    b1 = match_stats.get("team1", {}).get("strength_breakdown")
    b2 = match_stats.get("team2", {}).get("strength_breakdown")
    if not b1 or not b2:
        return ""

    def _team_line(label, b):
        parts = [
            f"{label} — Player Quality: {b['player_quality']:.1f}",
            f"Tactics: {_format_modifier_pct(b['tactical_modifier'])}",
            f"Preparation: {_format_modifier_pct(b['prep_modifier'])}",
        ]
        # Only worth a slot when the team actually has the home bonus.
        if b.get('home_modifier', 1.0) != 1.0:
            parts.append(f"Home: {_format_modifier_pct(b['home_modifier'])}")
        parts.append(f"Final Strength: {b['final_strength']:.1f}")
        return "  ·  ".join(parts)

    return _team_line("Team 1", b1) + "\n" + _team_line("Team 2", b2)


def _format_tactical_analysis(tactical_analysis: dict) -> str:
    """AdvancedReportingSystem.analyze_tactical_effectiveness scores each team
    0-10ish on possession control / attacking efficiency / defensive solidity —
    this renders both teams' scores as readable text."""
    lines = []
    for key in ("team1", "team2"):
        t = tactical_analysis.get(key, {})
        eff = t.get("effectiveness", {})
        lines.append(
            f"{t.get('name', key)} — {t.get('formation', '?')} ({t.get('passing_style', 'Balanced')} passing)\n"
            f"  Possession Control: {eff.get('possession_control', 0)}/10  ·  "
            f"Attacking Efficiency: {eff.get('attacking_efficiency', 0)}/10  ·  "
            f"Defensive Solidity: {eff.get('defensive_solidity', 0)}/10"
        )
    return "\n\n".join(lines)


def _populate_player_performance_table(table: QTableWidget, player_performance: dict):
    rows = [
        (team_label, player)
        for team_label, key in (("Team 1", "team1"), ("Team 2", "team2"))
        for player in player_performance.get(key, [])
    ]
    table.setRowCount(len(rows))
    for row, (team_label, player) in enumerate(rows):
        values = [
            team_label, player["name"], player["position"], f"{player['rating']:.1f}",
            str(player["goals"]), str(player["assists"]), str(player["key_passes"]),
        ]
        for col, value in enumerate(values):
            item = QTableWidgetItem(value)
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            table.setItem(row, col, item)


class ResultsScreen(QWidget):
    back_requested = Signal()
    optimize_requested = Signal()
    history_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)

        title = heading_label("🏆 Final Results", level=1)
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        self.score_label = heading_label("", level=2)
        self.score_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.score_label)

        self.comparison_label = QLabel()
        self.comparison_label.setStyleSheet(f"color: {COLORS['success']}; font-weight: bold;")
        self.comparison_label.setAlignment(Qt.AlignCenter)
        self.comparison_label.hide()
        layout.addWidget(self.comparison_label)

        self.strength_breakdown_label = QLabel()
        self.strength_breakdown_label.setStyleSheet(f"color: {COLORS['text_muted']};")
        self.strength_breakdown_label.setAlignment(Qt.AlignCenter)
        self.strength_breakdown_label.setWordWrap(True)
        layout.addWidget(self.strength_breakdown_label)

        self.optimize_btn = QPushButton("🎯 Full Optimization (GA+PSO)")
        self.optimize_btn.clicked.connect(self.optimize_requested.emit)
        layout.addWidget(self.optimize_btn)

        field_title = heading_label("🏟️ Formations", level=3)
        layout.addWidget(field_title)

        self.field_widget = FootballFieldWidget()
        layout.addWidget(self.field_widget)

        self.figure = Figure(figsize=(6, 3.5))
        self.canvas = FigureCanvasQTAgg(self.figure)
        layout.addWidget(self.canvas)

        timeline_label = heading_label("⏱️ Match Timeline", level=3)
        layout.addWidget(timeline_label)

        self.timeline_widget = MatchTimelineWidget()
        layout.addWidget(self.timeline_widget)

        advice_label = heading_label("📋 Match Advice Log", level=3)
        layout.addWidget(advice_label)

        self.advice_text = QTextEdit()
        self.advice_text.setReadOnly(True)
        self.advice_text.setMinimumHeight(200)
        layout.addWidget(self.advice_text)

        performance_label = heading_label("📊 Player Performance", level=3)
        layout.addWidget(performance_label)

        self.performance_table = QTableWidget()
        self.performance_table.setColumnCount(7)
        self.performance_table.setHorizontalHeaderLabels(
            ["Team", "Name", "Pos", "Rating", "Goals", "Assists", "Key Passes"]
        )
        self.performance_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.performance_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.performance_table.setMinimumHeight(200)
        layout.addWidget(self.performance_table)

        tactical_label = heading_label("🧠 Tactical Analysis", level=3)
        layout.addWidget(tactical_label)

        self.tactical_text = QTextEdit()
        self.tactical_text.setReadOnly(True)
        self.tactical_text.setMaximumHeight(120)
        layout.addWidget(self.tactical_text)

        recommendations_label = heading_label("💡 Coaching Recommendations", level=3)
        layout.addWidget(recommendations_label)

        self.recommendations_text = QTextEdit()
        self.recommendations_text.setReadOnly(True)
        self.recommendations_text.setMinimumHeight(150)
        layout.addWidget(self.recommendations_text)

        back_row = QHBoxLayout()
        back_btn = QPushButton("Back")
        back_btn.clicked.connect(self.back_requested.emit)
        back_row.addWidget(back_btn)

        history_btn = QPushButton("📜 Match History")
        history_btn.clicked.connect(self.history_requested.emit)
        back_row.addWidget(history_btn)
        back_row.addStretch()
        layout.addLayout(back_row)

    def display_result(self, match_result: dict, show_optimize_button: bool = True):
        score = match_result['final_score']
        self.score_label.setText(
            f"Team 1  {score['team1_goals']}  —  {score['team2_goals']}  Team 2"
        )
        self.advice_text.setPlainText("\n".join(match_result.get('advice_log') or []))
        self.timeline_widget.set_events(match_result['match_stats'].get('events'))
        self.strength_breakdown_label.setText(_format_strength_breakdown(match_result['match_stats']))
        self._draw_stats_chart(match_result['match_stats'])
        self.field_widget.set_teams(
            match_result['team1_selected'], match_result['team1_formation'],
            match_result['team2_selected'], match_result['team2_formation'],
        )

        self.optimize_btn.setVisible(show_optimize_button)

        report = build_full_report(
            "Team 1", "Team 2",
            match_result['team1_selected'], match_result['team2_selected'],
            match_result.get('team1_tactics') or {'formation': match_result['team1_formation']},
            match_result.get('team2_tactics') or {'formation': match_result['team2_formation']},
            match_result['final_score'], match_result['match_stats'], match_result.get('advice_log') or [],
        )
        _populate_player_performance_table(self.performance_table, report['player_performance'])
        self.tactical_text.setPlainText(_format_tactical_analysis(report['tactical_analysis']))
        self.recommendations_text.setPlainText("\n".join(report['coaching_recommendations']))

        original_score = match_result.get('original_score')
        if original_score:
            before = f"{original_score['team1_goals']} - {original_score['team2_goals']}"
            after = f"{score['team1_goals']} - {score['team2_goals']}"
            self.comparison_label.setText(f"✅ Optimized: Before {before}  →  After {after}")
            self.comparison_label.show()
        else:
            self.comparison_label.hide()

    def _draw_stats_chart(self, match_stats: dict):
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        team1_stats = match_stats.get('team1', {})
        team2_stats = match_stats.get('team2', {})

        labels = [label for _key, label in STATS_TO_COMPARE]
        team1_values = [team1_stats.get(key, 0) for key, _label in STATS_TO_COMPARE]
        team2_values = [team2_stats.get(key, 0) for key, _label in STATS_TO_COMPARE]

        x = range(len(labels))
        width = 0.35
        ax.bar([i - width / 2 for i in x], team1_values, width, label="Team 1", color="#3b82f6")
        ax.bar([i + width / 2 for i in x], team2_values, width, label="Team 2", color="#ef4444")
        ax.set_xticks(list(x))
        ax.set_xticklabels(labels)
        ax.set_title("Statistics Comparison")
        ax.legend()
        self.figure.tight_layout()
        self.canvas.draw()
