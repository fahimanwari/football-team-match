"""Minute-by-minute match timeline — renders simulate_match's structured event
list (match_stats['events']) the way FM/Hattrick/Top Eleven present a match:
every shot, set piece, goal, card, injury, and substitution in chronological
order. Includes a "Replay" mode that reveals events one at a time (a lightweight
take on Top Eleven's live-match feel: the simulation is already finished, only
the presentation is progressive).

format_event() is a pure function kept separate from the widget so tests can pin
the formatting without a QApplication.
"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget
from PySide6.QtCore import QTimer

TEAM_LABEL = {'team1': 'Team 1', 'team2': 'Team 2'}

REPLAY_INTERVAL_MS = 400


def format_event(event: dict) -> str:
    """One human-readable line per timeline event. Unknown types fall back to a
    generic line rather than raising, so a future event type can't break the
    results screen."""
    minute = event.get('minute', '?')
    team = TEAM_LABEL.get(event.get('team'), event.get('team', ''))
    event_type = event.get('type')

    if event_type in ('shot', 'set_piece'):
        prefix = "🎯 Set piece" if event_type == 'set_piece' else "🎯 Shot"
        player = event.get('player', '?')
        build_up = event.get('build_up_player')
        result = event.get('result')
        if result == 'goal':
            line = f"{minute}'  ⚽ GOAL — {team}: {player}"
            if build_up:
                line += f" (assist: {build_up})"
            return line
        outcome = {'on_target': 'on target, saved', 'off_target': 'off target'}.get(result, result)
        line = f"{minute}'  {prefix} — {team}: {player} ({outcome})"
        if build_up:
            line += f", set up by {build_up}"
        return line
    if event_type == 'red_card':
        return f"{minute}'  🟥 Red card — {team}: {event.get('player', '?')} is sent off"
    if event_type == 'injury':
        return f"{minute}'  ⚠️ Injury — {team}: {event.get('player', '?')} can't continue"
    if event_type == 'substitution':
        return (f"{minute}'  🔁 Substitution — {team}: "
                f"{event.get('player_in', '?')} on for {event.get('player_out', '?')}")
    return f"{minute}'  {team}: {event_type}"


class MatchTimelineWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._lines = []
        self._replay_index = 0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        button_row = QHBoxLayout()
        self.replay_btn = QPushButton("▶ Replay match")
        self.replay_btn.clicked.connect(self.start_replay)
        button_row.addWidget(self.replay_btn)

        self.skip_btn = QPushButton("⏭ Show all")
        self.skip_btn.clicked.connect(self.show_all)
        self.skip_btn.setEnabled(False)
        button_row.addWidget(self.skip_btn)
        button_row.addStretch()
        layout.addLayout(button_row)

        self.event_list = QListWidget()
        self.event_list.setMinimumHeight(180)
        layout.addWidget(self.event_list)

        self._timer = QTimer(self)
        self._timer.setInterval(REPLAY_INTERVAL_MS)
        self._timer.timeout.connect(self._reveal_next)

    def set_events(self, events: list):
        self._timer.stop()
        self._lines = [format_event(e) for e in (events or [])]
        self.show_all()
        has_events = bool(self._lines)
        self.replay_btn.setEnabled(has_events)
        if not has_events:
            self.event_list.addItem("No notable events were recorded for this match.")

    def show_all(self):
        self._timer.stop()
        self.skip_btn.setEnabled(False)
        self.replay_btn.setEnabled(bool(self._lines))
        self.event_list.clear()
        for line in self._lines:
            self.event_list.addItem(line)

    def start_replay(self):
        if not self._lines:
            return
        self.event_list.clear()
        self._replay_index = 0
        self.replay_btn.setEnabled(False)
        self.skip_btn.setEnabled(True)
        self._timer.start()

    def _reveal_next(self):
        if self._replay_index >= len(self._lines):
            self.show_all()
            return
        self.event_list.addItem(self._lines[self._replay_index])
        self.event_list.scrollToBottom()
        self._replay_index += 1
