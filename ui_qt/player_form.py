"""One player's input form — used as a single tab inside the team input screen.

Fields are generated from domain.models.ATTRIBUTE_RULES instead of hand-written once
per attribute per player (the Tkinter version wrote each of the ~31 fields x 15 players
by hand). QSpinBox enforces its min/max natively, so out-of-range input is impossible
by construction — no separate "validate on submit" pass is needed for range checking
the way app.py's validate_and_proceed() had to do.
"""

from PySide6.QtWidgets import (
    QWidget, QFormLayout, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLineEdit, QComboBox, QSpinBox, QScrollArea,
)

from domain.models import ATTRIBUTE_RULES, PLAYER_ROLES

ATTRIBUTE_LABELS = {
    'physical': {
        'speed': 'Speed', 'stamina': 'Stamina', 'strength': 'Strength', 'agility': 'Agility',
    },
    'technical': {
        'passing': 'Passing', 'shooting': 'Shooting', 'dribbling': 'Dribbling',
        'tackling': 'Tackling', 'heading': 'Heading', 'ball_control': 'Ball Control',
        'defense': 'Defense',
    },
    'mental': {
        'positioning': 'Positioning', 'vision': 'Vision', 'decision_making': 'Decision Making',
        'teamwork': 'Teamwork', 'leadership': 'Leadership', 'composure': 'Composure',
    },
    'advanced': {
        'work_rate': 'Work Rate', 'temperament': 'Temperament', 'crossing': 'Crossing',
        'heading': 'Heading', 'positioning_sense': 'Positioning Sense', 'aggression': 'Aggression',
        'experience': 'Experience', 'form': 'Form', 'injury_risk': 'Injury Risk',
        'potential': 'Potential',
    },
}

CATEGORY_TITLES = {
    'physical': 'Physical', 'technical': 'Technical', 'mental': 'Mental', 'advanced': 'Advanced',
}

POSITIONS = ["DEF", "MID", "FWD", "GK"]

# Human-readable labels for the specialist role codes in domain.models.PLAYER_ROLES.
ROLE_LABELS = {
    '': 'Generic (no specialist role)',
    'CB': 'Centre-back', 'FB': 'Full-back',
    'DM': 'Defensive Midfielder', 'CM': 'Central Midfielder',
    'AM': 'Attacking Midfielder', 'WING': 'Winger',
    'POACHER': 'Poacher', 'TARGET': 'Target Man', 'WIDE': 'Wide Forward',
}


class PlayerForm(QWidget):
    def __init__(self, player_number: int, parent=None):
        super().__init__(parent)
        self.player_number = player_number
        self.attribute_spinboxes = {}  # {category: {attr_name: QSpinBox}}

        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)

        layout.addWidget(self._build_basic_info_group())
        for category in ('physical', 'technical', 'mental', 'advanced'):
            layout.addWidget(self._build_attribute_group(category))
        layout.addStretch()

    def _build_basic_info_group(self) -> QGroupBox:
        group = QGroupBox("Basic Info")
        form = QFormLayout(group)

        self.name_edit = QLineEdit()
        self.name_edit.setToolTip("Player's full name")
        form.addRow("Name:", self.name_edit)

        self.pos_combo = QComboBox()
        self.pos_combo.addItems(POSITIONS)
        self.pos_combo.setToolTip("Playing position")
        form.addRow("Position:", self.pos_combo)

        self.role_combo = QComboBox()
        self.role_combo.setToolTip(
            "Optional specialist role — gives a small, focused edge in the simulation\n"
            "(e.g. a Winger helps build-up, a Poacher finishes better, a Defensive\n"
            "Midfielder screens shots, a Target Man attacks set pieces)."
        )
        self.pos_combo.currentTextChanged.connect(self._update_role_options)
        self._update_role_options(self.pos_combo.currentText())
        form.addRow("Role:", self.role_combo)

        self.age_spin = QSpinBox()
        self.age_spin.setRange(16, 45)
        self.age_spin.setValue(25)
        self.age_spin.setToolTip("Player's age (16 to 45)")
        form.addRow("Age:", self.age_spin)

        self.number_spin = QSpinBox()
        self.number_spin.setRange(1, 99)
        self.number_spin.setValue(self.player_number)
        self.number_spin.setToolTip("Shirt number (1 to 99)")
        form.addRow("Number:", self.number_spin)

        return group

    def _build_attribute_group(self, category: str) -> QGroupBox:
        group = QGroupBox(CATEGORY_TITLES[category])
        form = QFormLayout(group)
        self.attribute_spinboxes[category] = {}

        for attr_name, rules in ATTRIBUTE_RULES[category].items():
            spin = QSpinBox()
            spin.setRange(rules['min'], rules['max'])
            spin.setValue(0)
            label = ATTRIBUTE_LABELS[category][attr_name]
            spin.setToolTip(f"{label} ({rules['min']} to {rules['max']})")
            form.addRow(f"{label}:", spin)
            self.attribute_spinboxes[category][attr_name] = spin

        return group

    def _update_role_options(self, pos: str):
        """Role choices depend on the selected position; switching position resets
        to Generic (the previous role usually doesn't exist for the new position,
        and domain validation would drop it anyway)."""
        self.role_combo.clear()
        self.role_combo.addItem(ROLE_LABELS[''], '')
        for code in PLAYER_ROLES.get(pos, []):
            self.role_combo.addItem(ROLE_LABELS.get(code, code), code)
        self.role_combo.setEnabled(self.role_combo.count() > 1)

    def to_raw_dict(self) -> dict:
        """Shape matches what domain.models.Player.from_raw_dict expects."""
        raw = {
            'name': self.name_edit.text(),
            'pos': self.pos_combo.currentText(),
            'role': self.role_combo.currentData() or '',
            'age': self.age_spin.value(),
            'number': self.number_spin.value(),
        }
        for category, spinboxes in self.attribute_spinboxes.items():
            raw[category] = {attr: spin.value() for attr, spin in spinboxes.items()}
        return raw

    def load_from_dict(self, player: dict):
        self.name_edit.setText(player.get('name', ''))
        pos = player.get('pos', '')
        if pos in POSITIONS:
            self.pos_combo.setCurrentText(pos)
        role_index = self.role_combo.findData(player.get('role', ''))
        self.role_combo.setCurrentIndex(role_index if role_index >= 0 else 0)
        self.age_spin.setValue(player.get('age', 25))
        self.number_spin.setValue(player.get('number', self.player_number))
        for category, spinboxes in self.attribute_spinboxes.items():
            values = player.get(category, {})
            for attr, spin in spinboxes.items():
                if attr in values:
                    spin.setValue(values[attr])
