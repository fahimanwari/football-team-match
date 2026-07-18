"""Named weight constants for the player-score / team-strength formula in
engine.simulation.get_player_overall_score and calculate_team_strength_breakdown.

Previously these were magic numbers (0.3, 0.25, 0.2, ...) written directly inline.
Phase 8 (see update-checklist.md) already collapsed two independent copies of this
formula into one function (get_player_overall_score is now the single source of
truth), so there is exactly one place these weights are consumed — this module is
that formula's *documented* source of truth: what each number means and why, not
just what it is.

Each attribute-category dict sums to 1.0 (a normalized weighted average within that
category); the four CATEGORY_WEIGHT constants also sum to 1.0 (physical + technical
+ mental + advanced = 100% of a player's score before fitness/form/fatigue
modifiers are applied). Changing an individual attribute's weight without adjusting
the rest of its category proportionally will break that invariant — it's not
enforced in code, just worth knowing before tuning.
"""

PHYSICAL_ATTRIBUTE_WEIGHTS = {
    'speed': 0.3,
    'stamina': 0.3,
    'strength': 0.2,
    'agility': 0.2,
}
PHYSICAL_CATEGORY_WEIGHT = 0.25

TECHNICAL_ATTRIBUTE_WEIGHTS = {
    'shooting': 0.2,
    'passing': 0.2,
    'dribbling': 0.15,
    'ball_control': 0.15,
    'defense': 0.15,
    'tackling': 0.15,
}
TECHNICAL_CATEGORY_WEIGHT = 0.30

MENTAL_ATTRIBUTE_WEIGHTS = {
    'vision': 0.3,
    'decision_making': 0.3,
    'leadership': 0.2,
    'composure': 0.2,
}
MENTAL_CATEGORY_WEIGHT = 0.25

ADVANCED_ATTRIBUTE_WEIGHTS = {
    'work_rate': 0.25,
    'temperament': 0.15,
    'crossing': 0.15,
    'heading': 0.10,
    'positioning_sense': 0.20,
    'aggression': 0.15,
}
ADVANCED_CATEGORY_WEIGHT = 0.20

# calculate_team_strength_breakdown: a formation's playing style nudges the whole
# team's average strength up or down (before the tactical-slider modifiers below
# are applied). A style not listed here (e.g. "Balanced") has no effect (1.0).
FORMATION_STYLE_MODIFIER = {
    'Attacking': 1.1,
    'Defensive': 0.9,
}

# calculate_team_strength_breakdown: a team whose tactical settings mark it as
# playing at home ('playing_at_home': True) gets this whole-team multiplier —
# the well-documented home-crowd edge every major engine (FM, Hattrick,
# Top Eleven) models. 1.0 would disable it; a neutral venue simply omits the flag.
HOME_ADVANTAGE_MODIFIER = 1.05

# simulate_match possession battle: how strongly the midfield-rating share pulls
# the per-possession probability away from the alternation baseline. 0 would make
# possession pure coin-flip alternation; the current value lets a totally dominant
# midfield reach roughly a 64/36 possession split (Hattrick-style midfield battle,
# where possession comes from the midfielders specifically, not the whole team
# average — a great goalkeeper shouldn't win you the ball in midfield).
MIDFIELD_POSSESSION_WEIGHT = 0.15

# Every 0-100 tactical/preparation slider (pressing intensity, defensive line
# height, attacking width, training intensity, team chemistry, player morale) maps
# linearly onto a multiplier in [SLIDER_MODIFIER_MIN, SLIDER_MODIFIER_MAX]: 0 -> MIN,
# 50 -> neutral (halfway), 100 -> MAX. Both tactical and preparation sliders
# currently use the same [0.9, 1.1] range, which is why calculate_team_strength_
# breakdown ends up applying the exact same formula to both — kept as one shared
# pair of constants rather than two identical-valued ones, so the two categories
# stay in sync if this range is ever tuned.
SLIDER_MODIFIER_MIN = 0.9
SLIDER_MODIFIER_MAX = 1.1
