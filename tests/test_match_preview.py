from reporting.match_preview import build_match_preview


def test_build_match_preview_returns_formation_strength_and_opponent_analysis(eleven_players, tactics, match_prep):
    """Regression coverage for wiring up two previously dead-code engine functions
    (get_formation_info, OppositionAnalyzer — see update-checklist.md Phase 8/10):
    both were fully implemented but had zero call sites anywhere in the codebase."""
    t1 = {**tactics, "formation": "4-3-3"}
    t2 = {**tactics, "formation": "5-3-2"}

    preview = build_match_preview(eleven_players, eleven_players, t1, t2, match_prep, match_prep)

    assert set(preview.keys()) == {"team1", "team2"}
    for side, expected_formation in (("team1", "4-3-3"), ("team2", "5-3-2")):
        team = preview[side]
        assert team["formation"]["name"] == expected_formation
        assert "description" in team["formation"]
        assert "strengths" in team["formation"] and "weaknesses" in team["formation"]

        assert team["strength"]["final_strength"] > 0

        analysis = team["opponent_analysis"]
        assert analysis["style"] in {
            "possession", "counter_attack", "pressing", "defensive", "attacking",
        }
        assert isinstance(analysis["key_players"], list)
        assert isinstance(analysis["weaknesses"], list)
        assert isinstance(analysis["counter_tactics"], list)


def test_build_match_preview_analyzes_the_actual_opponent_not_self(eleven_players, tactics, match_prep):
    """team1's opponent_analysis must describe team2's tactics (and vice versa) —
    not accidentally analyze the team's own tactics."""
    t1 = {**tactics, "formation": "4-4-2", "pressing_intensity": 10}
    t2 = {**tactics, "formation": "4-4-2", "pressing_intensity": 90}  # clearly "pressing" style

    preview = build_match_preview(eleven_players, eleven_players, t1, t2, match_prep, match_prep)

    assert preview["team1"]["opponent_analysis"]["style"] == "pressing"
    assert preview["team2"]["opponent_analysis"]["style"] != "pressing"
