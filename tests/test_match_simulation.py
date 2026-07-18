import random

from engine.simulation import (
    simulate_match, select_best_players, intelligent_formation_choice,
    simulate_shot_event, simulate_set_piece_event, midfield_rating, make_dummy_player,
    role_attack_modifiers, choose_set_piece_pair,
)


def _prepared_11(squad):
    formation = intelligent_formation_choice(squad)
    selected, _ = select_best_players(squad, formation)
    return selected, formation


def test_simulate_match_returns_expected_shape(real_madrid_squad, tactics, match_prep):
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}

    result = simulate_match(team1, team2, t1, t2, match_prep, match_prep)
    assert len(result) == 5
    team1_goals, team2_goals, advice_log, match_stats, reporting_system = result

    assert isinstance(team1_goals, int)
    assert isinstance(team2_goals, int)
    assert team1_goals >= 0 and team2_goals >= 0
    assert isinstance(advice_log, list)
    assert "team1" in match_stats and "team2" in match_stats
    assert match_stats["team1"]["possession"] + match_stats["team2"]["possession"] == 100


def test_simulate_match_is_reproducible_with_fixed_seed(real_madrid_squad, tactics, match_prep):
    """Regression baseline: same seed, same starting player state, must give the
    same score every time. If this test ever fails after a change, the change
    altered simulation behavior — verify that was intentional before accepting it.

    Each call gets its own fresh copy of the lineups: simulate_match mutates player
    dicts in place (fatigue accumulates, is_injured/red_card get set — see Phase 8
    in update-checklist.md), so reusing the same objects across both calls would
    let the first run's leftover fatigue/injuries bleed into the second run's
    *starting* state, which is a different (and not what this test is meant to
    check) source of divergence than "same seed, same fresh input"."""
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}

    random.seed(12345)
    r1 = simulate_match([dict(p) for p in team1], [dict(p) for p in team2], t1, t2, match_prep, match_prep)

    random.seed(12345)
    r2 = simulate_match([dict(p) for p in team1], [dict(p) for p in team2], t1, t2, match_prep, match_prep)

    assert r1[0] == r2[0]  # team1_goals
    assert r1[1] == r2[1]  # team2_goals
    assert r1[3] == r2[3]  # match_stats


def test_injury_or_red_card_actually_removes_player_from_play(real_madrid_squad, tactics, match_prep):
    """Regression test for a real bug: team1_injuries/team1_red_cards counters were
    incremented and logged, but the individual player's is_injured/red_card flag was
    never set on the player dict itself — so the per-possession
    `not p.get('is_injured', False) and not p.get('red_card', False)` filter never
    actually excluded anyone. A sent-off or injured player kept playing for the rest
    of the match. Seed 2 is a fixed seed known to trigger at least one such event
    within 100 possessions for this squad/tactics combination."""
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}

    random.seed(2)
    simulate_match(team1, team2, t1, t2, match_prep, match_prep)

    flagged = [p for p in team1 + team2 if p.get("is_injured") or p.get("red_card")]
    assert flagged, "Expected at least one player to be flagged is_injured/red_card at seed 2"


def test_fatigue_accumulates_during_the_match(real_madrid_squad, tactics, match_prep):
    """Regression test for a real bug: every simulate_*_event function reads
    player.get('fatigue', 0.0) to reduce success probability, but nothing in the
    codebase ever incremented it, so it stayed permanently 0 for the whole match.
    After a full 100-possession match, the players actually involved in build-up
    play should show a nonzero fatigue value."""
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}

    random.seed(12345)
    simulate_match(team1, team2, t1, t2, match_prep, match_prep)

    tired_players = [p for p in team1 + team2 if p.get("fatigue", 0.0) > 0]
    assert tired_players, "Expected at least one player's fatigue to have increased during the match"


def test_strong_goalkeeper_reduces_goal_probability():
    """Regression test for a real gap: simulate_shot_event never consulted the
    opposing goalkeeper's individual attributes — only the aggregate opponent team
    strength — so a world-class keeper and a hopeless one produced identical goal
    odds. A maxed-out keeper should concede meaningfully fewer goals than a
    zero-rated one across many identical shot attempts by the same shooter."""
    shooter = make_dummy_player("Shooter", "FWD")
    shooter["technical"]["shooting"] = 90
    shooter["technical"]["ball_control"] = 90
    shooter["mental"]["composure"] = 90

    weak_gk = make_dummy_player("Weak GK", "GK")
    strong_gk = make_dummy_player("Strong GK", "GK")
    for category, attr in (("technical", "defense"), ("mental", "composure"), ("physical", "agility")):
        strong_gk[category][attr] = 100

    trials = 300
    random.seed(99)
    goals_vs_weak = sum(
        1 for _ in range(trials)
        if simulate_shot_event(shooter, 80, 80, "attacking_third", goalkeeper=weak_gk) == "goal"
    )
    random.seed(99)
    goals_vs_strong = sum(
        1 for _ in range(trials)
        if simulate_shot_event(shooter, 80, 80, "attacking_third", goalkeeper=strong_gk) == "goal"
    )

    assert goals_vs_strong < goals_vs_weak * 0.7


def test_shot_event_without_goalkeeper_matches_previous_behavior():
    """omitting `goalkeeper` must reproduce the pre-fix odds exactly, so every
    existing caller that doesn't pass a keeper stays byte-for-byte unaffected."""
    shooter = make_dummy_player("Shooter", "FWD")
    shooter["technical"]["shooting"] = 60

    random.seed(7)
    with_no_gk = [simulate_shot_event(shooter, 50, 50, "attacking_third") for _ in range(50)]
    random.seed(7)
    with_zero_gk = [
        simulate_shot_event(shooter, 50, 50, "attacking_third", goalkeeper=make_dummy_player("GK", "GK"))
        for _ in range(50)
    ]
    assert with_no_gk == with_zero_gk


def test_substitution_with_a_real_bench_actually_swaps_a_player(real_madrid_squad, tactics, match_prep):
    """Regression test for a real bug: make_substitution() only ever produced an
    advice-log string; it never mutated the actual lineup, and simulate_match had no
    way to receive real bench players at all (it only ever got the already-narrowed
    starting 11). A "substitution" changed nothing about who was actually playing.
    Seed 13 is a fixed seed known to trigger at least one real swap within 100
    possessions for this squad/tactics/bench combination."""
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}
    bench = [dict(p) for p in real_madrid_squad[11:]]
    assert bench, "fixture squad must have bench players beyond the starting 11"

    before_names = {p["name"] for p in team1}

    random.seed(13)
    _, _, _, match_stats, _ = simulate_match(team1, team2, t1, t2, match_prep, match_prep, team1_bench=bench, team2_bench=[])

    after_names = {p["name"] for p in team1}
    assert after_names != before_names, "Expected at least one real substitution to change team1's lineup"
    assert len(team1) == 11, "Squad size must stay at 11 after a swap (one out, one in)"

    # The swap must also be recorded structurally in the event timeline, naming
    # the players actually involved, and counted in the 'subs' stat.
    sub_events = [e for e in match_stats["events"] if e["type"] == "substitution" and e["team"] == "team1"]
    assert sub_events, "Expected a structured substitution event in match_stats['events']"
    assert match_stats["team1"]["subs"] == len(sub_events)
    for event in sub_events:
        assert event["player_in"] in after_names
        assert event["player_out"] in before_names


def test_match_events_are_recorded_with_real_actors(real_madrid_squad, tactics, match_prep):
    """Regression test for a real gap vs. FM-style engines: simulate_match knew the
    actual shooter of every shot but threw that information away, so reporting had
    to guess (round-robin credit across forwards). The structured event timeline in
    match_stats['events'] must name real on-pitch players and its goal events must
    agree exactly with the final score."""
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}

    random.seed(12345)
    team1_goals, team2_goals, _, match_stats, _ = simulate_match(team1, team2, t1, t2, match_prep, match_prep)

    events = match_stats["events"]
    assert events, "Expected a non-empty event timeline for a full match"

    goal_events_team1 = [e for e in events if e["type"] == "shot" and e["result"] == "goal" and e["team"] == "team1"]
    goal_events_team2 = [e for e in events if e["type"] == "shot" and e["result"] == "goal" and e["team"] == "team2"]
    assert len(goal_events_team1) == team1_goals
    assert len(goal_events_team2) == team2_goals

    valid_names = {p["name"] for p in team1 + team2}
    for event in events:
        assert 1 <= event["minute"] <= 100
        if event["type"] == "substitution":
            assert event["player_in"] and event["player_out"]
        else:
            assert event["player"] in valid_names


def test_advice_log_is_chronological(real_madrid_squad, tactics, match_prep):
    """Regression test for the post-hoc advice bug: minute-15/30/45/60/75 advice
    (and substitutions) used to be generated *after* the possession loop from the
    full-time score, so the log showed all goals first and all advice afterwards —
    and a minute-60 substitution could never affect play. Now every timestamped
    line must appear in match order."""
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}

    random.seed(12345)
    _, _, advice_log, _, _ = simulate_match(team1, team2, t1, t2, match_prep, match_prep)

    import re
    minutes = []
    for line in advice_log:
        if line.startswith("📊 Final Match Analysis:"):
            break
        match = re.search(r"Minute (\d+)", line)
        if match:
            minutes.append(int(match.group(1)))

    assert minutes, "Expected timestamped lines in the advice log"
    assert minutes == sorted(minutes), f"Advice log is not chronological: {minutes}"


def _uniform_squad(rating, mid_rating):
    """11 players all rated `rating`, except midfielders rated `mid_rating`."""
    positions = ["GK"] + ["DEF"] * 4 + ["MID"] * 4 + ["FWD"] * 2
    squad = []
    for i, pos in enumerate(positions):
        p = make_dummy_player(f"{pos} {i}", pos)
        value = mid_rating if pos == "MID" else rating
        for category in ("physical", "technical", "mental", "advanced"):
            for attr in p[category]:
                p[category][attr] = value
        squad.append(p)
    return squad


def test_stronger_midfield_wins_the_possession_battle(tactics, match_prep):
    """Hattrick-style midfield battle: possession must be driven by the two
    midfields' ratings, not the whole-team average — previously a team's
    goalkeeper/defense quality bought it midfield possession, which no serious
    engine (FM, Hattrick) models that way. Identical squads except for midfield
    quality must show a clear possession edge for the stronger midfield across
    several matches."""
    t = {**tactics, "formation": "4-4-2"}
    possession_totals = 0
    matches = 5
    for seed in range(matches):
        team1 = _uniform_squad(60, 90)  # strong midfield
        team2 = _uniform_squad(60, 30)  # weak midfield
        random.seed(seed)
        _, _, _, match_stats, _ = simulate_match(team1, team2, dict(t), dict(t), match_prep, match_prep)
        possession_totals += match_stats["team1"]["possession"]

    average_possession = possession_totals / matches
    assert average_possession > 52, f"Expected the stronger midfield to average >52% possession, got {average_possession}"


def test_midfield_rating_ignores_unfit_players_and_falls_back_without_mids():
    squad = _uniform_squad(60, 90)
    baseline = midfield_rating(squad)

    for p in squad:
        if p["pos"] == "MID":
            p["red_card"] = True
    fallback = midfield_rating(squad)

    assert baseline > fallback > 0  # falls back to the (weaker) rest of the team
    assert midfield_rating([]) == 0.0


def test_strong_aerial_targets_convert_more_set_pieces():
    """Set pieces must actually consult the delivery (crossing) and aerial
    (heading) attributes — the attributes open play barely uses. A dominant
    taker/target pair should score clearly more often than a hopeless one over
    many attempts, and a set-piece goal must respect the defending keeper."""
    strong_taker = make_dummy_player("Taker", "MID")
    strong_taker["advanced"]["crossing"] = 90
    strong_taker["technical"]["passing"] = 85
    strong_target = make_dummy_player("Target", "DEF")
    strong_target["technical"]["heading"] = 90
    strong_target["advanced"]["positioning_sense"] = 85
    strong_target["physical"]["strength"] = 85

    weak_taker = make_dummy_player("Weak Taker", "MID")
    weak_target = make_dummy_player("Weak Target", "DEF")
    keeper = make_dummy_player("GK", "GK")

    trials = 400
    random.seed(21)
    strong_goals = sum(
        1 for _ in range(trials)
        if simulate_set_piece_event(strong_taker, strong_target, goalkeeper=keeper) == "goal"
    )
    random.seed(21)
    weak_goals = sum(
        1 for _ in range(trials)
        if simulate_set_piece_event(weak_taker, weak_target, goalkeeper=keeper) == "goal"
    )

    assert strong_goals > weak_goals
    assert weak_goals == 0  # zero-rated delivery and finishing can't score


def test_set_piece_goals_are_counted_in_the_final_score(real_madrid_squad, tactics, match_prep):
    """A set-piece goal must show up everywhere a normal goal does: the returned
    score, match_stats goals, and the event timeline — no double-booking and no
    forgotten counter. Verified structurally: for every match, goal events
    (open play + set piece) must equal the returned score exactly."""
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}

    for seed in range(5):
        fresh1 = [dict(p) for p in team1]
        fresh2 = [dict(p) for p in team2]
        random.seed(seed)
        g1, g2, _, match_stats, _ = simulate_match(fresh1, fresh2, t1, t2, match_prep, match_prep)
        goal_events_1 = [e for e in match_stats["events"] if e["team"] == "team1" and e.get("result") == "goal"]
        goal_events_2 = [e for e in match_stats["events"] if e["team"] == "team2" and e.get("result") == "goal"]
        assert len(goal_events_1) == g1 == match_stats["team1"]["goals"]
        assert len(goal_events_2) == g2 == match_stats["team2"]["goals"]


def test_half_time_callback_pauses_with_live_score_and_live_tactics(real_madrid_squad, tactics, match_prep):
    """The half-time callback must fire exactly once, report the score as it
    stands at minute 45 (not full-time), and hand over the *live* tactics dicts —
    mutating them must be visible to the engine for the second half (that's the
    documented contract the Qt half-time dialog relies on)."""
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}

    calls = []

    def half_time(info):
        calls.append(dict(info))
        info['team1_tactics']['pressing_intensity'] = 95  # coach reacts at the break

    random.seed(12345)
    _, _, advice_log, match_stats, _ = simulate_match(
        team1, team2, t1, t2, match_prep, match_prep, half_time_callback=half_time,
    )

    assert len(calls) == 1
    info = calls[0]
    assert info['minute'] == 45
    first_half_goals = [e for e in match_stats['events']
                        if e['team'] == 'team1' and e.get('result') == 'goal' and e['minute'] <= 45]
    assert info['team1_goals'] == len(first_half_goals)
    assert info['team1_tactics'] is not None

    # The mutation reached the real tactics dict the engine keeps reading.
    assert t1['pressing_intensity'] == 95
    assert any(line.startswith("🟡 Half-time:") for line in advice_log)


def test_no_half_time_callback_means_no_pause_and_unchanged_behavior(real_madrid_squad, tactics, match_prep):
    """Default (no callback) must reproduce the exact same match as before the
    feature existed — the callback adds no RNG draws, so same seed, same result."""
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}

    random.seed(777)
    r1 = simulate_match([dict(p) for p in team1], [dict(p) for p in team2], t1, t2, match_prep, match_prep)
    random.seed(777)
    r2 = simulate_match([dict(p) for p in team1], [dict(p) for p in team2], t1, t2, match_prep, match_prep,
                        half_time_callback=lambda info: None)

    assert r1[0] == r2[0] and r1[1] == r2[1]
    assert r1[3] == r2[3]


def test_role_modifiers_are_neutral_without_roles_and_active_with_them():
    """Squads that never assign roles must behave exactly as before the feature
    existed (all multipliers 1.0); each specialist role must nudge its own lever:
    winger/full-back -> build-up, attacking mid -> shot chance, opposing
    defensive mid -> fewer shots conceded."""
    generic = make_dummy_player("Generic", "MID")
    opponents = [make_dummy_player(f"Opp {i}", "MID") for i in range(3)]

    assert role_attack_modifiers(generic, opponents) == (1.0, 1.0)

    winger = dict(generic, role="WING")
    build_up_mult, _ = role_attack_modifiers(winger, opponents)
    assert build_up_mult > 1.0

    playmaker = dict(generic, role="AM")
    _, shot_mult = role_attack_modifiers(playmaker, opponents)
    assert shot_mult > 1.0

    opponents_with_dm = opponents + [dict(make_dummy_player("Screen", "MID"), role="DM")]
    _, screened_shot_mult = role_attack_modifiers(generic, opponents_with_dm)
    assert screened_shot_mult < 1.0


def test_poacher_converts_more_identical_shots():
    shooter = make_dummy_player("Finisher", "FWD")
    shooter["technical"]["shooting"] = 85
    shooter["technical"]["ball_control"] = 80
    shooter["mental"]["composure"] = 80
    poacher = dict(shooter, role="POACHER")

    trials = 3000
    random.seed(5)
    plain_goals = sum(1 for _ in range(trials) if simulate_shot_event(shooter, 60, 60, "attacking_third") == "goal")
    random.seed(5)
    poacher_goals = sum(1 for _ in range(trials) if simulate_shot_event(poacher, 60, 60, "attacking_third") == "goal")

    assert poacher_goals >= plain_goals
    assert poacher_goals > 0


def test_target_man_is_preferred_for_set_pieces_over_better_header():
    """The designated Target Man attacks set pieces even when a teammate has a
    higher raw heading number — that's the entire point of assigning the role."""
    taker = make_dummy_player("Crosser", "MID")
    taker["advanced"]["crossing"] = 90

    better_header = make_dummy_player("Tall Defender", "DEF")
    better_header["technical"]["heading"] = 95

    target_man = dict(make_dummy_player("Designated Target", "FWD"), role="TARGET")
    target_man["technical"]["heading"] = 70

    chosen_taker, chosen_target = choose_set_piece_pair([taker, better_header, target_man])
    assert chosen_taker is taker
    assert chosen_target is target_man

    # Without a Target Man, the best header wins the duty.
    _, fallback_target = choose_set_piece_pair([taker, better_header, dict(target_man, role="")])
    assert fallback_target is better_header


def test_substitution_without_a_bench_leaves_lineup_unchanged(real_madrid_squad, tactics, match_prep):
    """Default behavior (no bench passed, matching every existing caller today)
    must be unchanged from before this fix: advice-only, no real swap."""
    team1, formation1 = _prepared_11(real_madrid_squad)
    team2, formation2 = _prepared_11(real_madrid_squad)
    t1 = {**tactics, "formation": formation1}
    t2 = {**tactics, "formation": formation2}
    before_names = {p["name"] for p in team1}

    random.seed(13)
    simulate_match(team1, team2, t1, t2, match_prep, match_prep)

    assert {p["name"] for p in team1} == before_names
