from ui_qt.timeline_widget import format_event


def test_goal_event_formats_scorer_and_assist():
    line = format_event({
        'minute': 52, 'type': 'shot', 'team': 'team1',
        'player': 'Striker', 'build_up_player': 'Playmaker', 'result': 'goal',
    })
    assert "52'" in line
    assert "GOAL" in line
    assert "Striker" in line
    assert "assist: Playmaker" in line


def test_set_piece_and_saved_shot_lines_are_distinct():
    saved = format_event({
        'minute': 10, 'type': 'shot', 'team': 'team2',
        'player': 'A', 'build_up_player': None, 'result': 'on_target',
    })
    set_piece = format_event({
        'minute': 11, 'type': 'set_piece', 'team': 'team2',
        'player': 'B', 'build_up_player': 'C', 'result': 'off_target',
    })
    assert "saved" in saved
    assert "Set piece" in set_piece
    assert "set up by C" in set_piece


def test_substitution_card_and_injury_events_format():
    sub = format_event({
        'minute': 60, 'type': 'substitution', 'team': 'team1',
        'player_out': 'Tired Guy', 'player_in': 'Fresh Guy',
    })
    assert "Fresh Guy on for Tired Guy" in sub

    red = format_event({'minute': 70, 'type': 'red_card', 'team': 'team2', 'player': 'Villain'})
    assert "Villain" in red and "sent off" in red

    injury = format_event({'minute': 30, 'type': 'injury', 'team': 'team1', 'player': 'Unlucky'})
    assert "Unlucky" in injury


def test_unknown_event_type_does_not_raise():
    line = format_event({'minute': 5, 'type': 'weather_delay', 'team': 'team1'})
    assert "5'" in line
