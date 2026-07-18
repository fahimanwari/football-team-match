"""Match preview screen: shown between team2 input and the simulation result.

Gives a coach something to look at before committing to kick off — formation
strengths/weaknesses, a strength breakdown, and an analysis of the opponent about
to be faced — instead of jumping straight from "enter your squad" to "here's the
final score" with zero context in between (see update-checklist.md Phase 10).

Purely a rendering layer: all the data comes from reporting.match_preview.
build_match_preview, which is itself UI-agnostic.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, QPushButton, QScrollArea,
)
from PySide6.QtCore import Qt, Signal

from ui_qt.theme import heading_label, COLORS

RISK_LABEL = {
    'low': '🟢 Low', 'medium': '🟡 Medium', 'high': '🔴 High',
}


def _format_team_column(team_name: str, opponent_name: str, team_preview: dict) -> str:
    formation = team_preview['formation']
    strength = team_preview['strength']
    analysis = team_preview['opponent_analysis']

    lines = [
        f"Formation: {formation['name']} ({formation['style']})",
        formation['description'],
        f"Strengths: {', '.join(formation['strengths'])}",
        f"Weaknesses: {', '.join(formation['weaknesses'])}",
        "",
        f"Squad strength: {strength['final_strength']:.1f}  "
        f"(player quality {strength['player_quality']:.1f}, "
        f"tactics ×{strength['tactical_modifier']:.2f}, "
        f"preparation ×{strength['prep_modifier']:.2f}"
        + (f", home ×{strength['home_modifier']:.2f}" if strength.get('home_modifier', 1.0) != 1.0 else "")
        + ")",
        "",
        f"Scouting {opponent_name} — playing style: {analysis['style'].replace('_', ' ').title()}",
        f"Risk level: {RISK_LABEL.get(analysis['risk_level'], analysis['risk_level'])}",
    ]

    if analysis['key_players']:
        names = ', '.join(f"{p['name']} ({p['position']})" for p in analysis['key_players'])
        lines.append(f"Key players to watch: {names}")

    if analysis['weaknesses']:
        lines.append("Opponent weaknesses:")
        lines.extend(f"  • {w}" for w in analysis['weaknesses'])

    if analysis['counter_tactics']:
        lines.append("Suggested counter-tactics:")
        lines.extend(f"  • {t}" for t in analysis['counter_tactics'])

    return "\n".join(lines)


class PreviewScreen(QWidget):
    back_requested = Signal()
    continue_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)

        title = heading_label("🔍 Match Preview", level=1)
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Review both squads before kicking off.")
        subtitle.setStyleSheet(f"color: {COLORS['text_muted']};")
        subtitle.setAlignment(Qt.AlignCenter)
        layout.addWidget(subtitle)

        columns = QHBoxLayout()
        self.team1_group = QGroupBox("Team 1")
        self.team1_label = self._build_column_label()
        team1_layout = QVBoxLayout(self.team1_group)
        team1_layout.addWidget(self.team1_label)
        columns.addWidget(self.team1_group)

        self.team2_group = QGroupBox("Team 2")
        self.team2_label = self._build_column_label()
        team2_layout = QVBoxLayout(self.team2_group)
        team2_layout.addWidget(self.team2_label)
        columns.addWidget(self.team2_group)

        layout.addLayout(columns)

        button_row = QHBoxLayout()
        back_btn = QPushButton("Back")
        back_btn.clicked.connect(self.back_requested.emit)
        button_row.addWidget(back_btn)

        continue_btn = QPushButton("Continue to Simulation ▶")
        continue_btn.clicked.connect(self.continue_requested.emit)
        button_row.addWidget(continue_btn)
        button_row.addStretch()
        layout.addLayout(button_row)

    def _build_column_label(self) -> QLabel:
        label = QLabel()
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        return label

    def display_preview(self, preview: dict):
        self.team1_label.setText(_format_team_column("Team 1", "Team 2", preview['team1']))
        self.team2_label.setText(_format_team_column("Team 2", "Team 1", preview['team2']))
