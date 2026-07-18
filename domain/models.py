"""Domain layer: the canonical, validated shape of a Player and the rules that define it.

This is the innermost layer — it has no dependency on the engine or the UI. Both
`engine/simulation.py` and `ui_qt/` import from here, never the other way around.
"""

import logging
from dataclasses import asdict, dataclass, field
from typing import Dict

logger = logging.getLogger(__name__)

# Validation rules for player attributes — single canonical source. Nothing else
# in the codebase should redefine these ranges.
ATTRIBUTE_RULES = {
    'physical': {
        'speed': {'min': 0, 'max': 100, 'type': 'number'},
        'stamina': {'min': 0, 'max': 100, 'type': 'number'},
        'strength': {'min': 0, 'max': 100, 'type': 'number'},
        'agility': {'min': 0, 'max': 100, 'type': 'number'}
    },
    'technical': {
        'passing': {'min': 0, 'max': 100, 'type': 'number'},
        'shooting': {'min': 0, 'max': 100, 'type': 'number'},
        'dribbling': {'min': 0, 'max': 100, 'type': 'number'},
        'tackling': {'min': 0, 'max': 100, 'type': 'number'},
        'heading': {'min': 0, 'max': 100, 'type': 'number'},
        'ball_control': {'min': 0, 'max': 100, 'type': 'number'},
        'defense': {'min': 0, 'max': 100, 'type': 'number'}
    },
    'mental': {
        'positioning': {'min': 0, 'max': 100, 'type': 'number'},
        'vision': {'min': 0, 'max': 100, 'type': 'number'},
        'decision_making': {'min': 0, 'max': 100, 'type': 'number'},
        'teamwork': {'min': 0, 'max': 100, 'type': 'number'},
        'leadership': {'min': 0, 'max': 100, 'type': 'number'},
        'composure': {'min': 0, 'max': 100, 'type': 'number'}
    },
    'advanced': {
        'work_rate': {'min': 0, 'max': 100, 'type': 'number'},
        'temperament': {'min': 0, 'max': 100, 'type': 'number'},
        'crossing': {'min': 0, 'max': 100, 'type': 'number'},
        'heading': {'min': 0, 'max': 100, 'type': 'number'},
        'positioning_sense': {'min': 0, 'max': 100, 'type': 'number'},
        'aggression': {'min': 0, 'max': 100, 'type': 'number'},
        'experience': {'min': 0, 'max': 100, 'type': 'number'},
        'form': {'min': 0, 'max': 100, 'type': 'number'},
        'injury_risk': {'min': 0, 'max': 100, 'type': 'number'},
        'potential': {'min': 0, 'max': 100, 'type': 'number'}
    }
}


def validate_attribute_value(value, attr_name, category):
    """Validate a single attribute value against its rules."""
    if not value:  # Empty value
        return 0  # Default to 0 for empty values

    try:
        value = int(value)
    except ValueError:
        logger.warning(f"Invalid non-numeric input for {category}.{attr_name}. Defaulting to 0.")
        return 0

    rules = ATTRIBUTE_RULES[category][attr_name]
    if value < rules['min']:
        logger.warning(f"{category}.{attr_name} value {value} below minimum {rules['min']}. Setting to minimum.")
        return rules['min']
    if value > rules['max']:
        logger.warning(f"{category}.{attr_name} value {value} above maximum {rules['max']}. Setting to maximum.")
        return rules['max']
    return value


def safe_int(value, default):
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


# Optional specialist roles per position (FM-style). '' (generic) is always valid —
# every pre-roles squad file and any player the coach doesn't want to pigeonhole
# simply has no role. The engine gives each role a modest, focused effect (see
# engine.simulation.role_attack_modifiers); positions stay the coarse GK/DEF/MID/FWD
# buckets used for formation slots.
PLAYER_ROLES = {
    'GK': [],
    'DEF': ['CB', 'FB'],
    'MID': ['DM', 'CM', 'AM', 'WING'],
    'FWD': ['POACHER', 'TARGET', 'WIDE'],
}


def validate_role(role, pos) -> str:
    """A role is only kept if it's a known specialist role for that position;
    anything else (unknown code, role from a different position after the coach
    changed 'pos', old files with no role) normalizes to '' — generic."""
    if role in PLAYER_ROLES.get(pos, []):
        return role
    return ''


@dataclass
class Player:
    """The validated, canonical shape of a player.

    Construct via `Player.from_raw_dict(...)` (never the bare constructor) so every
    player in the app has gone through the same validation. Call `.to_dict()` to get
    the plain-dict shape that the engine layer and JSON persistence still expect —
    this dataclass is a validation boundary, not (yet) a full replacement for dict
    access throughout the codebase. That's a deliberate, lower-risk choice: engine/
    and ui_qt/'s UI code still read/write dicts exactly as before.
    """
    name: str
    pos: str
    age: int
    number: int
    role: str = ''
    physical: Dict[str, int] = field(default_factory=dict)
    technical: Dict[str, int] = field(default_factory=dict)
    mental: Dict[str, int] = field(default_factory=dict)
    advanced: Dict[str, int] = field(default_factory=dict)
    fitness: int = 100
    form: int = 100
    injury_proneness: int = 50
    discipline: int = 50

    @classmethod
    def from_raw_dict(cls, player_data: dict) -> "Player":
        """Validate all attributes for a player. Ensures all fields are present and int."""
        physical, technical, mental, advanced = {}, {}, {}, {}
        category_targets = {
            'physical': physical, 'technical': technical,
            'mental': mental, 'advanced': advanced,
        }
        for category, target in category_targets.items():
            for attr_name in ATTRIBUTE_RULES[category]:
                value = player_data.get(category, {}).get(attr_name, 0)
                target[attr_name] = validate_attribute_value(value, attr_name, category)

        pos = player_data.get('pos', '')
        return cls(
            name=player_data.get('name', '').strip(),
            pos=pos,
            role=validate_role(player_data.get('role', ''), pos),
            age=safe_int(player_data.get('age', 25), 25),  # Only convert to int, do not clamp
            number=max(1, min(99, safe_int(player_data.get('number', 0), 1))),  # Number between 1-99
            physical=physical,
            technical=technical,
            mental=mental,
            advanced=advanced,
            fitness=safe_int(player_data.get('fitness', 100), 100),
            form=safe_int(player_data.get('form', 100), 100),
            injury_proneness=safe_int(player_data.get('injury_proneness', 50), 50),
            discipline=safe_int(player_data.get('discipline', 50), 50),
        )

    def to_dict(self) -> dict:
        return asdict(self)


def validate_player_data(player_data: dict) -> dict:
    """Backward-compatible entry point used throughout engine/ui_qt — validates
    via the Player dataclass, returns the same plain-dict shape as before."""
    return Player.from_raw_dict(player_data).to_dict()
