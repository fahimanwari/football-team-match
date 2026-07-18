"""Team input screen: 15 player tabs + tactics + match preparation.

Replaces the old Tkinter TeamInputView's single long scrolling column with tabs —
the #1 UX complaint on that form (see update-checklist.md Phase 4.2). Validation
goes through domain.models.Player, the same validated boundary the engine uses.
"""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QFormLayout, QGroupBox,
    QComboBox, QSlider, QCheckBox, QLabel, QPushButton, QMessageBox, QSpinBox,
    QInputDialog,
)
from PySide6.QtCore import Qt, Signal

from domain.models import Player
from persistence.team_storage import TeamStorage
from ui_qt.player_form import PlayerForm
from ui_qt.searchable_list_dialog import SearchableListDialog
from ui_qt.theme import heading_label

NUM_PLAYERS = 15

PASSING_STYLE_OPTIONS = ["Short", "Long", "Balanced"]
ATTACKING_FLANKS_OPTIONS = ["Left", "Right", "Both", "Center"]
DEFENSIVE_PRESSURE_OPTIONS = ["High Press", "Balanced", "Sit Back"]
TRAINING_REGIME_OPTIONS = ["Attacking", "Defensive", "Balanced", "Fitness", "Tactical"]
TRAINING_DURATION_OPTIONS = ["Short", "Medium", "Long"]


class LabeledSlider(QWidget):
    """A 0-100 slider with a live percentage label, matching the tactical setting
    controls in the Tkinter version but with a native Qt widget."""

    def __init__(self, initial=50, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setValue(initial)
        self.value_label = QLabel(f"{initial}%")
        self.value_label.setMinimumWidth(45)

        self.slider.valueChanged.connect(lambda v: self.value_label.setText(f"{v}%"))

        layout.addWidget(self.slider)
        layout.addWidget(self.value_label)

    def value(self) -> int:
        return self.slider.value()

    def setValue(self, v: int):
        self.slider.setValue(v)


class TeamInputScreen(QWidget):
    completed = Signal(list, dict, dict)  # players, tactical_settings, match_prep_settings
    back_requested = Signal()

    def __init__(self, team_name: str, show_back_button: bool = False, parent=None):
        super().__init__(parent)
        self.team_name = team_name
        self.storage = TeamStorage()

        layout = QVBoxLayout(self)

        title = heading_label(f"⚽ {team_name}", level=1)
        layout.addWidget(title)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.player_forms = [PlayerForm(i + 1) for i in range(NUM_PLAYERS)]
        for i, form in enumerate(self.player_forms):
            self.tabs.addTab(form, f"Player {i + 1}")

        self.tabs.addTab(self._build_tactics_tab(), "Tactics")
        self.tabs.addTab(self._build_preparation_tab(), "Preparation")

        button_row = QHBoxLayout()
        if show_back_button:
            back_btn = QPushButton("Back")
            back_btn.clicked.connect(self.back_requested.emit)
            button_row.addWidget(back_btn)

        save_btn = QPushButton("Save Team")
        save_btn.clicked.connect(self._on_save_team)
        button_row.addWidget(save_btn)

        load_btn = QPushButton("Load Team")
        load_btn.clicked.connect(self._on_load_team)
        button_row.addWidget(load_btn)

        continue_btn = QPushButton("Confirm and Continue")
        continue_btn.clicked.connect(self._on_continue)
        button_row.addWidget(continue_btn)
        button_row.addStretch()
        layout.addLayout(button_row)

    def _build_tactics_tab(self) -> QWidget:
        widget = QWidget()
        form = QFormLayout(widget)

        self.pressing_intensity = LabeledSlider(50)
        form.addRow("Pressing Intensity:", self.pressing_intensity)

        self.defensive_line_height = LabeledSlider(50)
        form.addRow("Defensive Line Height:", self.defensive_line_height)

        self.attacking_width = LabeledSlider(50)
        form.addRow("Attacking Width:", self.attacking_width)

        self.counter_attack = QCheckBox("Focus on Counter-Attack")
        form.addRow("", self.counter_attack)

        self.passing_style = QComboBox()
        self.passing_style.addItems(PASSING_STYLE_OPTIONS)
        self.passing_style.setCurrentText("Balanced")
        form.addRow("Passing Style:", self.passing_style)

        self.attacking_flanks = QComboBox()
        self.attacking_flanks.addItems(ATTACKING_FLANKS_OPTIONS)
        self.attacking_flanks.setCurrentText("Both")
        form.addRow("Attacking Flanks:", self.attacking_flanks)

        self.defensive_pressure = QComboBox()
        self.defensive_pressure.addItems(DEFENSIVE_PRESSURE_OPTIONS)
        self.defensive_pressure.setCurrentText("Sit Back")
        form.addRow("Defensive Pressure:", self.defensive_pressure)

        self.offside_trap = QCheckBox("Offside Trap")
        form.addRow("", self.offside_trap)

        self.playing_at_home = QCheckBox("Playing at Home (crowd advantage)")
        self.playing_at_home.setToolTip(
            "Gives this team the home-crowd strength bonus. Leave both teams unchecked for a neutral venue."
        )
        form.addRow("", self.playing_at_home)

        return widget

    def _build_preparation_tab(self) -> QWidget:
        widget = QWidget()
        form = QFormLayout(widget)

        self.training_regime = QComboBox()
        self.training_regime.addItems(TRAINING_REGIME_OPTIONS)
        self.training_regime.setCurrentText("Balanced")
        form.addRow("Training Regime:", self.training_regime)

        self.training_duration = QComboBox()
        self.training_duration.addItems(TRAINING_DURATION_OPTIONS)
        self.training_duration.setCurrentText("Medium")
        form.addRow("Training Duration:", self.training_duration)

        self.training_intensity = LabeledSlider(50)
        form.addRow("Training Intensity:", self.training_intensity)

        self.team_chemistry = LabeledSlider(50)
        form.addRow("Team Chemistry:", self.team_chemistry)

        self.player_morale = LabeledSlider(50)
        form.addRow("Player Morale:", self.player_morale)

        return widget

    def get_players(self) -> list:
        """Validate every filled-in player through the same domain.models.Player
        boundary the rest of the app uses. Empty (all-zero, no name) tabs are skipped —
        a coach doesn't have to fill all 15 if they only have 11-13 real players."""
        players = []
        for form in self.player_forms:
            raw = form.to_raw_dict()
            if not raw['name'].strip():
                continue
            player = Player.from_raw_dict(raw)
            players.append(player.to_dict())
        return players

    def get_tactical_settings(self) -> dict:
        return {
            "pressing_intensity": self.pressing_intensity.value(),
            "defensive_line_height": self.defensive_line_height.value(),
            "attacking_width": self.attacking_width.value(),
            "counter_attack": self.counter_attack.isChecked(),
            "passing_style": self.passing_style.currentText(),
            "attacking_flanks": self.attacking_flanks.currentText(),
            "defensive_pressure": self.defensive_pressure.currentText(),
            "offside_trap": self.offside_trap.isChecked(),
            "playing_at_home": self.playing_at_home.isChecked(),
        }

    def get_match_prep_settings(self) -> dict:
        return {
            "training_regime": self.training_regime.currentText(),
            "training_duration": self.training_duration.currentText(),
            "training_intensity": self.training_intensity.value(),
            "team_chemistry": self.team_chemistry.value(),
            "player_morale": self.player_morale.value(),
        }

    def load_players(self, players: list):
        for form, player in zip(self.player_forms, players):
            form.load_from_dict(player)

    def _on_continue(self):
        players = self.get_players()
        if len(players) < 11:
            QMessageBox.critical(self, "Error", "At least 11 players must be entered.")
            return
        self.completed.emit(players, self.get_tactical_settings(), self.get_match_prep_settings())

    def _on_save_team(self):
        name, ok = QInputDialog.getText(self, "Save Team", "Enter team name:", text=self.team_name)
        if not ok or not name.strip():
            return
        name = name.strip()

        # TeamStorage.save_team() overwrites silently (it's just a JSON file write) —
        # confirm first when the name already exists, since this is the natural
        # "Load -> edit fields -> Save under the same name" flow and an accidental
        # overwrite (e.g. a typo landing on another saved team's name) can't be
        # undone. Only asking when the name collides keeps saving a brand-new team
        # a single click, same as before.
        if name in self.storage.list_saved_teams():
            reply = QMessageBox.question(
                self, "Overwrite Team",
                f'A team named "{name}" already exists. Overwrite it?',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

        try:
            self.storage.save_team(name, self.get_players())
            QMessageBox.information(self, "Success", f'Team "{name}" saved successfully.')
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error saving team: {e}")

    def _on_load_team(self):
        teams = self.storage.list_saved_teams()
        if not teams:
            QMessageBox.information(self, "Info", "No teams saved.")
            return
        name, ok = SearchableListDialog.get_item(self, "Load Team", teams)
        if not ok:
            return
        try:
            players = self.storage.load_team(name)
            self.load_players(players)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error loading team: {e}")
