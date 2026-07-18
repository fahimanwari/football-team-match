"""Team save/load — UI-agnostic. Raises exceptions on failure instead of showing a
dialog itself, so a caller can catch them and display errors its own way. This
used to be app.py's DataManager (a since-retired Tkinter UI), which called
tkinter.messagebox directly and so couldn't be reused from Qt at all.
"""

import json
import os

from domain.models import Player


class TeamStorage:
    def __init__(self, team_data_dir: str = "team_data"):
        self.team_data_dir = team_data_dir
        os.makedirs(self.team_data_dir, exist_ok=True)

    def save_team(self, team_name: str, players: list) -> None:
        # Normalized through the same domain.models.Player validation boundary as
        # every other entry point (TeamInputScreen.get_players(), the engine's
        # make_dummy_player, ...) — guarantees files on disk are always a canonical,
        # fully-shaped player list, not whatever partial dict a caller happened to
        # pass in. A no-op for the current callers (they already pass validated
        # data), but means load_team() below never has to trust a saved file blindly.
        normalized = self._normalize_players(players, team_name)
        file_path = os.path.join(self.team_data_dir, f"{team_name}.json")
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(normalized, f, ensure_ascii=False, indent=4)

    def load_team(self, team_name: str) -> list:
        file_path = os.path.join(self.team_data_dir, f"{team_name}.json")
        if not os.path.exists(file_path):
            raise FileNotFoundError("Team file not found.")
        with open(file_path, 'r', encoding='utf-8') as f:
            try:
                raw = json.load(f)
            except json.JSONDecodeError as e:
                raise ValueError(f"Team file '{team_name}.json' is not valid JSON: {e}") from e
        return self._normalize_players(raw, team_name)

    def list_saved_teams(self) -> list:
        files = [f for f in os.listdir(self.team_data_dir) if f.endswith(".json")]
        return [os.path.splitext(f)[0] for f in files]

    @staticmethod
    def _normalize_players(raw, team_name: str) -> list:
        """Validates the on-disk/incoming shape and routes every entry through
        Player.from_raw_dict — the same validation boundary the rest of the app
        uses, so a hand-edited or corrupted team file fails here with a clear,
        specific error instead of surfacing as a confusing AttributeError/TypeError
        deep inside a UI form or the simulation engine (see update-checklist.md
        Phase 6)."""
        if not isinstance(raw, list):
            raise ValueError(
                f"Team '{team_name}' must be a JSON array of players, got {type(raw).__name__}."
            )
        players = []
        for i, entry in enumerate(raw):
            if not isinstance(entry, dict):
                raise ValueError(
                    f"Team '{team_name}': player #{i + 1} must be a JSON object, got {type(entry).__name__}."
                )
            players.append(Player.from_raw_dict(entry).to_dict())
        return players
