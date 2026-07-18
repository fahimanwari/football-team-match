from engine.simulation import simulate_match
from reporting.advanced_reporting import AdvancedReportingSystem, build_full_report, track_simulation_performance


def _match_stats(team1_shots_on_target=0, team2_shots_on_target=0):
    return {
        'team1': {'shots': 0, 'shots_on_target': team1_shots_on_target, 'goals': 0, 'possession': 50, 'fouls': 0},
        'team2': {'shots': 0, 'shots_on_target': team2_shots_on_target, 'goals': 0, 'possession': 50, 'fouls': 0},
    }


def test_goalkeeper_saves_are_tracked_from_opponent_shots_on_target():
    """Regression test for a real gap: 'saves'/'goals_conceded' were declared in
    every player's stats dict but track_player_performance was never called with
    action_type='saves' anywhere, so a goalkeeper's match rating never reflected
    real save activity — it always fell back to the same flat base as an outfield
    player with zero defensive actions."""
    reporting_system = AdvancedReportingSystem()
    team1 = [{'name': 'Team1 GK', 'pos': 'GK'}, {'name': 'Team1 FWD', 'pos': 'FWD'}]
    team2 = [{'name': 'Team2 GK', 'pos': 'GK'}, {'name': 'Team2 FWD', 'pos': 'FWD'}]
    final_score = {'team1_goals': 1, 'team2_goals': 0}
    match_stats = _match_stats(team1_shots_on_target=2, team2_shots_on_target=5)

    track_simulation_performance(reporting_system, team1, team2, final_score, match_stats)

    # Team1's keeper saved every shot Team2 put on target (5), and conceded Team2's
    # goal tally (0). Team2's keeper saved Team1's 2 on-target shots and conceded
    # Team1's 1 goal.
    assert reporting_system.player_performance['Team1 GK']['saves'] == 5
    assert reporting_system.player_performance['Team1 GK']['goals_conceded'] == 0
    assert reporting_system.player_performance['Team2 GK']['saves'] == 2
    assert reporting_system.player_performance['Team2 GK']['goals_conceded'] == 1


def test_event_timeline_credits_the_real_scorer_not_round_robin():
    """Regression test for the round-robin approximation: without event data,
    goals were distributed across forwards in order, so the first FWD in the list
    got credit for a goal actually scored by someone else entirely. With
    match_stats['events'] present, the real scorer, assister, and key-passer must
    be credited — and the round-robin fallback must not run."""
    reporting_system = AdvancedReportingSystem()
    team1 = [
        {'name': 'Team1 GK', 'pos': 'GK'},
        {'name': 'Playmaker', 'pos': 'MID'},
        {'name': 'First Striker', 'pos': 'FWD'},
        {'name': 'Poacher', 'pos': 'FWD'},
    ]
    team2 = [{'name': 'Team2 GK', 'pos': 'GK'}]
    final_score = {'team1_goals': 1, 'team2_goals': 0}
    match_stats = _match_stats()
    match_stats['events'] = [
        {'minute': 40, 'type': 'shot', 'team': 'team1', 'player': 'Poacher',
         'build_up_player': 'Playmaker', 'result': 'goal'},
        {'minute': 55, 'type': 'shot', 'team': 'team1', 'player': 'First Striker',
         'build_up_player': 'Playmaker', 'result': 'off_target'},
    ]

    track_simulation_performance(reporting_system, team1, team2, final_score, match_stats)

    perf = reporting_system.player_performance
    assert perf['Poacher']['goals'] == 1
    assert perf['Poacher']['shots'] == 1
    assert perf['Playmaker']['assists'] == 1
    assert perf['Playmaker']['key_passes'] == 1
    # Round-robin would have credited the first FWD in the list with the goal.
    assert perf['First Striker']['goals'] == 0
    assert perf['First Striker']['shots'] == 1


def test_missing_goalkeeper_does_not_crash_tracking():
    """A squad with no real GK (e.g. only a dummy outfield placeholder) must not
    raise — saves tracking is skipped for that side rather than erroring."""
    reporting_system = AdvancedReportingSystem()
    team1 = [{'name': 'Team1 DEF', 'pos': 'DEF'}]
    team2 = [{'name': 'Team2 GK', 'pos': 'GK'}]
    final_score = {'team1_goals': 0, 'team2_goals': 0}
    match_stats = _match_stats(team1_shots_on_target=1, team2_shots_on_target=0)

    track_simulation_performance(reporting_system, team1, team2, final_score, match_stats)

    assert 'Team1 DEF' not in reporting_system.player_performance or \
        reporting_system.player_performance.get('Team1 DEF', {}).get('saves', 0) == 0
    assert reporting_system.player_performance['Team2 GK']['saves'] == 1


def test_generate_comprehensive_report_end_to_end(eleven_players, tactics, match_prep):
    """Regression test for a real bug: reporting/advanced_reporting.py's last
    function, analyze_strength_distribution, was truncated mid-expression
    (`return {pos: {'avg': round(sum` with no closing parens) — a genuine
    SyntaxError that made the entire module unimportable. It went unnoticed because
    nothing in the currently-running app actually imports this module yet (app.py
    has its own separate/duplicate inline copy of this reporting logic; the Qt UI
    doesn't use advanced reporting at all — see update-checklist.md Phase 4.9).
    This exercises the full report pipeline end to end against real match data."""
    t1 = {**tactics, "formation": "4-4-2"}
    t2 = {**tactics, "formation": "4-4-2"}
    team1_goals, team2_goals, advice_log, match_stats, _ = simulate_match(
        eleven_players, list(eleven_players), t1, t2, match_prep, match_prep,
    )

    reporting_system = AdvancedReportingSystem()
    track_simulation_performance(
        reporting_system, eleven_players, eleven_players,
        {"team1_goals": team1_goals, "team2_goals": team2_goals}, match_stats,
    )
    report = reporting_system.generate_comprehensive_report(
        "Team 1", "Team 2", eleven_players, eleven_players, t1, t2, match_stats,
        {"team1_goals": team1_goals, "team2_goals": team2_goals}, advice_log,
    )

    assert "formation_analysis" in report
    strength_dist = report["formation_analysis"]["team1"]["strength_distribution"]
    for pos in ("GK", "DEF", "MID", "FWD"):
        assert "avg" in strength_dist[pos]
        assert "count" in strength_dist[pos]


def test_build_full_report_one_call_matches_manual_pipeline(eleven_players, tactics, match_prep):
    """build_full_report (Phase 4.9, see update-checklist.md) must produce the same
    report a caller would get by manually doing new AdvancedReportingSystem() ->
    track_simulation_performance() -> generate_comprehensive_report() — it's a
    convenience wrapper around that exact sequence, not a different code path."""
    t1 = {**tactics, "formation": "4-4-2"}
    t2 = {**tactics, "formation": "4-4-2"}
    team1_goals, team2_goals, advice_log, match_stats, _ = simulate_match(
        eleven_players, list(eleven_players), t1, t2, match_prep, match_prep,
    )
    final_score = {"team1_goals": team1_goals, "team2_goals": team2_goals}

    report = build_full_report(
        "Team 1", "Team 2", eleven_players, eleven_players, t1, t2, final_score, match_stats, advice_log,
    )

    assert set(report.keys()) == {
        "match_summary", "player_performance", "tactical_analysis",
        "key_moments", "statistics_comparison", "coaching_recommendations", "formation_analysis",
    }
    assert report["match_summary"]["score"] == f"Team 1 {team1_goals} - {team2_goals} Team 2"
