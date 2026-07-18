from ui_qt.formation_layout import assign_positions, FORMATION_LAYOUT


def _make_squad():
    positions = ['DEF', 'DEF', 'DEF', 'DEF', 'MID', 'MID', 'MID', 'MID', 'FWD', 'FWD', 'GK']
    return [{'name': 'Duplicate Name', 'pos': pos} for pos in positions]


def test_all_formations_place_all_eleven_players():
    squad = _make_squad()
    for formation in FORMATION_LAYOUT:
        assignments = assign_positions(squad, formation)
        assert len(assignments) == 11, f"{formation}: expected 11, got {len(assignments)}"


def test_duplicate_player_names_do_not_cause_dropped_players():
    """Regression test: assign_positions used to track 'already placed' by name
    string, so two players sharing a name silently lost one of them from the pitch."""
    squad = _make_squad()  # every player has the exact same name on purpose
    assignments = assign_positions(squad, "4-4-2")
    assert len(assignments) == 11
    # every dict object in the squad should appear exactly once, by identity
    assigned_ids = [id(p) for p, _coord in assignments]
    assert len(set(assigned_ids)) == 11


def test_coordinates_are_within_unit_square():
    squad = _make_squad()
    for player, (x, y) in assign_positions(squad, "4-3-3"):
        assert 0 <= x <= 1
        assert 0 <= y <= 1
