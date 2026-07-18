"""Relative (0-1) pitch coordinates per formation, used only for drawing the field
visualization. This is presentation data, not simulation logic, so it lives in ui_qt/
rather than engine/ — same values the Tkinter version's draw_team_formation used
locally (kept identical so the on-screen layout doesn't change with the UI migration).
"""

FORMATION_LAYOUT = {
    "4-3-3": {
        'GK': [(0.05, 0.5)],
        'DEF': [(0.2, 0.15), (0.2, 0.32), (0.2, 0.5), (0.2, 0.68)],
        'MID': [(0.45, 0.22), (0.45, 0.5), (0.45, 0.78)],
        'FWD': [(0.7, 0.18), (0.75, 0.5), (0.7, 0.82)],
    },
    "4-4-2": {
        'GK': [(0.05, 0.5)],
        'DEF': [(0.2, 0.15), (0.2, 0.32), (0.2, 0.68), (0.2, 0.85)],
        'MID': [(0.45, 0.18), (0.45, 0.36), (0.45, 0.64), (0.45, 0.82)],
        'FWD': [(0.7, 0.35), (0.7, 0.65)],
    },
    "3-5-2": {
        'GK': [(0.05, 0.5)],
        'DEF': [(0.2, 0.25), (0.2, 0.5), (0.2, 0.75)],
        'MID': [(0.45, 0.13), (0.45, 0.29), (0.45, 0.5), (0.45, 0.71), (0.45, 0.87)],
        'FWD': [(0.7, 0.35), (0.7, 0.65)],
    },
    "4-2-3-1": {
        'GK': [(0.05, 0.5)],
        'DEF': [(0.2, 0.15), (0.2, 0.32), (0.2, 0.68), (0.2, 0.85)],
        'MID': [(0.35, 0.35), (0.35, 0.65), (0.55, 0.2), (0.55, 0.5), (0.55, 0.8)],
        'FWD': [(0.75, 0.5)],
    },
    "5-3-2": {
        'GK': [(0.05, 0.5)],
        'DEF': [(0.15, 0.12), (0.15, 0.28), (0.15, 0.5), (0.15, 0.72), (0.15, 0.88)],
        'MID': [(0.4, 0.3), (0.4, 0.5), (0.4, 0.7)],
        'FWD': [(0.7, 0.4), (0.7, 0.6)],
    },
    "4-1-4-1": {
        'GK': [(0.05, 0.5)],
        'DEF': [(0.2, 0.15), (0.2, 0.32), (0.2, 0.68), (0.2, 0.85)],
        'MID': [(0.35, 0.5)],
        'MID2': [(0.5, 0.18), (0.5, 0.36), (0.5, 0.64), (0.5, 0.82)],
        'FWD': [(0.75, 0.5)],
    },
    "3-4-3": {
        'GK': [(0.05, 0.5)],
        'DEF': [(0.2, 0.25), (0.2, 0.5), (0.2, 0.75)],
        'MID': [(0.45, 0.18), (0.45, 0.36), (0.45, 0.64), (0.45, 0.82)],
        'FWD': [(0.7, 0.18), (0.75, 0.5), (0.7, 0.82)],
    },
    "4-3-2-1": {
        'GK': [(0.05, 0.5)],
        'DEF': [(0.2, 0.15), (0.2, 0.32), (0.2, 0.5), (0.2, 0.68)],
        'MID': [(0.45, 0.22), (0.45, 0.5), (0.45, 0.78)],
        'FWD': [(0.65, 0.4), (0.65, 0.6)],
        'FWD2': [(0.8, 0.5)],
    },
}

# Red = Goalkeeper | Green = Defender | Orange = Midfielder | Dark Red = Forward
ROLE_COLOR = {
    'GK': '#e53935', 'DEF': '#43a047', 'MID': '#fb8c00', 'MID2': '#fb8c00',
    'FWD': '#8b0000', 'FWD2': '#8b0000',
}


def assign_positions(players: list, formation: str) -> list:
    """Returns [(player, (x_fraction, y_fraction)), ...] for up to 11 players,
    matching each player to their role's next open slot, falling back to any
    remaining player if a role runs short.

    Tracks "already placed" by object identity (id()), not by name: the original
    Tkinter version tracked by name string, which silently dropped a player from
    the pitch whenever two players shared a name (duplicate/placeholder names are
    common in freely-typed squad data — this app doesn't enforce unique names)."""
    layout = FORMATION_LAYOUT.get(formation, FORMATION_LAYOUT["4-4-2"])
    sorted_players = sorted(players, key=lambda p: p.get('overall', 0), reverse=True)
    assigned_ids = set()
    result = []

    gk_candidates = [p for p in sorted_players if p.get('pos') == 'GK']
    gk = gk_candidates[0] if gk_candidates else (sorted_players[0] if sorted_players else None)
    if gk is not None:
        assigned_ids.add(id(gk))
        result.append((gk, layout['GK'][0]))

    for role, coords in layout.items():
        if role == 'GK':
            continue
        base_role = role.rstrip('2')
        candidates = [p for p in sorted_players if p.get('pos') == base_role and id(p) not in assigned_ids]
        for i, coord in enumerate(coords):
            if i < len(candidates):
                player = candidates[i]
            else:
                fallback = next((p for p in sorted_players if id(p) not in assigned_ids), None)
                if fallback is None:
                    break
                player = fallback
            assigned_ids.add(id(player))
            result.append((player, coord))

    return result
