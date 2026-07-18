"""Half-time tactics dialog — shown when the simulation pauses at minute 45
(engine.simulation.simulate_match's half_time_callback). Lets the coach react to
the in-progress score by adjusting Team 1's tactical settings for the second
half; "Continue unchanged" plays on with first-half tactics. This is the
one-natural-pause version of FM/Top Eleven's live tactical adjustments.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPushButton,
    QCheckBox, QComboBox,
)
from PySide6.QtCore import Qt

from ui_qt.team_input_screen import LabeledSlider, PASSING_STYLE_OPTIONS, DEFENSIVE_PRESSURE_OPTIONS
from ui_qt.theme import heading_label


class HalfTimeDialog(QDialog):
    def __init__(self, team1_goals: int, team2_goals: int, team1_tactics: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Half-time")
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.addWidget(heading_label("🟡 Half-time", level=2))

        score = QLabel(f"Team 1  {team1_goals}  —  {team2_goals}  Team 2")
        score.setAlignment(Qt.AlignCenter)
        layout.addWidget(score)

        hint = QLabel("Adjust Team 1's tactics for the second half, or continue unchanged.")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        form = QFormLayout()
        self.pressing_intensity = LabeledSlider(team1_tactics.get('pressing_intensity', 50))
        form.addRow("Pressing Intensity:", self.pressing_intensity)

        self.defensive_line_height = LabeledSlider(team1_tactics.get('defensive_line_height', 50))
        form.addRow("Defensive Line Height:", self.defensive_line_height)

        self.attacking_width = LabeledSlider(team1_tactics.get('attacking_width', 50))
        form.addRow("Attacking Width:", self.attacking_width)

        self.counter_attack = QCheckBox("Focus on Counter-Attack")
        self.counter_attack.setChecked(bool(team1_tactics.get('counter_attack', False)))
        form.addRow("", self.counter_attack)

        self.passing_style = QComboBox()
        self.passing_style.addItems(PASSING_STYLE_OPTIONS)
        self.passing_style.setCurrentText(team1_tactics.get('passing_style', 'Balanced'))
        form.addRow("Passing Style:", self.passing_style)

        self.defensive_pressure = QComboBox()
        self.defensive_pressure.addItems(DEFENSIVE_PRESSURE_OPTIONS)
        self.defensive_pressure.setCurrentText(team1_tactics.get('defensive_pressure', 'Balanced'))
        form.addRow("Defensive Pressure:", self.defensive_pressure)

        layout.addLayout(form)

        button_row = QHBoxLayout()
        continue_btn = QPushButton("Continue unchanged")
        continue_btn.clicked.connect(self.reject)
        button_row.addWidget(continue_btn)

        apply_btn = QPushButton("Apply for second half ▶")
        apply_btn.setDefault(True)
        apply_btn.clicked.connect(self.accept)
        button_row.addWidget(apply_btn)
        layout.addLayout(button_row)

    def apply_to(self, tactics: dict):
        """Writes the chosen second-half settings into the live tactics dict the
        engine is reading — mutation in place is the half_time_callback contract."""
        tactics['pressing_intensity'] = self.pressing_intensity.value()
        tactics['defensive_line_height'] = self.defensive_line_height.value()
        tactics['attacking_width'] = self.attacking_width.value()
        tactics['counter_attack'] = self.counter_attack.isChecked()
        tactics['passing_style'] = self.passing_style.currentText()
        tactics['defensive_pressure'] = self.defensive_pressure.currentText()
