"""Persistent match history — SQLite, the same direction Openfoot Manager took
instead of scattered JSON files. UI-agnostic like the rest of persistence/:
raises on failure, returns plain dicts, no Qt dependency.

One row per simulated match: score, formations, full match_stats and the event
timeline as JSON. The event timeline is what makes cross-match aggregation
honest — player_totals() sums goals/assists from the *real* per-event
attribution, not a reconstruction.
"""

import json
import os
import sqlite3
from datetime import datetime, timezone

_SCHEMA = """
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    played_at TEXT NOT NULL,
    team1_name TEXT NOT NULL,
    team2_name TEXT NOT NULL,
    team1_goals INTEGER NOT NULL,
    team2_goals INTEGER NOT NULL,
    team1_formation TEXT,
    team2_formation TEXT,
    optimized INTEGER NOT NULL DEFAULT 0,
    match_stats_json TEXT NOT NULL,
    events_json TEXT NOT NULL
)
"""


class MatchHistory:
    def __init__(self, db_path: str = os.path.join("team_data", "match_history.db")):
        directory = os.path.dirname(db_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        self.db_path = db_path
        with self._connect() as conn:
            conn.execute(_SCHEMA)

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def save_match(self, match_result: dict, team1_name: str = "Team 1", team2_name: str = "Team 2") -> int:
        """Stores one simulate_match result dict (the same shape the results
        screen receives). Returns the new row id."""
        score = match_result['final_score']
        match_stats = match_result.get('match_stats') or {}
        events = match_stats.get('events') or []
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO matches (played_at, team1_name, team2_name, team1_goals, team2_goals,"
                " team1_formation, team2_formation, optimized, match_stats_json, events_json)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    team1_name, team2_name,
                    score['team1_goals'], score['team2_goals'],
                    match_result.get('team1_formation'), match_result.get('team2_formation'),
                    1 if match_result.get('original_score') else 0,
                    json.dumps(match_stats, ensure_ascii=False),
                    json.dumps(events, ensure_ascii=False),
                ),
            )
            return cursor.lastrowid

    def list_matches(self, limit: int = 50) -> list:
        """Most recent first: id, timestamp, names, score, formations, optimized flag."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, played_at, team1_name, team2_name, team1_goals, team2_goals,"
                " team1_formation, team2_formation, optimized"
                " FROM matches ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def player_totals(self) -> list:
        """Career/season totals per player across every stored match, aggregated
        from the real event timelines: goals, assists, shots, set-piece goals.
        Sorted by goals, then assists, descending."""
        totals = {}
        with self._connect() as conn:
            rows = conn.execute("SELECT events_json FROM matches").fetchall()
        for row in rows:
            for event in json.loads(row['events_json']):
                event_type = event.get('type')
                if event_type not in ('shot', 'set_piece'):
                    continue
                shooter = event.get('player')
                if not shooter:
                    continue
                stats = totals.setdefault(shooter, {'player': shooter, 'goals': 0, 'assists': 0, 'shots': 0, 'set_piece_goals': 0})
                stats['shots'] += 1
                if event.get('result') == 'goal':
                    stats['goals'] += 1
                    if event_type == 'set_piece':
                        stats['set_piece_goals'] += 1
                    build_up = event.get('build_up_player')
                    if build_up:
                        assist_stats = totals.setdefault(build_up, {'player': build_up, 'goals': 0, 'assists': 0, 'shots': 0, 'set_piece_goals': 0})
                        assist_stats['assists'] += 1
        return sorted(totals.values(), key=lambda s: (s['goals'], s['assists']), reverse=True)
