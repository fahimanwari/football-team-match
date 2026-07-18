import pytest

from engine.simulation import calculate_team_strength, calculate_team_strength_breakdown, make_dummy_player


def test_team_strength_is_deterministic(eleven_players, tactics, match_prep):
    """calculate_team_strength has no randomness — same input must give the exact same output."""
    s1 = calculate_team_strength(eleven_players, "4-4-2", tactics, match_prep)
    s2 = calculate_team_strength(eleven_players, "4-4-2", tactics, match_prep)
    assert s1 == s2
    assert s1 > 0


def test_team_strength_empty_squad_returns_zero(tactics, match_prep):
    assert calculate_team_strength([], "4-4-2", tactics, match_prep) == 0.0


def test_stronger_tactics_increase_team_strength(eleven_players, match_prep):
    """Higher pressing/line/width should never produce a lower team strength than the baseline (0.9x-1.1x range)."""
    low = dict(pressing_intensity=0, defensive_line_height=0, attacking_width=0)
    high = dict(pressing_intensity=100, defensive_line_height=100, attacking_width=100)
    s_low = calculate_team_strength(eleven_players, "4-4-2", low, match_prep)
    s_high = calculate_team_strength(eleven_players, "4-4-2", high, match_prep)
    assert s_high > s_low


def test_strength_breakdown_components_multiply_to_final_strength(eleven_players, tactics, match_prep):
    """calculate_team_strength_breakdown exposes player_quality/tactical_modifier/
    prep_modifier separately (Phase 10: post-match transparency), but must still be
    internally consistent — their product is the same final_strength that
    calculate_team_strength (a thin wrapper around this) returns."""
    breakdown = calculate_team_strength_breakdown(eleven_players, "4-4-2", tactics, match_prep)
    expected = (
        breakdown["player_quality"] * breakdown["tactical_modifier"]
        * breakdown["prep_modifier"] * breakdown["home_modifier"]
    )

    assert breakdown["final_strength"] == pytest.approx(expected)
    assert breakdown["final_strength"] == calculate_team_strength(eleven_players, "4-4-2", tactics, match_prep)


def test_strength_breakdown_empty_squad_returns_zeroed_shape(tactics, match_prep):
    breakdown = calculate_team_strength_breakdown([], "4-4-2", tactics, match_prep)
    assert breakdown == {
        "player_quality": 0.0, "tactical_modifier": 1.0, "prep_modifier": 1.0,
        "home_modifier": 1.0, "final_strength": 0.0,
    }


def test_home_advantage_boosts_strength_and_shows_in_breakdown(eleven_players, tactics, match_prep):
    """Playing at home ('playing_at_home' in tactical settings) must multiply the
    final strength by HOME_ADVANTAGE_MODIFIER and expose that factor in its own
    breakdown slot; a neutral venue (flag absent/false) must stay exactly as
    before, so every existing caller is unaffected."""
    from config.simulation_weights import HOME_ADVANTAGE_MODIFIER

    neutral = calculate_team_strength_breakdown(eleven_players, "4-4-2", tactics, match_prep)
    home = calculate_team_strength_breakdown(
        eleven_players, "4-4-2", {**tactics, "playing_at_home": True}, match_prep
    )

    assert neutral["home_modifier"] == 1.0
    assert home["home_modifier"] == HOME_ADVANTAGE_MODIFIER
    assert home["final_strength"] == pytest.approx(neutral["final_strength"] * HOME_ADVANTAGE_MODIFIER)


def test_dummy_player_has_all_required_fields():
    dummy = make_dummy_player("Test Dummy", "DEF")
    for category in ("physical", "technical", "mental", "advanced"):
        assert category in dummy
        assert isinstance(dummy[category], dict)
    assert dummy["name"] == "Test Dummy"
    assert dummy["pos"] == "DEF"
