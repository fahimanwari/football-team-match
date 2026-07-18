import os

from persistence.match_history import MatchHistory


def _match_result(team1_goals=2, team2_goals=1, events=None, optimized=False):
    result = {
        'final_score': {'team1_goals': team1_goals, 'team2_goals': team2_goals},
        'team1_formation': '4-3-3',
        'team2_formation': '4-4-2',
        'match_stats': {
            'team1': {'goals': team1_goals}, 'team2': {'goals': team2_goals},
            'events': events if events is not None else [],
        },
    }
    if optimized:
        result['original_score'] = {'team1_goals': 0, 'team2_goals': 1}
    return result


def test_save_and_list_matches_round_trip(tmp_path):
    history = MatchHistory(db_path=str(tmp_path / "history.db"))

    history.save_match(_match_result(2, 1))
    history.save_match(_match_result(0, 0, optimized=True))

    matches = history.list_matches()
    assert len(matches) == 2
    # Most recent first
    assert matches[0]['optimized'] == 1
    assert matches[1]['team1_goals'] == 2
    assert matches[1]['team2_goals'] == 1
    assert matches[1]['team1_formation'] == '4-3-3'


def test_player_totals_aggregate_goals_and_assists_across_matches(tmp_path):
    history = MatchHistory(db_path=str(tmp_path / "history.db"))

    match1_events = [
        {'minute': 10, 'type': 'shot', 'team': 'team1', 'player': 'Striker',
         'build_up_player': 'Playmaker', 'result': 'goal'},
        {'minute': 60, 'type': 'set_piece', 'team': 'team2', 'player': 'Big Man',
         'build_up_player': 'Crosser', 'result': 'goal'},
    ]
    match2_events = [
        {'minute': 30, 'type': 'shot', 'team': 'team1', 'player': 'Striker',
         'build_up_player': None, 'result': 'goal'},
        {'minute': 40, 'type': 'shot', 'team': 'team1', 'player': 'Striker',
         'build_up_player': 'Playmaker', 'result': 'off_target'},
        {'minute': 70, 'type': 'red_card', 'team': 'team1', 'player': 'Villain'},
    ]
    history.save_match(_match_result(events=match1_events))
    history.save_match(_match_result(events=match2_events))

    totals = {t['player']: t for t in history.player_totals()}

    assert totals['Striker']['goals'] == 2
    assert totals['Striker']['shots'] == 3
    assert totals['Playmaker']['assists'] == 1
    assert totals['Big Man']['set_piece_goals'] == 1
    assert 'Villain' not in totals  # cards don't create shooting rows

    # Top scorer sorts first
    assert history.player_totals()[0]['player'] == 'Striker'


def test_history_survives_reopening_the_database(tmp_path):
    db_path = str(tmp_path / "history.db")
    MatchHistory(db_path=db_path).save_match(_match_result())

    reopened = MatchHistory(db_path=db_path)
    assert len(reopened.list_matches()) == 1
    assert os.path.exists(db_path)
