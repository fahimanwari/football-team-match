"""Pre-match preview data: formation info and opponent analysis for both teams,
built before a match is simulated. UI-agnostic (same pattern as
advanced_reporting.py) — returns plain dicts, no Qt/Tkinter dependency, so both a
UI and tests can use it the same way.

This wires up two engine functions that existed but had zero call sites anywhere
in the codebase (see update-checklist.md Phase 8's dead-code note):
get_formation_info and OppositionAnalyzer. Both were already fully implemented —
they just had no caller.
"""

from engine.simulation import calculate_team_strength_breakdown, get_formation_info, OppositionAnalyzer


def build_match_preview(team1_players, team2_players, team1_tactics, team2_tactics, team1_prep, team2_prep):
    """Returns a dict with, for each team: its formation's info (name/description/
    style/strengths/weaknesses), its strength breakdown (player quality vs. tactical
    vs. preparation modifier), and an analysis of the *opponent* it's about to face
    (playing style, key players, weaknesses, suggested counter-tactics) — everything
    a coach would want to see before committing to kick off, not just a final score
    with no context."""
    analyzer = OppositionAnalyzer()

    team1_formation = team1_tactics.get('formation', '4-4-2')
    team2_formation = team2_tactics.get('formation', '4-4-2')

    return {
        'team1': {
            'formation': get_formation_info(team1_formation),
            'strength': calculate_team_strength_breakdown(team1_players, team1_formation, team1_tactics, team1_prep),
            'opponent_analysis': analyzer.analyze_opponent(team2_players, team2_tactics),
        },
        'team2': {
            'formation': get_formation_info(team2_formation),
            'strength': calculate_team_strength_breakdown(team2_players, team2_formation, team2_tactics, team2_prep),
            'opponent_analysis': analyzer.analyze_opponent(team1_players, team1_tactics),
        },
    }
