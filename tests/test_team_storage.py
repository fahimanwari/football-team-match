import json
import os

import pytest

from domain.models import Player
from persistence.team_storage import TeamStorage


@pytest.fixture
def storage(tmp_path):
    return TeamStorage(team_data_dir=str(tmp_path))


def test_save_then_load_round_trips(storage):
    """save_team/load_team both route through domain.models.Player.from_raw_dict
    (Phase 6, see update-checklist.md) — a minimal partial dict in becomes the full
    validated Player shape out, the same normalization TeamInputScreen.get_players()
    already applies. This is a behavior change from the pre-Phase-6 version (which
    returned whatever raw JSON was on disk byte-for-byte); the assertion here checks
    against the same normalization, not the original partial input."""
    players = [{"name": "Test Player", "pos": "MID", "age": 25, "number": 10}]
    storage.save_team("MyTeam", players)
    expected = [Player.from_raw_dict(players[0]).to_dict()]
    assert storage.load_team("MyTeam") == expected


def test_list_saved_teams_reflects_saves(storage):
    assert storage.list_saved_teams() == []
    storage.save_team("Team A", [])
    storage.save_team("Team B", [])
    assert sorted(storage.list_saved_teams()) == ["Team A", "Team B"]


def test_load_missing_team_raises_file_not_found(storage):
    with pytest.raises(FileNotFoundError):
        storage.load_team("Does Not Exist")


def test_load_team_normalizes_out_of_range_attribute_values(storage):
    """A hand-edited file with an out-of-range attribute value must be clamped by
    the same rules as any other entry point, not silently accepted as-is."""
    players = [{"name": "P", "pos": "DEF", "physical": {"speed": 9999}}]
    storage.save_team("Sketchy Team", players)
    loaded = storage.load_team("Sketchy Team")
    assert loaded[0]["physical"]["speed"] == 100  # clamped to ATTRIBUTE_RULES max


def _write_raw_json(storage, team_name, content):
    path = os.path.join(storage.team_data_dir, f"{team_name}.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def test_load_team_with_corrupted_json_raises_clear_error(storage):
    """Regression coverage for a real gap: a hand-edited or corrupted team file
    used to raise a bare json.JSONDecodeError straight out of load_team, with no
    indication of *which* team file or that it's a JSON problem at all."""
    _write_raw_json(storage, "Corrupted", "{this is not valid json")
    with pytest.raises(ValueError, match="not valid JSON"):
        storage.load_team("Corrupted")


def test_load_team_with_non_list_json_raises_clear_error(storage):
    """A team file must be a JSON array of players — a bare object, string, or
    number must fail here with a specific message instead of crashing deep inside
    a UI form (e.g. zip() silently iterating a string's characters)."""
    _write_raw_json(storage, "NotAList", json.dumps({"name": "oops, not a list"}))
    with pytest.raises(ValueError, match="must be a JSON array"):
        storage.load_team("NotAList")


def test_load_team_with_non_dict_player_raises_clear_error(storage):
    _write_raw_json(storage, "BadPlayer", json.dumps(["not", "a", "dict"]))
    with pytest.raises(ValueError, match="player #1"):
        storage.load_team("BadPlayer")
