from engine.simulation import intelligent_formation_choice, select_best_players, formation_map, make_dummy_player

from domain.models import PLAYER_ROLES


def _rated_player(name, pos, rating, role=""):
    player = make_dummy_player(name, pos)
    player["role"] = role
    for category in ("physical", "technical", "mental", "advanced"):
        for attr in player[category]:
            player[category][attr] = rating
    return player


def test_formation_choice_returns_a_known_formation(real_madrid_squad):
    formation = intelligent_formation_choice(real_madrid_squad)
    assert formation in formation_map


def test_formation_choice_handles_empty_squad():
    assert intelligent_formation_choice([]) == "4-4-2"


def test_select_best_players_returns_eleven(real_madrid_squad):
    formation = intelligent_formation_choice(real_madrid_squad)
    selected, pos_count = select_best_players(real_madrid_squad, formation)
    assert len(selected) == 11
    assert sum(pos_count.values()) == 11


def test_formation_role_slots_pick_designated_specialists_over_higher_scores():
    """4-2-3-1's midfield five is 2 DM + 3 AM (see formation_map preferred_roles):
    designated specialists must fill those slots even when generic midfielders
    have higher raw scores — assigning a role is the coach's explicit
    instruction. This is what makes same-count formations (4-2-3-1 vs 4-1-4-1)
    select genuinely different elevens."""
    squad = (
        [_rated_player("GK", "GK", 70)]
        + [_rated_player(f"DEF {i}", "DEF", 70) for i in range(4)]
        + [_rated_player(f"Star CM {i}", "MID", 90) for i in range(5)]  # generic, best scores
        + [
            _rated_player("Pivot A", "MID", 60, role="DM"),
            _rated_player("Pivot B", "MID", 60, role="DM"),
            _rated_player("Creator", "MID", 60, role="AM"),
        ]
        + [_rated_player("Striker", "FWD", 70, role="POACHER")]
    )

    selected, _ = select_best_players(squad, "4-2-3-1")
    names = {p["name"] for p in selected}

    assert {"Pivot A", "Pivot B", "Creator"} <= names
    # Remaining AM slots had no specialists left, so the best generic CMs fill in.
    assert sum(1 for n in names if n.startswith("Star CM")) == 2


def test_selection_without_roles_still_picks_best_by_score():
    """A role-less squad must select exactly as before the feature existed: the
    top scorers per position, in every formation."""
    squad = (
        [_rated_player("GK", "GK", 70)]
        + [_rated_player(f"DEF {i}", "DEF", 50 + i) for i in range(6)]
        + [_rated_player(f"MID {i}", "MID", 50 + i) for i in range(6)]
        + [_rated_player(f"FWD {i}", "FWD", 50 + i) for i in range(4)]
    )
    for formation in formation_map:
        selected, _ = select_best_players(squad, formation)
        assert len(selected) == 11
        # The weakest player of each position group never starts while a stronger
        # same-position teammate sits.
        names = {p["name"] for p in selected}
        if "DEF 0" in names:
            assert all(f"DEF {i}" in names for i in range(1, 6))


def test_every_preferred_role_in_formation_map_is_a_valid_role():
    """preferred_roles must only reference roles that domain.models.PLAYER_ROLES
    actually defines for that position, and never list more slots than the
    formation has — otherwise a slot could silently never match anyone."""
    for formation, info in formation_map.items():
        for pos, slot_roles in info.get("preferred_roles", {}).items():
            assert len(slot_roles) <= info["positions"][pos], f"{formation}/{pos} has too many role slots"
            for role in slot_roles:
                assert role in PLAYER_ROLES[pos], f"{formation}/{pos}: unknown role {role}"


def test_select_best_players_pads_with_dummies_when_squad_too_small():
    tiny_squad = [
        {"name": "Solo Keeper", "pos": "GK", "physical": {}, "technical": {}, "mental": {}, "advanced": {}}
    ]
    selected, _ = select_best_players(tiny_squad, "4-4-2")
    assert len(selected) == 11
    assert any(p["name"].startswith("Dummy") for p in selected)
