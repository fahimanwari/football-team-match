import random
import logging

from domain.models import ATTRIBUTE_RULES, validate_attribute_value, safe_int, validate_player_data
from config.simulation_weights import (
    PHYSICAL_ATTRIBUTE_WEIGHTS, PHYSICAL_CATEGORY_WEIGHT,
    TECHNICAL_ATTRIBUTE_WEIGHTS, TECHNICAL_CATEGORY_WEIGHT,
    MENTAL_ATTRIBUTE_WEIGHTS, MENTAL_CATEGORY_WEIGHT,
    ADVANCED_ATTRIBUTE_WEIGHTS, ADVANCED_CATEGORY_WEIGHT,
    FORMATION_STYLE_MODIFIER, SLIDER_MODIFIER_MIN, SLIDER_MODIFIER_MAX,
    HOME_ADVANTAGE_MODIFIER, MIDFIELD_POSSESSION_WEIGHT,
)

logger = logging.getLogger(__name__)

# Minutes at which in-match tactical advice (and, from 60' on, substitutions) are
# generated inside simulate_match's possession loop. One possession ≈ one minute.
ADVICE_MINUTES = (15, 30, 45, 60, 75)


def _stats_snapshot(match_stats: dict, team_key: str, opponent_key: str) -> dict:
    """Copy of one team's running stats with possession expressed as a percentage
    of possessions played so far. The raw 'possession' counter is only normalized
    to a percentage after the final whistle, so in-match advice reading it as a
    percentage (e.g. the "< 45" check) would always misfire early in the match."""
    snapshot = dict(match_stats[team_key])
    total = match_stats[team_key]['possession'] + match_stats[opponent_key]['possession']
    if total > 0:
        snapshot['possession'] = round(100 * match_stats[team_key]['possession'] / total)
    return snapshot


def _weighted_category_score(attributes: dict, weights: dict) -> float:
    """Sum of attributes[k] * weights[k] for each k in weights — the inner
    weighted-average step of the player-score formula, shared by all four
    attribute categories (physical/technical/mental/advanced)."""
    return sum(attributes.get(attr, 0) * weight for attr, weight in weights.items())


def role_attack_modifiers(build_up_player, opponent_players):
    """(build_up_multiplier, shot_multiplier) from specialist player roles
    (domain.models.PLAYER_ROLES) for one attacking move. Every effect is modest
    and role-free players are all 1.0, so squads without roles behave exactly as
    before the roles feature existed:
      - a Winger or Full-back building up stretches play wide  -> easier build-up
      - an Attacking Mid building up creates the shot           -> more shot chance
      - any fit Defensive Mid screening for the opponent        -> fewer shots concede
    The Poacher's finishing bonus lives in simulate_shot_event (it applies to the
    shooter, who is only chosen after the shot chance has already been rolled)."""
    build_up_mult = 1.0
    shot_mult = 1.0
    build_up_role = build_up_player.get('role', '')
    if build_up_role in ('WING', 'FB'):
        build_up_mult *= 1.05
    if build_up_role == 'AM':
        shot_mult *= 1.08
    if any(p.get('role') == 'DM' for p in opponent_players):
        shot_mult *= 0.93
    return build_up_mult, shot_mult


def choose_set_piece_pair(players):
    """(taker, target) for a set piece: best crosser delivers; the designated
    Target Man attacks it if the squad has one (that's the entire point of the
    role), otherwise the best header. Returns (None, None) for an empty list."""
    if not players:
        return None, None
    taker = max(players, key=lambda p: p.get('advanced', {}).get('crossing', 0))
    candidates = [p for p in players if p is not taker]
    if not candidates:
        return taker, taker
    target_men = [p for p in candidates if p.get('role') == 'TARGET']
    pool = target_men or candidates
    target = max(pool, key=lambda p: p.get('technical', {}).get('heading', 0))
    return taker, target


def midfield_rating(players) -> float:
    """Hattrick-style midfield battle number: the average overall score of the
    currently-fit midfielders. Possession is contested in midfield, so this — not
    the whole-team average — drives the per-possession probability in
    simulate_match (a great goalkeeper shouldn't win you the ball in midfield).
    Because get_player_overall_score includes the fatigue modifier and this is
    recomputed every possession, a tiring midfield gradually loses the battle,
    and substitutions/red cards shift it immediately. Falls back to the fit
    whole-team average when a side has no fit midfielder."""
    fit = [p for p in players if not p.get('is_injured', False) and not p.get('red_card', False)]
    mids = [p for p in fit if p.get('pos') == 'MID']
    pool = mids or fit
    if not pool:
        return 0.0
    return sum(get_player_overall_score(p) for p in pool) / len(pool)


def _slider_modifier(value: float) -> float:
    """Maps a 0-100 tactical/preparation slider onto a multiplier in
    [SLIDER_MODIFIER_MIN, SLIDER_MODIFIER_MAX] — see config/simulation_weights.py."""
    span = SLIDER_MODIFIER_MAX - SLIDER_MODIFIER_MIN
    return SLIDER_MODIFIER_MIN + (value / 100.0) * span

# Formation system. Optional "preferred_roles" lists, per position, the specialist
# roles (domain.models.PLAYER_ROLES) each slot ideally wants, in slot order —
# e.g. 4-2-3-1's midfield five is a double pivot (2 DM) behind three creators
# (3 AM). select_best_players fills such a slot with the best player holding that
# exact role, falling back to the best remaining player when the squad has no one
# with it — so squads without roles select exactly as before. This is what makes
# same-count formations (4-2-3-1 vs 4-1-4-1) pick genuinely different elevens.
formation_map = {
    "4-3-3": {
        "positions": {"GK": 1, "DEF": 4, "MID": 3, "FWD": 3},
        "preferred_roles": {"FWD": ["WIDE", "POACHER", "WIDE"]},
        "description": "Attacking system with three forwards",
        "style": "Attacking",
        "strengths": ["Attack", "High Pressure", "Wide Coverage"],
        "weaknesses": ["Central Defense", "Distance Between Lines"]
    },
    "4-4-2": {
        "positions": {"GK": 1, "DEF": 4, "MID": 4, "FWD": 2},
        "preferred_roles": {"MID": ["WING", "CM", "CM", "WING"], "FWD": ["TARGET", "POACHER"]},
        "description": "Balanced system with two forwards",
        "style": "Balanced",
        "strengths": ["Balance", "Central Coverage", "Wing Play"],
        "weaknesses": ["Low Pressure", "Few Forwards"]
    },
    "3-5-2": {
        "positions": {"GK": 1, "DEF": 3, "MID": 5, "FWD": 2},
        "preferred_roles": {"MID": ["WING", "CM", "DM", "CM", "WING"]},
        "description": "System with attacking wing-backs",
        "style": "Attacking",
        "strengths": ["Midfield Control", "Wing Play", "Wide Coverage"],
        "weaknesses": ["Wide Defense", "Distance Between Lines"]
    },
    "4-2-3-1": {
        "positions": {"GK": 1, "DEF": 4, "MID": 5, "FWD": 1},
        "preferred_roles": {"MID": ["DM", "DM", "AM", "AM", "AM"], "FWD": ["POACHER"]},
        "description": "System with attacking midfielder",
        "style": "Attacking",
        "strengths": ["Midfield Control", "Build-up from the Back", "Defensive Coverage"],
        "weaknesses": ["Few Forwards", "Low Pressure"]
    },
    "5-3-2": {
        "positions": {"GK": 1, "DEF": 5, "MID": 3, "FWD": 2},
        "preferred_roles": {"DEF": ["FB", "CB", "CB", "CB", "FB"]},
        "description": "Defensive system with wing-backs",
        "style": "Defensive",
        "strengths": ["Strong Defense", "Flank Coverage", "Counter-Attack"],
        "weaknesses": ["Low Pressure", "Weak midfield control"]
    },
    "4-1-4-1": {
        "positions": {"GK": 1, "DEF": 4, "MID": 5, "FWD": 1},
        "preferred_roles": {"MID": ["DM", "WING", "CM", "CM", "WING"], "FWD": ["TARGET"]},
        "description": "System with defensive midfielder",
        "style": "Defensive",
        "strengths": ["Central Coverage", "Strong Defense", "Game Control"],
        "weaknesses": ["Low Attack", "Few Forwards"]
    },
    "3-4-3": {
        "positions": {"GK": 1, "DEF": 3, "MID": 4, "FWD": 3},
        "preferred_roles": {"FWD": ["WIDE", "POACHER", "WIDE"]},
        "description": "Attacking system with three forwards and three defenders",
        "style": "Attacking",
        "strengths": ["Strong Attack", "Flank Coverage"],
        "weaknesses": ["Weak Defense", "Large gaps in defense"]
    },
    "4-3-2-1": {
        "positions": {"GK": 1, "DEF": 4, "MID": 3, "FWD": 3},
        "preferred_roles": {"FWD": ["WIDE", "WIDE", "POACHER"]},
        "description": "System with two attacking midfielders behind the forward",
        "style": "Balanced",
        "strengths": ["Attack from Deep", "Midfield Control"],
        "weaknesses": ["Few Forwards", "Low Pressure"]
    }
}

def _fill_position_slots(candidates, count, slot_roles):
    """Fill `count` slots from `candidates` (already sorted best-first). With no
    role preferences this is simply the top `count` by score. With preferences,
    each slot takes the best candidate holding that exact specialist role —
    assigning a role is the coach's explicit instruction, so a designated DM
    fills a DM slot ahead of a higher-scored generic midfielder — falling back
    to the best remaining candidate when nobody has the role."""
    if not slot_roles:
        return candidates[:count]
    chosen = []
    remaining = list(candidates)
    for slot_index in range(count):
        if not remaining:
            break
        wanted = slot_roles[slot_index] if slot_index < len(slot_roles) else None
        pick = None
        if wanted:
            pick = next((p for p in remaining if p.get("role") == wanted), None)
        if pick is None:
            pick = remaining[0]
        chosen.append(pick)
        remaining.remove(pick)
    return chosen


def select_best_players(players, formation):
    formation_info = formation_map[formation]
    pos_count = formation_info["positions"]
    preferred_roles = formation_info.get("preferred_roles", {})
    selected = []
    used_names = set()
    # Sort players by position and overall score
    for pos, count in pos_count.items():
        filtered = [p for p in players if p["pos"] == pos and p["name"] not in used_names]
        filtered.sort(key=lambda x: get_player_overall_score(x), reverse=True)
        # Select best players for this position, honoring the formation's
        # specialist-role slots (see formation_map's preferred_roles comment).
        for p in _fill_position_slots(filtered, count, preferred_roles.get(pos)):
            selected.append(p)
            used_names.add(p["name"])
        # If not enough players for this position, fill with dummy players
        if len(filtered) < count:
            for i in range(count - len(filtered)):
                dummy_name = f"Dummy {pos} {i+1}"
                selected.append(make_dummy_player(dummy_name, pos))
    return selected, pos_count

def intelligent_formation_choice(players):
    defenders = [p for p in players if p["pos"] == "DEF"]
    midfielders = [p for p in players if p["pos"] == "MID"]
    forwards = [p for p in players if p["pos"] == "FWD"]

    # FIXED: Protect against division by zero in average calculations
    avg_df = sum(get_player_overall_score(p) for p in defenders)/len(defenders) if defenders else 0
    avg_mf = sum(get_player_overall_score(p) for p in midfielders)/len(midfielders) if midfielders else 0
    avg_fw = sum(get_player_overall_score(p) for p in forwards)/len(forwards) if forwards else 0

    # FIXED: Protect against division by zero in ratio calculations
    total_players = len(players)
    if total_players == 0:
        print("[ERROR] intelligent_formation_choice - No players provided")
        return "4-4-2"  # Default formation
    
    df_ratio = len(defenders) / total_players
    mf_ratio = len(midfielders) / total_players
    fw_ratio = len(forwards) / total_players

    # Choose formation based on team characteristics
    if avg_fw > avg_df and avg_fw > avg_mf and fw_ratio >= 0.2:
        return "4-3-3"  # Attacking formation
    elif avg_df > avg_mf and avg_df > avg_fw and df_ratio >= 0.3:
        return "5-3-2"  # Defensive formation
    elif avg_mf > avg_df and avg_mf > avg_fw and mf_ratio >= 0.4:
        return "4-2-3-1"  # Midfield control
    elif df_ratio >= 0.3 and mf_ratio >= 0.3:
        return "4-4-2"  # Balanced formation
    elif df_ratio >= 0.25 and mf_ratio >= 0.4:
        return "3-5-2"  # Wing play
    elif df_ratio >= 0.3 and fw_ratio >= 0.15:
        return "4-1-4-1"  # Defensive midfield
    elif df_ratio >= 0.2 and fw_ratio >= 0.2:
        return "3-4-3"  # Attacking wing play
    else:
        return "4-3-2-1"  # Default formation

def get_formation_info(formation):
    info = formation_map.get(formation, formation_map["4-3-3"])
    return {
        "name": formation,
        "description": info["description"],
        "style": info["style"],
        "strengths": info["strengths"],
        "weaknesses": info["weaknesses"]
    }

def calculate_team_strength_breakdown(players, formation, tactical_settings, match_prep_settings, _debug_context=None):
    """Same computation as calculate_team_strength(), but returns the intermediate
    factors (player quality vs. tactical modifier vs. preparation modifier) instead
    of collapsing straight to the final number — lets a UI show *why* a team's
    strength ended up where it did (e.g. "strong squad, but tactics dragged you
    down"), inspired by Hattrick's per-sector rating transparency (see
    update-checklist.md Phase 10). calculate_team_strength() is a thin wrapper
    around this that returns only ['final_strength'], so the formula itself still
    has exactly one place it's written."""
    empty_breakdown = {'player_quality': 0.0, 'tactical_modifier': 1.0, 'prep_modifier': 1.0, 'home_modifier': 1.0, 'final_strength': 0.0}
    if _debug_context is not None:
        _debug_context['call_count'] = _debug_context.get('call_count', 0) + 1
        # All debug prints removed for performance
    if not players or len(players) == 0:
        logger.debug("calculate_team_strength - No players provided")
        return dict(empty_breakdown)
    total_strength = 0.0
    player_count = 0
    for i, player in enumerate(players):
        try:
            if not isinstance(player, dict):
                print(f"[ERROR] Player {i} is not a dictionary: {type(player)}")
                continue
            if 'physical' not in player or not isinstance(player['physical'], dict):
                print(f"[ERROR] Player {i} missing or invalid 'physical' attribute")
                continue
            if 'technical' not in player or not isinstance(player['technical'], dict):
                print(f"[ERROR] Player {i} missing or invalid 'technical' attribute")
                continue
            if 'mental' not in player or not isinstance(player['mental'], dict):
                print(f"[ERROR] Player {i} missing or invalid 'mental' attribute")
                continue
            if 'advanced' not in player or not isinstance(player['advanced'], dict):
                print(f"[ERROR] Player {i} missing or invalid 'advanced' attribute")
                continue
            # Single source of truth: get_player_overall_score applies the exact same
            # weighted physical/technical/mental/advanced formula (plus fitness/form/
            # fatigue modifiers) as this loop used to duplicate inline. Two independent
            # copies of the same weights meant a change to one could silently drift out
            # of sync with the other.
            final_player_strength = get_player_overall_score(player)
            total_strength += final_player_strength
            player_count += 1
        except Exception as e:
            print(f"[ERROR] Error calculating strength for player {i} {player.get('name', 'Unknown')}: {e}")
            print(f"[ERROR] Exception type: {type(e)}")
            import traceback
            print(f"[ERROR] Full traceback:")
            traceback.print_exc()
            continue
    if player_count == 0:
        print("[ERROR] calculate_team_strength - No valid players for team strength calculation")
        print("[ERROR] This should not happen if validate_team_for_simulation was called")
        return dict(empty_breakdown)
    average_strength = total_strength / player_count
    if average_strength <= 0:
        print("[WARNING] calculate_team_strength - Average strength is zero or negative, using minimum value")
        average_strength = 10.0
    tactical_modifier = 1.0
    if formation in formation_map:
        formation_info = formation_map[formation]
        tactical_modifier *= FORMATION_STYLE_MODIFIER.get(formation_info['style'], 1.0)
    pressing_intensity = tactical_settings.get('pressing_intensity', 50)
    tactical_modifier *= _slider_modifier(pressing_intensity)
    defensive_line_height = tactical_settings.get('defensive_line_height', 50)
    tactical_modifier *= _slider_modifier(defensive_line_height)
    attacking_width = tactical_settings.get('attacking_width', 50)
    tactical_modifier *= _slider_modifier(attacking_width)
    prep_modifier = 1.0
    training_intensity = match_prep_settings.get('training_intensity', 50)
    prep_modifier *= _slider_modifier(training_intensity)
    team_chemistry = match_prep_settings.get('team_chemistry', 50)
    prep_modifier *= _slider_modifier(team_chemistry)
    player_morale = match_prep_settings.get('player_morale', 50)
    prep_modifier *= _slider_modifier(player_morale)
    # Home advantage: its own breakdown slot (not folded into tactical_modifier)
    # so the UI can show the crowd's contribution separately from tactics choices.
    home_modifier = HOME_ADVANTAGE_MODIFIER if tactical_settings.get('playing_at_home') else 1.0
    final_team_strength = average_strength * tactical_modifier * prep_modifier * home_modifier
    return {
        'player_quality': average_strength,
        'tactical_modifier': tactical_modifier,
        'prep_modifier': prep_modifier,
        'home_modifier': home_modifier,
        'final_strength': final_team_strength,
    }


def calculate_team_strength(players, formation, tactical_settings, match_prep_settings, _debug_context=None):
    return calculate_team_strength_breakdown(players, formation, tactical_settings, match_prep_settings, _debug_context)['final_strength']

def simulate_match(team1_players, team2_players, team1_tactical_settings, team2_tactical_settings, team1_match_prep_settings, team2_match_prep_settings, team1_bench=None, team2_bench=None, half_time_callback=None):
    # 5th return slot kept for backward compatibility with existing call sites;
    # nothing in the codebase reads it (verified: every caller discards or never
    # dereferences it), so no real reporting object is built here anymore.
    reporting_system = None

    # team1_bench/team2_bench are optional and default to None (an empty bench).
    # ui_qt/main_window.py's _run_match supplies a real bench (see its identity-diff
    # comment); callers that don't — the GA/PSO optimization path, and tests that
    # only ever have the already-narrowed starting 11 in hand — get make_substitution()'s
    # previous advice-only behavior instead. See make_substitution()'s docstring for
    # what changes when a real bench is supplied.
    team1_bench = team1_bench if team1_bench is not None else []
    team2_bench = team2_bench if team2_bench is not None else []

    # Initialize stats
    team1_goals = 0
    team2_goals = 0
    team1_shots = 0
    team2_shots = 0
    team1_shots_on_target = 0
    team2_shots_on_target = 0
    team1_fouls = 0
    team2_fouls = 0
    team1_yellow_cards = 0
    team2_yellow_cards = 0
    team1_red_cards = 0
    team2_red_cards = 0
    team1_injuries = 0
    team2_injuries = 0
    team1_possession = 0
    team2_possession = 0
    advice_log = []
    match_stats = {
        'team1': {'shots': 0, 'shots_on_target': 0, 'goals': 0, 'possession': 0, 'fouls': 0, 'yellow_cards': 0, 'red_cards': 0, 'injuries': 0, 'subs': 0},
        'team2': {'shots': 0, 'shots_on_target': 0, 'goals': 0, 'possession': 0, 'fouls': 0, 'yellow_cards': 0, 'red_cards': 0, 'injuries': 0, 'subs': 0}
    }
    # Structured per-event timeline (shots with the actual shooter/build-up player,
    # red cards, injuries). This is what lets reporting credit goals/assists to the
    # players who really produced them instead of distributing them round-robin
    # across forwards — the per-event attribution FM-style engines do natively.
    match_stats['events'] = []
    # Calculate team strengths. The breakdown (player quality vs. tactical modifier
    # vs. prep modifier) is stashed on match_stats so a UI can show *why* a team's
    # strength ended up where it did, not just the final number — see
    # calculate_team_strength_breakdown()'s docstring.
    team1_breakdown = calculate_team_strength_breakdown(team1_players, team1_tactical_settings.get('formation', '4-4-2'), team1_tactical_settings, team1_match_prep_settings)
    team2_breakdown = calculate_team_strength_breakdown(team2_players, team2_tactical_settings.get('formation', '4-4-2'), team2_tactical_settings, team2_match_prep_settings)
    team1_strength = team1_breakdown['final_strength']
    team2_strength = team2_breakdown['final_strength']
    match_stats['team1']['strength_breakdown'] = team1_breakdown
    match_stats['team2']['strength_breakdown'] = team2_breakdown
    total_strength = team1_strength + team2_strength
    advice_log.append("📋 Initial Tactical Analysis:")
    advice_log.append(f"• Team 1: Strength {team1_strength:.1f}, Formation {team1_tactical_settings.get('formation', '4-4-2')}")
    advice_log.append(f"• Team 2: Strength {team2_strength:.1f}, Formation {team2_tactical_settings.get('formation', '4-4-2')}")

    # Possession-based simulation
    num_possessions = 100
    last_possession_team = 1 if random.random() < 0.5 else 2
    for possession in range(num_possessions):
        minute = possession + 1
        # Half-time break: hand control to the caller with the score as it stands
        # and the live tactics dicts. The callback may mutate either tactics dict
        # in place (that's the contract — the loop reads tactics via .get() every
        # possession, so changes take effect immediately); both teams' strengths
        # are recomputed afterwards so the second half is played under the new
        # settings. FM/Top Eleven-style live tactical adjustment, reduced to the
        # one natural pause football actually has. No callback = no pause, no
        # behavior change at all.
        if minute == 46 and half_time_callback is not None:
            half_time_callback({
                'minute': 45,
                'team1_goals': team1_goals,
                'team2_goals': team2_goals,
                'team1_tactics': team1_tactical_settings,
                'team2_tactics': team2_tactical_settings,
            })
            advice_log.append(f"🟡 Half-time: Team 1 {team1_goals} - {team2_goals} Team 2.")
            team1_strength = calculate_team_strength(team1_players, team1_tactical_settings.get('formation', '4-4-2'), team1_tactical_settings, team1_match_prep_settings)
            team2_strength = calculate_team_strength(team2_players, team2_tactical_settings.get('formation', '4-4-2'), team2_tactical_settings, team2_match_prep_settings)
            total_strength = team1_strength + team2_strength
        # In-match advice and substitutions. These used to be generated *after* the
        # possession loop from the full-time score, which meant a "minute 60"
        # substitution could never influence play and every piece of advice reasoned
        # from a score that didn't exist yet. Interleaved here, advice reads the
        # score as it stands at that minute, and a successful substitution changes
        # team_players for every remaining possession (the live-match behavior
        # FM/Top Eleven-style engines have).
        if minute in ADVICE_MINUTES:
            diff = team1_goals - team2_goals
            advice_log.extend(advanced_tactical_advice(
                minute, diff, team1_tactical_settings, team2_tactical_settings,
                "Team 1", _stats_snapshot(match_stats, 'team1', 'team2'), team1_players))
            advice_log.extend(advanced_tactical_advice(
                minute, -diff, team2_tactical_settings, team1_tactical_settings,
                "Team 2", _stats_snapshot(match_stats, 'team2', 'team1'), team2_players))
            if minute >= 60:
                team1_sub, t1_out, t1_in = make_substitution(team1_players, team1_bench, diff, team1_tactical_settings, team2_tactical_settings)
                team2_sub, t2_out, t2_in = make_substitution(team2_players, team2_bench, -diff, team2_tactical_settings, team1_tactical_settings)
                if "Substitution" in team1_sub:
                    advice_log.append(f"⏱ Minute {minute} - {team1_sub}")
                if "Substitution" in team2_sub:
                    advice_log.append(f"⏱ Minute {minute} - {team2_sub}")
                for team_key, out_p, in_p in (('team1', t1_out, t1_in), ('team2', t2_out, t2_in)):
                    if in_p is not None:
                        match_stats[team_key]['subs'] += 1
                        match_stats['events'].append({
                            'minute': minute, 'type': 'substitution', 'team': team_key,
                            'player_out': out_p['name'], 'player_in': in_p['name'],
                        })
                # A real swap changes who is on the pitch — recompute both working
                # strengths so the remaining possessions are weighted by the new lineups.
                if t1_in is not None or t2_in is not None:
                    team1_strength = calculate_team_strength(team1_players, team1_tactical_settings.get('formation', '4-4-2'), team1_tactical_settings, team1_match_prep_settings)
                    team2_strength = calculate_team_strength(team2_players, team2_tactical_settings.get('formation', '4-4-2'), team2_tactical_settings, team2_match_prep_settings)
                    total_strength = team1_strength + team2_strength
        # Decide which team wins this possession: alternation baseline (slight
        # favor to the team that lost the last one) pulled by the *midfield*
        # battle, Hattrick-style — not the whole-team strength average it used to
        # be, which let a strong goalkeeper/defense "win" midfield possession.
        # Recomputed every possession so fatigue, red cards, and substitutions
        # shift the battle as the match goes on.
        mf1 = midfield_rating(team1_players)
        mf2 = midfield_rating(team2_players)
        mf_total = mf1 + mf2
        mf_share = mf1 / mf_total if mf_total > 0 else 0.5
        mf_pull = MIDFIELD_POSSESSION_WEIGHT * (2 * mf_share - 1)  # 0 when perfectly even
        if last_possession_team == 1:
            prob_team1 = 0.45 + mf_pull
        else:
            prob_team1 = 0.55 + mf_pull
        current_possession = 1 if random.random() < prob_team1 else 2
        last_possession_team = current_possession
        # Track possession
        if current_possession == 1:
            match_stats['team1']['possession'] += 1
        else:
            match_stats['team2']['possession'] += 1
        # Select main player for build-up (midfielder or random)
        if current_possession == 1:
            available_players = [p for p in team1_players if not p.get('is_injured', False) and not p.get('red_card', False)]
            opponent_players = [p for p in team2_players if not p.get('is_injured', False) and not p.get('red_card', False)]
            current_team_tactics = team1_tactical_settings
            opponent_team_tactics = team2_tactical_settings
            current_team_strength = team1_strength
            opponent_team_strength = team2_strength
        else:
            available_players = [p for p in team2_players if not p.get('is_injured', False) and not p.get('red_card', False)]
            opponent_players = [p for p in team1_players if not p.get('is_injured', False) and not p.get('red_card', False)]
            current_team_tactics = team2_tactical_settings
            opponent_team_tactics = team1_tactical_settings
            current_team_strength = team2_strength
            opponent_team_strength = team1_strength
        if not available_players:
            continue
        # Pick a midfielder if possible, else random
        mids = [p for p in available_players if p.get('pos') == 'MID']
        player = random.choice(mids) if mids else random.choice(available_players)
        opponent = random.choice(opponent_players) if opponent_players else player
        apply_fatigue(player)
        if opponent is not player:
            apply_fatigue(opponent)
        # Build-up phase: chance to reach attacking third
        build_up_success = simulate_pass_event(player, opponent, current_team_strength, opponent_team_strength, 'midfield')
        # Tactics: more attacking width/pressing increases build-up chance
        build_up_modifier = 1.0 + 0.002 * (current_team_tactics.get('attacking_width', 50) - 50) + 0.002 * (current_team_tactics.get('pressing_intensity', 50) - 50)
        # --- Counter-attack: if enabled and conditions are right, increase build_up and shot chance ---
        counter_attack_active = current_team_tactics.get('counter_attack', False)
        opponent_pressing_high = opponent_team_tactics.get('pressing_intensity', 50) > 60
        opponent_high_line = opponent_team_tactics.get('defensive_line_height', 50) > 60
        counter_attack_bonus = 1.0
        if counter_attack_active and (opponent_pressing_high or opponent_high_line):
            build_up_modifier *= 1.15  # 15% increase in build-up chance
            counter_attack_bonus = 1.15  # 15% increase in shot chance
        # --- Effect of passing style ---
        passing_style = current_team_tactics.get('passing_style', 'Balanced')
        if passing_style == 'Short':
            build_up_modifier *= 1.08  # short passing slightly increases build-up chance
            counter_attack_bonus *= 0.95  # but slightly weakens counter-attack
        elif passing_style == 'Long':
            build_up_modifier *= 0.95  # long passing slightly decreases build-up chance
            counter_attack_bonus *= 1.08  # but makes counter-attack stronger
        # --- Effect of attacking flanks ---
        attacking_flanks = current_team_tactics.get('attacking_flanks', 'Both')
        if attacking_flanks in ['Left', 'Right']:
            build_up_modifier *= 1.03  # focusing on one side slightly increases attack chance
        elif attacking_flanks == 'Center':
            build_up_modifier *= 1.01  # attacking through the center has a small effect
        # --- Effect of defensive pressure ---
        defensive_pressure = current_team_tactics.get('defensive_pressure', 'Balanced')
        if defensive_pressure == 'High Press':
            build_up_modifier *= 1.05  # high press increases the chance of winning the ball
            foul_prob_bonus = 0.02  # but increases foul risk
        elif defensive_pressure == 'Sit Back':
            build_up_modifier *= 0.97  # sitting back decreases attack chance
            counter_attack_bonus *= 1.05  # but makes counter-attack slightly stronger
            foul_prob_bonus = -0.01  # lower foul risk
        else:
            foul_prob_bonus = 0.0
        # --- Effect of offside trap ---
        offside_trap = current_team_tactics.get('offside_trap', False)
        offside_trap_bonus = 0.0
        if offside_trap and current_team_tactics.get('defensive_line_height', 50) > 60:
            offside_trap_bonus = 0.03  # higher chance of catching offside
            counter_attack_bonus *= 0.97  # but higher counter-attack risk
        # --- Specialist-role effects (domain.models.PLAYER_ROLES) ---
        # All 1.0 for role-less squads, so pre-roles behavior is untouched.
        role_build_up_mult, role_shot_mult = role_attack_modifiers(player, opponent_players)
        build_up_modifier *= role_build_up_mult
        # --- Attack simulation ---
        if random.random() < 0.7 * build_up_modifier and build_up_success:
            shot_chance = (0.08 + 0.001 * (current_team_tactics.get('attacking_width', 50) - 50)) * counter_attack_bonus * role_shot_mult
            if random.random() < shot_chance:
                fwds = [p for p in available_players if p.get('pos') == 'FWD']
                shooter = random.choice(fwds) if fwds else player
                apply_fatigue(shooter, base_amount=0.6)  # a shot attempt is more taxing than a pass
                opponent_gk = next((p for p in opponent_players if p.get('pos') == 'GK'), None)
                shot_result = simulate_shot_event(shooter, current_team_strength, opponent_team_strength, 'attacking_third', goalkeeper=opponent_gk)
                match_stats['events'].append({
                    'minute': minute,
                    'type': 'shot',
                    'team': 'team1' if current_possession == 1 else 'team2',
                    'player': shooter['name'],
                    # The build-up initiator is the assist/key-pass candidate when
                    # they aren't also the one who took the shot.
                    'build_up_player': player['name'] if player is not shooter else None,
                    'result': shot_result,
                })
                if current_possession == 1:
                    team1_shots += 1
                    match_stats['team1']['shots'] += 1
                else:
                    team2_shots += 1
                    match_stats['team2']['shots'] += 1
                if shot_result == 'goal':
                    if current_possession == 1:
                        team1_goals += 1
                        match_stats['team1']['goals'] += 1
                        advice_log.append(f"⚽ Minute {possession+1} - Goal for Team 1 by {shooter['name']}!")
                    else:
                        team2_goals += 1
                        match_stats['team2']['goals'] += 1
                        advice_log.append(f"⚽ Minute {possession+1} - Goal for Team 2 by {shooter['name']}!")
                elif shot_result == 'on_target':
                    if current_possession == 1:
                        team1_shots_on_target += 1
                        match_stats['team1']['shots_on_target'] += 1
                    else:
                        team2_shots_on_target += 1
                        match_stats['team2']['shots_on_target'] += 1
        # --- Effect of defensive pressure and offside trap on fouls and offside ---
        foul_prob = 0.08 + 0.001 * (current_team_tactics.get('pressing_intensity', 50) - 50) + foul_prob_bonus
        if random.random() < foul_prob:
            if current_possession == 1:
                team1_fouls += 1
                match_stats['team1']['fouls'] += 1
            else:
                team2_fouls += 1
                match_stats['team2']['fouls'] += 1
            # Card chance
            card_chance = 0.12
            if random.random() < card_chance:
                if random.random() < 0.85:
                    if current_possession == 1:
                        team1_yellow_cards += 1
                        match_stats['team1']['yellow_cards'] += 1
                    else:
                        team2_yellow_cards += 1
                        match_stats['team2']['yellow_cards'] += 1
                else:
                    if current_possession == 1:
                        team1_red_cards += 1
                        match_stats['team1']['red_cards'] += 1
                    else:
                        team2_red_cards += 1
                        match_stats['team2']['red_cards'] += 1
                    # Mutating the player dict directly (not a copy) so the
                    # `available_players`/`opponent_players` filters at the top of
                    # this loop actually exclude them from later possessions —
                    # previously this flag was never set, so a sent-off player kept
                    # playing for the rest of the match.
                    player['red_card'] = True
                    match_stats['events'].append({
                        'minute': minute, 'type': 'red_card',
                        'team': 'team1' if current_possession == 1 else 'team2',
                        'player': player['name'],
                    })
                    advice_log.append(f"🟥 Minute {minute} - {player['name']} ({'Team 1' if current_possession == 1 else 'Team 2'}) was sent off with a red card!")
            # Injury chance
            injury_chance = 0.01
            if random.random() < injury_chance:
                if current_possession == 1:
                    team1_injuries += 1
                    match_stats['team1']['injuries'] += 1
                else:
                    team2_injuries += 1
                    match_stats['team2']['injuries'] += 1
                player['is_injured'] = True
                match_stats['events'].append({
                    'minute': minute, 'type': 'injury',
                    'team': 'team1' if current_possession == 1 else 'team2',
                    'player': player['name'],
                })
                advice_log.append(f"⚠️ Minute {minute} - {player['name']} ({'Team 1' if current_possession == 1 else 'Team 2'}) was injured and left the match.")
            # Set piece for the fouled side: in this model fouls are committed by
            # the team in possession, so a fraction of them concede a dangerous
            # free kick to the opponent. Best crosser delivers, best header
            # attacks it, and the possessing team's own keeper defends it.
            set_piece_chance = 0.25
            if opponent_players and random.random() < set_piece_chance:
                taker, target = choose_set_piece_pair(opponent_players)
                own_gk = next((p for p in available_players if p.get('pos') == 'GK'), None)
                sp_result = simulate_set_piece_event(taker, target, goalkeeper=own_gk)
                apply_fatigue(target, base_amount=0.5)
                opponent_key = 'team2' if current_possession == 1 else 'team1'
                opponent_label = 'Team 2' if current_possession == 1 else 'Team 1'
                match_stats[opponent_key]['shots'] += 1
                if opponent_key == 'team1':
                    team1_shots += 1
                else:
                    team2_shots += 1
                match_stats['events'].append({
                    'minute': minute, 'type': 'set_piece', 'team': opponent_key,
                    'player': target['name'],
                    'build_up_player': taker['name'] if taker is not target else None,
                    'result': sp_result,
                })
                if sp_result == 'goal':
                    match_stats[opponent_key]['goals'] += 1
                    if opponent_key == 'team1':
                        team1_goals += 1
                    else:
                        team2_goals += 1
                    advice_log.append(f"⚽ Minute {minute} - Set-piece goal for {opponent_label} by {target['name']}!")
                elif sp_result == 'on_target':
                    match_stats[opponent_key]['shots_on_target'] += 1
                    if opponent_key == 'team1':
                        team1_shots_on_target += 1
                    else:
                        team2_shots_on_target += 1
        # --- Offside (only if offside trap is enabled) ---
        if offside_trap_bonus > 0 and random.random() < offside_trap_bonus:
            if current_possession == 1:
                match_stats['team2']['offsides'] = match_stats['team2'].get('offsides', 0) + 1
            else:
                match_stats['team1']['offsides'] = match_stats['team1'].get('offsides', 0) + 1
                
    # Final possession %
    total_poss = match_stats['team1']['possession'] + match_stats['team2']['possession']
    if total_poss > 0:
        match_stats['team1']['possession'] = int(100 * match_stats['team1']['possession'] / total_poss)
        match_stats['team2']['possession'] = 100 - match_stats['team1']['possession']
        
    # Add final match analysis
    advice_log.append("📊 Final Match Analysis:")
    advice_log.append(f"• Final result: Team 1 {team1_goals} - {team2_goals} Team 2")
    advice_log.append(f"• Possession: Team 1 {match_stats['team1']['possession']}% - {match_stats['team2']['possession']}% Team 2")
    advice_log.append(f"• Shots: Team 1 {match_stats['team1']['shots']} ({match_stats['team1']['shots_on_target']} on target) - Team 2 {match_stats['team2']['shots']} ({match_stats['team2']['shots_on_target']} on target)")
    
    # Add tactical recommendations based on final result
    if team1_goals > team2_goals:
        advice_log.append("✅ Team 1 won! Attacking tactics were effective.")
    elif team2_goals > team1_goals:
        advice_log.append("✅ Team 2 won! Solid defense and effective counter-attacks.")
    else:
        advice_log.append("⚖️ Match drawn! Both teams performed evenly.")
        
    print("[MATCH END] Team 1: Shots:", match_stats['team1']['shots'], "On Target:", match_stats['team1']['shots_on_target'], "Goals:", team1_goals, "Injuries:", team1_injuries, "Red Cards:", team1_red_cards, "Available Players:", len([p for p in team1_players if not p.get('is_injured', False) and not p.get('red_card', False)]))
    print("[MATCH END] Team 2: Shots:", match_stats['team2']['shots'], "On Target:", match_stats['team2']['shots_on_target'], "Goals:", team2_goals, "Injuries:", team2_injuries, "Red Cards:", team2_red_cards, "Available Players:", len([p for p in team2_players if not p.get('is_injured', False) and not p.get('red_card', False)]))
    return team1_goals, team2_goals, advice_log, match_stats, reporting_system

def make_substitution(team_players, bench, diff, current_team_tactical_settings, opponent_team_tactical_settings):
    """Pick an out/in swap and, when a real bench is supplied, actually perform it.

    Returns `(message, out_player, in_player)`: the human-readable advice-log line
    plus the two player dicts involved so callers (simulate_match's event timeline)
    can record the swap structurally instead of parsing the message. On any
    no-swap outcome the players are `(None, None)`.

    `team_players` is the master on-field roster list (the same list object used
    throughout simulate_match's possession loop) — on a successful swap it's mutated
    in place, so the substitution has a real effect on the rest of the match instead
    of only appearing as advice-log text. `bench` is the pool of available
    substitutes, also mutated in place (the player brought on is removed from it, the
    player taken off is added to it) so the same substitute can't be used twice.

    If `bench` is empty (callers without a real bench, e.g. the GA/PSO fitness
    path), this returns a "no substitute" message and no swap happens; that
    matches this function's previous fully-cosmetic behavior exactly.
    """
    available = sorted(bench, key=lambda x: get_player_overall_score(x), reverse=True)
    if not available:
        return "No substitute players available.", None, None

    # Only currently-fit players are candidates to be subbed out — matches the
    # is_injured/red_card filtering the rest of simulate_match's possession loop
    # already applies to `available_players` each iteration.
    selected = [p for p in team_players if not p.get('is_injured', False) and not p.get('red_card', False)]
    if not selected:
        return "No eligible players available to substitute out.", None, None

    out_player = None
    in_player = None

    # Determine substitution strategy based on score difference and tactical settings
    if diff < 0: # Losing - generally need to be more attacking
        if current_team_tactical_settings['attacking_width'] < 60: # If current team is playing narrow
            out_player = min([p for p in selected if p['pos'] in ["MID", "DEF"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "FWD"), None)
            if not in_player: # If no FWD available, try an attacking MID
                in_player = next((p for p in available if p['pos'] == "MID" and get_player_overall_score(p) > get_player_overall_score(out_player)), None)
        elif current_team_tactical_settings['pressing_intensity'] < 50: # If current team is not pressing much
            out_player = min([p for p in selected if p['pos'] in ["MID"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "MID" and get_player_overall_score(p) > get_player_overall_score(out_player)), None) # Try to bring in a more energetic midfielder
        else: # Default losing substitution
            out_player = min([p for p in selected if p['pos'] in ["MID", "DEF"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "FWD"), None)

    elif diff > 0: # Winning - generally need to be more defensive or control game
        if current_team_tactical_settings['defensive_line_height'] > 40: # If current team has a high defensive line
            out_player = min([p for p in selected if p['pos'] in ["FWD", "MID"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "DEF"), None)
        elif current_team_tactical_settings['counter_attack'] and opponent_team_tactical_settings['pressing_intensity'] > 60: # If counter-attacking and opponent presses high
            out_player = min([p for p in selected if p['pos'] in ["FWD"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "FWD" and p['physical'].get('speed', 0) > 70), None) # Bring in a fast forward for counter
        else: # Default winning substitution
            out_player = min([p for p in selected if p['pos'] in ["MID", "FWD"]], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "DEF"), None)

    else: # Drawing - try to change the dynamic
        if current_team_tactical_settings['attacking_width'] < 50 and opponent_team_tactical_settings['defensive_line_height'] > 60: # If current team is narrow and opponent has high line
            out_player = min([p for p in selected if p['pos'] == "MID"], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "FWD"), None)
        elif current_team_tactical_settings['pressing_intensity'] < 50 and opponent_team_tactical_settings['attacking_width'] > 60: # If current team is not pressing and opponent is wide
            out_player = min([p for p in selected if p['pos'] == "FWD"], key=lambda x: get_player_overall_score(x), default=None)
            in_player = next((p for p in available if p['pos'] == "MID" and p['technical'].get('defense', 0) > 60), None) # Bring in a more defensive midfielder
        else: # Default drawing substitution
            out_player = min(selected, key=lambda x: get_player_overall_score(x), default=None)
            # out_player can be None if `selected` ends up empty (e.g. every fit
            # player was filtered out) — guard so this doesn't crash on out_player['pos'].
            in_player = next((p for p in available if out_player is not None and p['pos'] == out_player['pos']), None)

    if out_player and in_player:
        # Mutate both lists by identity, not by dict equality/`in` — two players can
        # share identical attribute dicts (e.g. two same-named dummy players), and
        # ui_qt/formation_layout.py already had to fix the exact same class of bug
        # for the same reason (tracking "already placed" by id() instead of name).
        team_players[:] = [p for p in team_players if p is not out_player]
        team_players.append(in_player)
        bench[:] = [p for p in bench if p is not in_player]
        bench.append(out_player)
        return (
            f"🔁 Substitution: {out_player['name']} ({out_player['pos']}) ↔ {in_player['name']} ({in_player['pos']})",
            out_player, in_player,
        )
    return "🔁 Substitution not made. No suitable player found.", None, None

# Global variable to track if get_player_overall_score has been overwritten
_original_get_player_overall_score = None

def get_player_overall_score(player):
    global _original_get_player_overall_score
    if _original_get_player_overall_score is None:
        _original_get_player_overall_score = get_player_overall_score
    elif _original_get_player_overall_score != get_player_overall_score:
        print(f"[ERROR] get_player_overall_score has been overwritten!")
        print(f"[ERROR] Original: {_original_get_player_overall_score}")
        print(f"[ERROR] Current: {get_player_overall_score}")
        print(f"[ERROR] Current type: {type(get_player_overall_score)}")
        raise TypeError("get_player_overall_score function has been overwritten")
    try:
        # Weights live in config/simulation_weights.py — see that module's docstring
        # for the normalization invariants (each category sums to 1.0, and the four
        # CATEGORY_WEIGHTs sum to 1.0).
        physical_score = _weighted_category_score(player['physical'], PHYSICAL_ATTRIBUTE_WEIGHTS) * PHYSICAL_CATEGORY_WEIGHT
        technical_score = _weighted_category_score(player['technical'], TECHNICAL_ATTRIBUTE_WEIGHTS) * TECHNICAL_CATEGORY_WEIGHT
        mental_score = _weighted_category_score(player['mental'], MENTAL_ATTRIBUTE_WEIGHTS) * MENTAL_CATEGORY_WEIGHT
        advanced_score = _weighted_category_score(player['advanced'], ADVANCED_ATTRIBUTE_WEIGHTS) * ADVANCED_CATEGORY_WEIGHT

        # Apply fitness and form modifiers (if applicable, assuming 100 for now or pass them in)
        fitness_modifier = player.get('fitness', 100) / 100
        form_modifier = player.get('form', 100) / 100
        
        # Apply fatigue modifier - NEW
        # Fatigue ranges from 0 to 100. Higher fatigue means lower modifier.
        fatigue_modifier = 1.0 - (player.get('fatigue', 0.0) / 100.0) # 0 fatigue = 1.0 modifier, 100 fatigue = 0.0 modifier
        
        overall_score = (physical_score + technical_score + mental_score + advanced_score) * fitness_modifier * form_modifier * fatigue_modifier
        return overall_score
    except Exception as e:
        print(f"[ERROR] Exception in get_player_overall_score for {player.get('name', 'Unknown')}: {e}")
        print(f"[ERROR] Exception type: {type(e)}")
        import traceback
        print(f"[ERROR] Full traceback:")
        traceback.print_exc()
        raise

# Utility to create a fully validated dummy player

def make_dummy_player(name="Dummy", pos="DEF"):
    player_data = {
        'name': name,
        'pos': pos,
        'age': 25,
        'number': 1,
        'physical': {k: 0 for k in ATTRIBUTE_RULES['physical']},
        'technical': {k: 0 for k in ATTRIBUTE_RULES['technical']},
        'mental': {k: 0 for k in ATTRIBUTE_RULES['mental']},
        'advanced': {k: 0 for k in ATTRIBUTE_RULES['advanced']},
        'fitness': 100,
        'form': 100,
        'injury_proneness': 50,
        'discipline': 50
    }
    return validate_player_data(player_data)

# Utility to validate all players in a team

def validate_team_players(players):
    return [validate_player_data(p) for p in players]

def ensure_prep_settings(settings):
    if not isinstance(settings, dict):
        # print('DEBUG: ensure_prep_settings input:', settings)
        settings = {}
    if 'training_regime' not in settings:
        # print('DEBUG: training_regime missing, setting default')
        settings['training_regime'] = 'Balanced'
    if 'training_duration' not in settings:
        # print('DEBUG: training_duration missing, setting default')
        settings['training_duration'] = 'Medium'
    # print('DEBUG: ensure_prep_settings output:', settings)
    return settings

def apply_fatigue(player, base_amount=0.4):
    """Increment a player's fatigue for one possession's worth of involvement.

    Every simulate_*_event function above already reads player.get('fatigue', 0.0)
    to reduce success probability, but nothing in the codebase ever incremented it —
    fatigue was permanently 0 for the whole match unless a caller pre-populated it
    (none did). Higher stamina blunts the gain (a fit player tires slower); the value
    is capped at 100 to match the 0-100 scale every fatigue-reading formula expects.
    """
    stamina = player.get('physical', {}).get('stamina', 50)
    gain = base_amount * (1.0 - stamina / 150.0)
    player['fatigue'] = min(100.0, player.get('fatigue', 0.0) + gain)


def simulate_pass_event(player, opponent, team_strength, opponent_strength, ball_location):
    # Calculate pass success probability based on player attributes and game state
    pass_success = (
        player['technical'].get('passing', 0) * 0.5 +
        player['technical'].get('ball_control', 0) * 0.3 +
        player['mental'].get('vision', 0) * 0.2
    ) / 100.0

    pass_success *= (1.0 - player.get('fatigue', 0.0) / 100.0)

    # Opponent's defensive attributes affect pass success
    opponent_defense = (
        opponent['technical'].get('defense', 0) * 0.6 +
        opponent['mental'].get('positioning', 0) * 0.4
    ) / 100.0
    pass_success *= (1.0 - opponent_defense * 0.3) # Reduce success by up to 30% based on opponent defense

    # FIXED: Protect against division by zero in strength ratio calculation
    total_strength = team_strength + opponent_strength
    if total_strength > 0:
        strength_ratio = team_strength / total_strength
    else:
        strength_ratio = 0.5  # Neutral value when both teams have zero strength
    pass_success *= (0.8 + 0.4 * strength_ratio)

    return random.random() < pass_success

def _goalkeeper_ability(goalkeeper) -> float:
    """0-1 stopping ability proxy from existing validated attributes
    (defense/composure/agility) — there's no dedicated goalkeeping field in
    ATTRIBUTE_RULES yet. Shared by open-play shots and set pieces."""
    return (
        goalkeeper.get('technical', {}).get('defense', 0) * 0.4 +
        goalkeeper.get('mental', {}).get('composure', 0) * 0.3 +
        goalkeeper.get('physical', {}).get('agility', 0) * 0.3
    ) / 100.0


def simulate_set_piece_event(taker, target, goalkeeper=None):
    """Resolve a dead-ball chance (free-kick/corner-style delivery) awarded after
    a foul. The taker's delivery (crossing/passing) meets the target's aerial
    finishing (heading/positioning sense/strength) — finally giving the crossing
    and heading attributes, which open play barely consults, a real job
    (FM/Hattrick/Top Eleven all model set pieces). Same "goal"/"on_target"/
    "off_target" contract as simulate_shot_event, with the same keeper reduction
    applied to the goal branch."""
    delivery = (
        taker.get('advanced', {}).get('crossing', 0) * 0.6 +
        taker.get('technical', {}).get('passing', 0) * 0.4
    ) / 100.0
    finish = (
        target.get('technical', {}).get('heading', 0) * 0.5 +
        target.get('advanced', {}).get('positioning_sense', 0) * 0.3 +
        target.get('physical', {}).get('strength', 0) * 0.2
    ) / 100.0
    chance_quality = delivery * finish
    chance_quality *= (1.0 - target.get('fatigue', 0.0) / 100.0)

    goal_probability = chance_quality * 0.35
    if goalkeeper is not None:
        goal_probability *= (1.0 - _goalkeeper_ability(goalkeeper) * 0.5)

    if random.random() < goal_probability:
        return "goal"
    elif random.random() < chance_quality * 0.6:
        return "on_target"
    return "off_target"


def simulate_shot_event(player, team_strength, opponent_strength, ball_location, goalkeeper=None):
    # Calculate shot success probability
    shot_success = (
        player['technical'].get('shooting', 0) * 0.5 +
        player['technical'].get('ball_control', 0) * 0.3 +
        player['mental'].get('composure', 0) * 0.2
    ) / 100.0

    shot_success *= (1.0 - player.get('fatigue', 0.0) / 100.0)

    # FIXED: Protect against division by zero in strength ratio calculation
    total_strength = team_strength + opponent_strength
    if total_strength > 0:
        strength_ratio = team_strength / total_strength
    else:
        strength_ratio = 0.5  # Neutral value when both teams have zero strength
    shot_success *= (0.8 + 0.4 * strength_ratio)

    # Determine shot outcome. 30% of successful shots are goals, 70% are on target —
    # split into two independent probability checks below.
    goal_probability = shot_success * 0.3

    # A designated Poacher (domain.models.PLAYER_ROLES) is a finishing specialist:
    # same shot volume, slightly better conversion. Applied here rather than to
    # shot_chance because the shooter is only chosen after that roll.
    if player.get('role') == 'POACHER':
        goal_probability *= 1.06

    # A specific opposing goalkeeper's ability reduces the goal_probability
    # specifically (converting some would-be goals into saves) rather than the
    # shooter's own on-target rate, since keeper quality is about stopping shots
    # that are already on target, not about how well the shooter struck the ball.
    # Previously no goalkeeper was consulted at all — a shot faced the same odds
    # whether the opponent's keeper was excellent or terrible, because only the
    # opponent's whole-team average strength was used, diluting any individual
    # keeper's attributes into 10 other players' worth of noise. There's no
    # dedicated ATTRIBUTE_RULES field for goalkeeping yet, so this reuses existing
    # validated attributes as a proxy (defense/composure/agility) rather than
    # widening the player schema.
    if goalkeeper is not None:
        goal_probability *= (1.0 - _goalkeeper_ability(goalkeeper) * 0.5)  # a maxed-out keeper can roughly halve the goal chance

    if random.random() < goal_probability:
        return "goal"
    elif random.random() < shot_success * 0.7:
        return "on_target"
    else:
        return "off_target"

def validate_player_for_simulation(player):
    """
    Comprehensive validation of a player for simulation.
    Returns (is_valid, error_message)
    """
    if not isinstance(player, dict):
        return False, f"Player is not a dictionary: {type(player)}"
    
    # Check required top-level attributes
    required_attrs = ['name', 'pos', 'physical', 'technical', 'mental', 'advanced']
    for attr in required_attrs:
        if attr not in player:
            return False, f"Player missing required attribute: {attr}"
    
    # Check that attribute categories are dictionaries
    attr_categories = ['physical', 'technical', 'mental', 'advanced']
    for category in attr_categories:
        if not isinstance(player[category], dict):
            return False, f"Player {category} attribute is not a dictionary: {type(player[category])}"
    
    # Check for zero or missing values in critical attributes
    critical_attrs = {
        'physical': ['speed', 'stamina', 'strength', 'agility'],
        'technical': ['passing', 'shooting', 'dribbling', 'tackling', 'ball_control', 'defense'],
        'mental': ['vision', 'decision_making', 'composure'],
        'advanced': ['work_rate', 'positioning_sense']
    }
    
    total_score = 0
    for category, attrs in critical_attrs.items():
        for attr in attrs:
            value = player[category].get(attr, 0)
            if not isinstance(value, (int, float)):
                return False, f"Player {category}.{attr} is not numeric: {value}"
            total_score += value
    
    # If total score is too low, the player is essentially useless
    if total_score < 50:  # Very low threshold
        return False, f"Player has extremely low attributes (total: {total_score})"
    
    return True, "Valid player"

def validate_team_for_simulation(players, team_name="Unknown"):
    """
    Validate an entire team for simulation.
    Returns (is_valid, valid_players, error_message)
    """
    if not players:
        return False, [], f"{team_name}: No players provided"
    
    if len(players) < 11:
        return False, [], f"{team_name}: Not enough players ({len(players)} < 11)"
    
    valid_players = []
    invalid_count = 0
    has_real_gk = False
    for i, player in enumerate(players):
        is_valid, error_msg = validate_player_for_simulation(player)
        if is_valid:
            valid_players.append(player)
            if player.get('pos') == 'GK' and not player['name'].startswith('Dummy'):
                has_real_gk = True
        else:
            invalid_count += 1
            print(f"[WARNING] {team_name} player {i} ({player.get('name', 'Unknown')}) invalid: {error_msg}")
    if len(valid_players) < 11:
        return False, valid_players, f"{team_name}: Not enough valid players ({len(valid_players)} < 11, {invalid_count} invalid)"
    # Check for at least one GK (real or dummy)
    has_gk = any(p.get('pos') == 'GK' for p in valid_players)
    if not has_gk:
        return False, valid_players, f"{team_name}: No goalkeeper (GK) in selected 11 players"
    # If only dummy GK, allow but warn
    if not has_real_gk:
        return True, valid_players, f"{team_name}: No real goalkeeper (GK) in selected 11 players. A dummy GK will be used."
    print(f"[INFO] {team_name}: {len(valid_players)} valid players out of {len(players)} total")
    return True, valid_players, f"{team_name}: {len(valid_players)} valid players ready for simulation"

class OppositionAnalyzer:
    def __init__(self):
        self.playing_styles = {
            'possession': 'Ball Dominance',
            'counter_attack': 'Counter-Attack',
            'pressing': 'High Press',
            'defensive': 'Defensive',
            'attacking': 'Attacking'
        }
    
    def analyze_opponent(self, opponent_players, opponent_tactics):
        """
        Analyze opponent's style and suggest counter-tactics
        """
        analysis = {
            'style': self.detect_playing_style(opponent_players, opponent_tactics),
            'key_players': self.identify_key_players(opponent_players),
            'weaknesses': self.find_weaknesses(opponent_players),
            'counter_tactics': [],
            'risk_level': 'medium'
        }
        
        # Generate counter-tactics based on analysis
        analysis['counter_tactics'] = self.suggest_counter_tactics(analysis)
        
        return analysis
    
    def detect_playing_style(self, players, tactics):
        """Detect opponent's playing style"""
        # Analyze tactical settings
        pressing_intensity = tactics.get('pressing_intensity', 50)
        attacking_width = tactics.get('attacking_width', 50)
        defensive_line = tactics.get('defensive_line_height', 50)
        
        # Analyze player attributes
        avg_speed = sum(p['physical'].get('speed', 0) for p in players) / len(players)
        avg_passing = sum(p['technical'].get('passing', 0) for p in players) / len(players)
        avg_defense = sum(p['technical'].get('defense', 0) for p in players) / len(players)
        
        # Determine style based on analysis
        if pressing_intensity > 70:
            return 'pressing'
        elif attacking_width > 70 and avg_speed > 75:
            return 'counter_attack'
        elif avg_passing > 80 and pressing_intensity < 40:
            return 'possession'
        elif defensive_line < 30 and avg_defense > 80:
            return 'defensive'
        else:
            return 'attacking'
    
    def identify_key_players(self, players):
        """Identify opponent's key players"""
        key_players = []
        
        for player in players:
            overall_score = get_player_overall_score(player)
            if overall_score > 80:  # High-rated players
                key_players.append({
                    'name': player['name'],
                    'position': player['pos'],
                    'rating': overall_score,
                    'threat_level': 'high' if overall_score > 85 else 'medium'
                })
        
        return sorted(key_players, key=lambda x: x['rating'], reverse=True)[:3]
    
    def find_weaknesses(self, players):
        """Find opponent's weaknesses"""
        weaknesses = []
        
        # Analyze team composition
        positions = [p['pos'] for p in players]
        if positions.count('DEF') < 3:
            weaknesses.append('Weak defense - few defenders')
        
        # Analyze average attributes
        avg_speed = sum(p['physical'].get('speed', 0) for p in players) / len(players)
        avg_stamina = sum(p['physical'].get('stamina', 0) for p in players) / len(players)
        
        if avg_speed < 60:
            weaknesses.append('Low speed - suited for counter-attack')
        if avg_stamina < 65:
            weaknesses.append('Low stamina - suited for high press')
        
        return weaknesses
    
    def suggest_counter_tactics(self, analysis):
        """Suggest counter-tactics based on opponent analysis"""
        counter_tactics = []
        
        if analysis['style'] == 'pressing':
            counter_tactics.extend([
                'Use long passes to bypass the press',
                'Focus on quick counter-attack',
                'Maintain proper distance between players'
            ])
        elif analysis['style'] == 'possession':
            counter_tactics.extend([
                'High press to cut off opponent passes',
                'Focus on quick ball recovery',
                'Use of counter-attack'
            ])
        elif analysis['style'] == 'counter_attack':
            counter_tactics.extend([
                'Possession Control',
                'Short passes and possession',
                'Avoid giving the ball away to the opponent'
            ])
        elif analysis['style'] == 'defensive':
            counter_tactics.extend([
                'Increase attacking width',
                'Use of cross-field passes',
                'Long-range shot'
            ])
        
        # Add specific tactics for key players
        for player in analysis['key_players']:
            if player['threat_level'] == 'high':
                counter_tactics.append(f"Watch out for {player['name']} ({player['position']})")
        
        return counter_tactics

##
def advanced_tactical_advice(minute, diff, current_team_tactics, opponent_team_tactics, team_name, match_stats, players):
    advice = []
    header = f"⏱ Minute {minute} - {team_name}"
    advice.append(header)
    # --- Key statistics ---
    if match_stats.get('possession', 50) < 45:
        advice.append("Possession is low. Consider short passing and keeping the ball.")
    if match_stats.get('shots_on_target', 0) < 3 and minute > 30:
        advice.append("Shots on target are low. Consider increasing attack or substituting an attacking player.")
    # Player fatigue
    tired_players = [p for p in players if p.get('fatigue', 0) > 70]
    if tired_players:
        advice.append(f"Tired players: {', '.join([p.get('name', '---') for p in tired_players])}. Substitution recommended.")
    # Cards
    yellow_cards = [p for p in players if p.get('yellow_cards', 0) > 0]
    if len(yellow_cards) > 2:
        advice.append("Too many yellow cards. Watch out for a sending-off.")
    # Overall match state (win/loss/draw) and current tactics
    tactical = ""
    opponent_attacking = opponent_team_tactics['attacking_width'] > 70
    opponent_pressing = opponent_team_tactics['pressing_intensity'] > 70
    opponent_high_line = opponent_team_tactics['defensive_line_height'] > 70
    if diff < 0:
        tactical += "Currently losing. "
        if minute > 60:
            tactical += "Need to take more risk! Increase attacking width and pressing intensity. "
            if opponent_high_line:
                tactical += "Use long passes to get in behind the opponent's defensive line. "
            if opponent_pressing:
                tactical += "Focus on quick counter-attacks. "
        else:
            tactical += "Increase pressing intensity and defensive pressure. "
    elif diff > 0:
        tactical += "Currently winning. "
        if minute > 60:
            tactical += "Holding the result is key to victory. Drop the defensive line and reduce pressing. "
        else:
            tactical += "Focus on counter-attacks and game control. "
    else:
        tactical += "Match is drawn. "
        if minute > 70:
            tactical += "Time is running out for a win! Increase attack and high pressure. "
        else:
            tactical += "Maintain balance and control midfield. "
    if tactical:
        advice.append(tactical)
    return advice

