"""Qt main window: owns navigation between screens (team1 input -> team2 input -> results).

Originally built as the Qt equivalent of app.py's FootballApp class (a Tkinter UI
retired once this reached full feature parity — see update-checklist.md, Phase 4).
Reuses domain/ and engine/ exactly as-is; only the presentation layer differs.
"""

import threading

from PySide6.QtWidgets import QMainWindow, QStackedWidget, QProgressDialog, QMessageBox
from PySide6.QtCore import Qt, QObject, Signal

from engine.simulation import (
    select_best_players, validate_team_players, intelligent_formation_choice,
    simulate_match, get_player_overall_score,
)
from engine.optimization.ga import run_ga
from engine.optimization.pso import run_pso
from persistence.match_history import MatchHistory
from reporting.match_preview import build_match_preview
from ui_qt.half_time_dialog import HalfTimeDialog
from ui_qt.history_dialog import MatchHistoryDialog
from ui_qt.team_input_screen import TeamInputScreen
from ui_qt.preview_screen import PreviewScreen
from ui_qt.results_screen import ResultsScreen
from ui_qt.workers import CallableWorker


class HalfTimeBridge(QObject):
    """Connects the engine's half_time_callback (invoked on the worker thread) to
    a dialog on the GUI thread. The worker blocks on a threading.Event while the
    queued `reached` signal delivers the half-time info to the main thread; the
    main thread's slot shows the dialog, applies any changes to the live tactics
    dict, then calls resume() to release the worker. The slot must always resume
    (try/finally) — otherwise the simulation thread would wait forever."""

    reached = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._resume_event = threading.Event()

    def callback(self, info: dict):
        # Runs on the worker thread.
        self._resume_event.clear()
        self.reached.emit(info)
        self._resume_event.wait()

    def resume(self):
        self._resume_event.set()


def _run_match(team1_players, team2_players, team1_tactics, team2_tactics, team1_prep, team2_prep,
               half_time_callback=None):
    """Runs on the background thread — prepares each team's best 11 and simulates
    the match. Pure computation, touches no Qt widgets (see ui_qt/workers.py);
    the optional half_time_callback is the one deliberate pause point."""
    team1_starting, _ = select_best_players(team1_players, team1_tactics['formation'])
    team2_starting, _ = select_best_players(team2_players, team2_tactics['formation'])

    # select_best_players returns actual references from team1_players/team2_players
    # (or freshly-made dummy players for shortfalls, which were never in the input
    # squad and so correctly never show up as "bench" here). Diffing by identity —
    # not by name — before validate_team_players replaces everything with fresh
    # validated dicts is what makes engine.simulation.simulate_match's real
    # substitution support (team1_bench/team2_bench) actually have real players to
    # bring on, instead of the advice-only text it used to be limited to.
    team1_bench = validate_team_players(
        [p for p in team1_players if not any(p is s for s in team1_starting)]
    )
    team2_bench = validate_team_players(
        [p for p in team2_players if not any(p is s for s in team2_starting)]
    )
    team1_selected = validate_team_players(team1_starting)
    team2_selected = validate_team_players(team2_starting)

    team1_goals, team2_goals, advice_log, match_stats, _ = simulate_match(
        team1_selected, team2_selected, team1_tactics, team2_tactics, team1_prep, team2_prep,
        team1_bench=team1_bench, team2_bench=team2_bench, half_time_callback=half_time_callback,
    )
    return {
        'team1_selected': team1_selected,
        'team2_selected': team2_selected,
        'team1_formation': team1_tactics['formation'],
        'team2_formation': team2_tactics['formation'],
        'team1_tactics': team1_tactics,
        'team2_tactics': team2_tactics,
        'final_score': {'team1_goals': team1_goals, 'team2_goals': team2_goals},
        'advice_log': advice_log,
        'match_stats': match_stats,
    }


def _run_full_optimization(team1_full_squad, team2_selected, team1_tactics, team2_tactics,
                            team1_prep, team2_prep, original_score):
    """Runs on the background thread: GA picks the best 11 from the full squad,
    then PSO tunes tactics for that lineup, then a final match is simulated with
    both optimizations applied. Same two-stage sequence as the old
    optimize_both_ga_pso, just without any UI touch along the way."""
    best_indices = run_ga(
        team1_full_squad, team2_selected, team1_tactics, team2_tactics, team1_prep, team2_prep,
        simulate_match, intelligent_formation_choice, select_best_players,
    )
    if not best_indices:
        raise RuntimeError("GA optimization failed. Please try again.")
    optimized_lineup = [team1_full_squad[i] for i in best_indices]
    # Same identity-diff approach as _run_match — team2's bench isn't threaded
    # through here yet, since that would need team2's full squad (not just its
    # already-selected 11) passed into this function too; team2_bench stays empty
    # for this optimized-match path until that's wired up.
    team1_bench = validate_team_players(
        [p for p in team1_full_squad if not any(p is s for s in optimized_lineup)]
    )

    best_tactics = run_pso(
        optimized_lineup, team2_selected, team1_prep, team2_prep, team1_tactics, team2_tactics,
        simulate_match, intelligent_formation_choice, get_player_overall_score,
    )
    if not best_tactics:
        raise RuntimeError("PSO optimization failed. Please try again.")

    final_tactics = dict(team1_tactics)
    final_tactics.update(best_tactics)

    team1_goals, team2_goals, advice_log, match_stats, _ = simulate_match(
        optimized_lineup, team2_selected, final_tactics, team2_tactics, team1_prep, team2_prep,
        team1_bench=team1_bench,
    )
    return {
        'team1_selected': optimized_lineup,
        'team2_selected': team2_selected,
        'team1_formation': final_tactics['formation'],
        'team2_formation': team2_tactics['formation'],
        'team1_tactics': final_tactics,
        'team2_tactics': team2_tactics,
        'final_score': {'team1_goals': team1_goals, 'team2_goals': team2_goals},
        'advice_log': advice_log,
        'match_stats': match_stats,
        'original_score': original_score,
        'optimized_tactics': best_tactics,
    }


class FootballAppQt(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Football Simulator")
        self.setMinimumSize(900, 700)
        self.resize(1100, 800)

        self.team1_players = []
        self.team2_players = []
        self.team1_tactical_settings = {}
        self.team2_tactical_settings = {}
        self.team1_match_prep_settings = {}
        self.team2_match_prep_settings = {}
        self.match_result = None
        self._worker = None  # keep a reference so the QThread isn't garbage-collected mid-run
        self.history = MatchHistory()
        self._half_time_bridge = HalfTimeBridge(self)
        self._half_time_bridge.reached.connect(self._on_half_time)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.team1_screen = TeamInputScreen("Team 1", show_back_button=False)
        self.team1_screen.completed.connect(self._on_team1_complete)
        self.stack.addWidget(self.team1_screen)

        self.team2_screen = TeamInputScreen("Team 2", show_back_button=True)
        self.team2_screen.completed.connect(self._on_team2_complete)
        self.team2_screen.back_requested.connect(self._show_team1)
        self.stack.addWidget(self.team2_screen)

        self.preview_screen = PreviewScreen()
        self.preview_screen.back_requested.connect(self._show_team2)
        self.preview_screen.continue_requested.connect(self._run_simulation)
        self.stack.addWidget(self.preview_screen)

        self.results_screen = ResultsScreen()
        self.results_screen.back_requested.connect(self._show_preview)
        self.results_screen.optimize_requested.connect(self._run_full_optimization)
        self.results_screen.history_requested.connect(self._show_history)
        self.stack.addWidget(self.results_screen)

        self._show_team1()

    def _show_team1(self):
        self.stack.setCurrentWidget(self.team1_screen)

    def _show_team2(self):
        self.stack.setCurrentWidget(self.team2_screen)

    def _show_preview(self):
        preview = build_match_preview(
            self.team1_players, self.team2_players,
            self.team1_tactical_settings, self.team2_tactical_settings,
            self.team1_match_prep_settings, self.team2_match_prep_settings,
        )
        self.preview_screen.display_preview(preview)
        self.stack.setCurrentWidget(self.preview_screen)

    def _on_team1_complete(self, players, tactical_settings, match_prep_settings):
        self.team1_players = players
        tactical_settings['formation'] = intelligent_formation_choice(players)
        self.team1_tactical_settings = tactical_settings
        self.team1_match_prep_settings = match_prep_settings
        self.stack.setCurrentWidget(self.team2_screen)

    def _on_team2_complete(self, players, tactical_settings, match_prep_settings):
        self.team2_players = players
        tactical_settings['formation'] = intelligent_formation_choice(players)
        self.team2_tactical_settings = tactical_settings
        self.team2_match_prep_settings = match_prep_settings
        self._show_preview()

    def _run_background(self, message, func, args, on_done, on_error):
        progress = QProgressDialog(message, None, 0, 0, self)
        progress.setWindowTitle("Please wait")
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setCancelButton(None)
        progress.show()
        self._progress = progress  # keep alive

        worker = CallableWorker(func, *args)
        worker.result.connect(on_done)
        worker.error.connect(on_error)
        worker.finished.connect(progress.close)
        worker.start()
        self._worker = worker  # keep alive

    def _run_simulation(self):
        self._run_background(
            "Simulating match...",
            _run_match,
            (self.team1_players, self.team2_players, self.team1_tactical_settings,
             self.team2_tactical_settings, self.team1_match_prep_settings, self.team2_match_prep_settings,
             self._half_time_bridge.callback),
            self._on_simulation_done,
            self._on_simulation_error,
        )

    def _on_half_time(self, info):
        # Runs on the GUI thread while the simulation worker waits at minute 45.
        try:
            dialog = HalfTimeDialog(info['team1_goals'], info['team2_goals'], info['team1_tactics'], self)
            if dialog.exec() == HalfTimeDialog.Accepted:
                dialog.apply_to(info['team1_tactics'])
        finally:
            # The worker must always be released, even if the dialog errors —
            # otherwise the simulation thread waits forever.
            self._half_time_bridge.resume()

    def _on_simulation_done(self, result):
        self.match_result = result
        self._save_to_history(result)
        self.results_screen.display_result(result)
        self.stack.setCurrentWidget(self.results_screen)

    def _save_to_history(self, result):
        # History is a nice-to-have record — a storage hiccup (locked file,
        # read-only disk) must never block showing the match result itself.
        try:
            self.history.save_match(result)
        except Exception as e:
            print(f"[WARNING] Could not save match to history: {e}")

    def _show_history(self):
        MatchHistoryDialog(self.history, self).exec()

    def _on_simulation_error(self, message):
        QMessageBox.critical(self, "Error", f"Error running the simulation: {message}")

    def _run_full_optimization(self):
        if self.match_result is None:
            return
        self._run_background(
            "Optimizing lineup (GA) and tactics (PSO)...",
            _run_full_optimization,
            (self.team1_players, self.match_result['team2_selected'],
             self.team1_tactical_settings, self.team2_tactical_settings,
             self.team1_match_prep_settings, self.team2_match_prep_settings,
             self.match_result['final_score']),
            self._on_optimization_done,
            self._on_optimization_error,
        )

    def _on_optimization_done(self, result):
        self.match_result = result
        self._save_to_history(result)
        self.results_screen.display_result(result, show_optimize_button=False)
        self.stack.setCurrentWidget(self.results_screen)

    def _on_optimization_error(self, message):
        QMessageBox.critical(self, "Error", f"Error running the optimization: {message}")
