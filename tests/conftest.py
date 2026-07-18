import json
import os

import pytest

FIXTURE_DIR = os.path.join(os.path.dirname(__file__), "..", "team_data")

DEFAULT_TACTICS = {
    "formation": "4-4-2",
    "pressing_intensity": 50,
    "defensive_line_height": 50,
    "attacking_width": 50,
    "counter_attack": False,
    "passing_style": "Balanced",
    "attacking_flanks": "Both",
    "defensive_pressure": "Sit Back",
    "offside_trap": False,
}

DEFAULT_PREP = {
    "training_regime": "Balanced",
    "training_duration": "Medium",
    "training_intensity": 50,
    "team_chemistry": 50,
    "player_morale": 50,
}


@pytest.fixture
def real_madrid_squad():
    with open(os.path.join(FIXTURE_DIR, "realmadred.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def eleven_players(real_madrid_squad):
    return real_madrid_squad[:11]


@pytest.fixture
def tactics():
    return dict(DEFAULT_TACTICS)


@pytest.fixture
def match_prep():
    return dict(DEFAULT_PREP)
