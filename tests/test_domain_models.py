from domain.models import Player, validate_player_data, validate_role, ATTRIBUTE_RULES, PLAYER_ROLES


def _raw_player(**overrides):
    raw = {
        "name": "  Test Player  ",
        "pos": "MID",
        "age": "27",
        "number": "10",
        "physical": {"speed": 80, "stamina": 75, "strength": 60, "agility": 70},
        "technical": {"passing": 85, "shooting": 60, "dribbling": 70, "tackling": 50,
                      "heading": 40, "ball_control": 75, "defense": 45},
        "mental": {"positioning": 65, "vision": 80, "decision_making": 70,
                   "teamwork": 75, "leadership": 60, "composure": 65},
        "advanced": {"work_rate": 80, "temperament": 60, "crossing": 55, "heading": 40,
                     "positioning_sense": 70, "aggression": 50, "experience": 60,
                     "form": 70, "injury_risk": 20, "potential": 75},
    }
    raw.update(overrides)
    return raw


def test_player_from_raw_dict_strips_name_and_converts_types():
    player = Player.from_raw_dict(_raw_player())
    assert player.name == "Test Player"
    assert player.age == 27
    assert player.number == 10
    assert player.physical["speed"] == 80


def test_player_clamps_out_of_range_attribute_values():
    raw = _raw_player()
    raw["physical"]["speed"] = 150  # above max
    raw["technical"]["passing"] = -20  # below min
    player = Player.from_raw_dict(raw)
    assert player.physical["speed"] == 100
    assert player.technical["passing"] == 0


def test_player_number_is_clamped_to_1_99():
    player = Player.from_raw_dict(_raw_player(number="500"))
    assert player.number == 99
    player2 = Player.from_raw_dict(_raw_player(number="0"))
    assert player2.number == 1


def test_player_missing_attribute_defaults_to_zero():
    raw = _raw_player()
    del raw["physical"]["speed"]
    player = Player.from_raw_dict(raw)
    assert player.physical["speed"] == 0


def test_player_to_dict_round_trip_matches_all_attribute_rule_categories():
    player = Player.from_raw_dict(_raw_player())
    as_dict = player.to_dict()
    for category in ATTRIBUTE_RULES:
        assert set(as_dict[category].keys()) == set(ATTRIBUTE_RULES[category].keys())


def test_valid_role_for_position_is_kept():
    player = Player.from_raw_dict(_raw_player(role="AM"))  # AM is a MID role
    assert player.role == "AM"
    assert player.to_dict()["role"] == "AM"


def test_role_from_wrong_position_or_unknown_code_normalizes_to_generic():
    assert Player.from_raw_dict(_raw_player(role="POACHER")).role == ""  # FWD role on a MID
    assert Player.from_raw_dict(_raw_player(role="WIZARD")).role == ""   # not a role at all
    assert Player.from_raw_dict(_raw_player()).role == ""                # pre-roles data: no key


def test_every_declared_role_validates_for_its_own_position():
    for pos, roles in PLAYER_ROLES.items():
        for role in roles:
            assert validate_role(role, pos) == role
        assert validate_role("", pos) == ""


def test_validate_player_data_is_backward_compatible_dict_shape():
    """validate_player_data must keep returning a plain dict — every existing
    call site in engine/ui_qt still expects this, not a Player instance."""
    result = validate_player_data(_raw_player())
    assert isinstance(result, dict)
    assert result["name"] == "Test Player"
    assert result["physical"]["speed"] == 80
