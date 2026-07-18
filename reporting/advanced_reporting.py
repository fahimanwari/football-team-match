"""Match analysis / report generation — moved verbatim out of app.py's
AdvancedReportingSystem, which was already pure Python with zero Tkinter
dependency (it only builds dicts/strings from match data). Used by both the
Tkinter ResultsView and the Qt results screen.
"""

from engine.simulation import get_player_overall_score


def track_simulation_performance(reporting_system, team1_players, team2_players, final_score, match_stats):
    """Populates reporting_system.player_performance from match results.

    When simulate_match's structured event timeline is present
    (match_stats['events']), goals/shots/assists/key passes are credited to the
    exact players who produced them — the per-event attribution FM-style engines
    do natively. Callers with older/hand-built match_stats (no 'events' key) get
    the previous approximation: goals and shots credited round-robin to each
    team's forwards.
    """
    events = match_stats.get('events')
    if events is not None:
        _track_from_events(reporting_system, events)
    else:
        _track_round_robin(reporting_system, team1_players, team2_players, final_score, match_stats)

    _track_goalkeeper_saves(reporting_system, team1_players, team2_players, final_score, match_stats)


def _track_from_events(reporting_system, events):
    """Real per-event attribution from simulate_match's timeline: the shooter is
    credited with the shot (and goal), and the build-up player — when they exist
    and aren't the shooter — with the assist (on a goal) or a key pass (on any
    other shot). Set pieces follow the same shape (the header/finisher is the
    'player', the free-kick/corner taker the 'build_up_player'). Cards ride
    along so ratings reflect them too."""
    for event in events:
        event_type = event.get('type')
        if event_type in ('shot', 'set_piece'):
            shooter = event['player']
            reporting_system.track_player_performance(shooter, 'shots')
            result = event.get('result')
            if result in ('goal', 'on_target'):
                reporting_system.track_player_performance(shooter, 'shots_on_target')
            build_up = event.get('build_up_player')
            if result == 'goal':
                reporting_system.track_player_performance(shooter, 'goals')
                if build_up:
                    reporting_system.track_player_performance(build_up, 'assists')
            elif build_up:
                reporting_system.track_player_performance(build_up, 'key_passes')
        elif event_type == 'red_card':
            reporting_system.track_player_performance(event['player'], 'red_cards')
        elif event_type == 'injury':
            # No dedicated stat — an injury just ends the player's involvement.
            continue


def _track_round_robin(reporting_system, team1_players, team2_players, final_score, match_stats):
    team1_goals = final_score['team1_goals']
    team2_goals = final_score['team2_goals']

    team1_forwards = [p for p in team1_players if p['pos'] == 'FWD']
    team2_forwards = [p for p in team2_players if p['pos'] == 'FWD']

    for i in range(team1_goals):
        if team1_forwards:
            scorer = team1_forwards[i % len(team1_forwards)]
            reporting_system.track_player_performance(scorer['name'], 'goals')

    for i in range(team2_goals):
        if team2_forwards:
            scorer = team2_forwards[i % len(team2_forwards)]
            reporting_system.track_player_performance(scorer['name'], 'goals')

    team1_shots = match_stats['team1']['shots']
    team2_shots = match_stats['team2']['shots']

    for i in range(team1_shots):
        if team1_forwards:
            shooter = team1_forwards[i % len(team1_forwards)]
            reporting_system.track_player_performance(shooter['name'], 'shots')

    for i in range(team2_shots):
        if team2_forwards:
            shooter = team2_forwards[i % len(team2_forwards)]
            reporting_system.track_player_performance(shooter['name'], 'shots')


def _track_goalkeeper_saves(reporting_system, team1_players, team2_players, final_score, match_stats):
    # A team's goalkeeper "saves" every shot the opponent put on target that wasn't
    # a goal. match_stats[...]['shots_on_target'] already excludes goals — simulate_
    # match's shot resolution has "goal" and "on_target" as mutually exclusive
    # branches — so this can't double-count a shot as both a goal and a save.
    # Previously 'saves'/'goals_conceded' were declared in every player's stats dict
    # (see track_player_performance's default shape below) but never actually
    # populated for anyone, so a goalkeeper's rating in the final report always fell
    # back to the same flat base as an outfield player with no defensive actions.
    team1_gk = next((p for p in team1_players if p.get('pos') == 'GK'), None)
    team2_gk = next((p for p in team2_players if p.get('pos') == 'GK'), None)

    if team1_gk:
        reporting_system.track_player_performance(team1_gk['name'], 'saves', value=match_stats['team2']['shots_on_target'])
        reporting_system.track_player_performance(team1_gk['name'], 'goals_conceded', value=final_score['team2_goals'])

    if team2_gk:
        reporting_system.track_player_performance(team2_gk['name'], 'saves', value=match_stats['team1']['shots_on_target'])
        reporting_system.track_player_performance(team2_gk['name'], 'goals_conceded', value=final_score['team1_goals'])


def build_full_report(team1_name, team2_name, team1_players, team2_players,
                       team1_tactics, team2_tactics, final_score, match_stats, advice_log):
    """One-call convenience wrapper: creates a fresh AdvancedReportingSystem, tracks
    per-player performance from the match result, then builds the full
    comprehensive report — everything AdvancedReportingSystem can produce, from a
    single call. Previously only app.py's Tkinter ResultsView did this multi-step
    dance itself (new reporting system -> track_simulation_performance -> generate_
    comprehensive_report); the Qt UI had no equivalent, which was the real gap
    behind update-checklist.md's still-open Phase 4.9 decision. This function is
    what closes that gap: both UIs now call the exact same three-line sequence
    through one function, instead of Qt needing to duplicate it."""
    reporting_system = AdvancedReportingSystem()
    track_simulation_performance(reporting_system, team1_players, team2_players, final_score, match_stats)
    return reporting_system.generate_comprehensive_report(
        team1_name, team2_name, team1_players, team2_players,
        team1_tactics, team2_tactics, match_stats, final_score, advice_log,
    )


class AdvancedReportingSystem:
    def __init__(self):
        self.match_events = []
        self.player_performance = {}
        self.tactical_analysis = {}
        self.match_timeline = []

    def add_match_event(self, minute, event_type, description, team, players_involved=None, tactical_context=None):
        """Add a significant match event to the timeline"""
        event = {
            'minute': minute,
            'type': event_type,
            'description': description,
            'team': team,
            'players': players_involved or [],
            'tactical_context': tactical_context or {}
        }
        self.match_timeline.append(event)

    def track_player_performance(self, player_name, action_type, success=True, value=1):
        """Track individual player performance during the match"""
        if player_name not in self.player_performance:
            self.player_performance[player_name] = {
                'goals': 0, 'assists': 0, 'shots': 0, 'shots_on_target': 0,
                'passes': 0, 'passes_completed': 0, 'tackles': 0, 'tackles_won': 0,
                'interceptions': 0, 'fouls': 0, 'yellow_cards': 0, 'red_cards': 0,
                'dribbles': 0, 'dribbles_completed': 0, 'clearances': 0, 'blocks': 0,
                'saves': 0, 'goals_conceded': 0, 'key_passes': 0, 'chances_created': 0,
                'possession_time': 0, 'distance_covered': 0, 'rating': 6.0
            }

        if action_type in self.player_performance[player_name]:
            self.player_performance[player_name][action_type] += value

    def analyze_tactical_effectiveness(self, team_name, tactics, match_stats, opponent_stats):
        """Analyze how well tactics worked during the match"""
        analysis = {
            'possession_control': 0,
            'attacking_efficiency': 0,
            'defensive_solidity': 0,
            'transition_play': 0,
            'set_piece_performance': 0,
            'tactical_adaptations': []
        }

        possession = match_stats.get('possession', 50)
        pressing_intensity = tactics.get('pressing_intensity', 50)
        if possession > 55 and pressing_intensity > 60:
            analysis['possession_control'] = 8
        elif possession > 50:
            analysis['possession_control'] = 6
        else:
            analysis['possession_control'] = 4

        shots = match_stats.get('shots', 0)
        goals = match_stats.get('goals', 0)
        if shots > 0:
            conversion_rate = (goals / shots) * 100
            if conversion_rate > 20:
                analysis['attacking_efficiency'] = 9
            elif conversion_rate > 15:
                analysis['attacking_efficiency'] = 7
            elif conversion_rate > 10:
                analysis['attacking_efficiency'] = 5
            else:
                analysis['attacking_efficiency'] = 3

        goals_conceded = opponent_stats.get('goals', 0)
        if goals_conceded == 0:
            analysis['defensive_solidity'] = 9
        elif goals_conceded == 1:
            analysis['defensive_solidity'] = 7
        elif goals_conceded == 2:
            analysis['defensive_solidity'] = 5
        else:
            analysis['defensive_solidity'] = 3

        return analysis

    def generate_comprehensive_report(self, team1_name, team2_name, team1_players, team2_players,
                                    team1_tactics, team2_tactics, match_stats, final_score, advice_log):
        """Generate a comprehensive match report with multiple sections"""

        self.calculate_final_player_ratings(team1_players + team2_players)

        team1_analysis = self.analyze_tactical_effectiveness(team1_name, team1_tactics,
                                                           match_stats['team1'], match_stats['team2'])
        team2_analysis = self.analyze_tactical_effectiveness(team2_name, team2_tactics,
                                                           match_stats['team2'], match_stats['team1'])

        report = {
            'match_summary': self.generate_match_summary(team1_name, team2_name, final_score, match_stats),
            'player_performance': self.generate_player_performance_report(team1_players, team2_players),
            'tactical_analysis': self.generate_tactical_analysis(team1_name, team2_name,
                                                               team1_tactics, team2_tactics,
                                                               team1_analysis, team2_analysis),
            'key_moments': [],
            'statistics_comparison': self.generate_statistics_comparison(match_stats),
            'coaching_recommendations': self.generate_coaching_recommendations(team1_analysis, team2_analysis, advice_log),
            'formation_analysis': self.generate_formation_analysis(team1_players, team2_players, team1_tactics, team2_tactics)
        }

        return report

    def calculate_final_player_ratings(self, all_players):
        """Calculate final match ratings for all players"""
        for player in all_players:
            if player['name'] in self.player_performance:
                stats = self.player_performance[player['name']]
                rating = 6.0

                rating += stats['goals'] * 1.0
                rating += stats['assists'] * 0.8
                rating += stats['shots_on_target'] * 0.2
                rating += stats['passes_completed'] * 0.01
                rating += stats['tackles_won'] * 0.5
                rating += stats['interceptions'] * 0.3
                rating += stats['dribbles_completed'] * 0.2
                rating += stats['key_passes'] * 0.3
                rating += stats['clearances'] * 0.1
                rating += stats['blocks'] * 0.2
                rating += stats['saves'] * 0.3

                rating -= stats['fouls'] * 0.2
                rating -= stats['yellow_cards'] * 0.3
                rating -= stats['red_cards'] * 1.0
                rating -= stats['goals_conceded'] * 0.5

                if player['pos'] == 'GK':
                    rating += stats['saves'] * 0.2
                elif player['pos'] == 'DEF':
                    rating += stats['clearances'] * 0.15
                    rating += stats['blocks'] * 0.25
                elif player['pos'] == 'MID':
                    rating += stats['key_passes'] * 0.25
                    rating += stats['dribbles_completed'] * 0.15
                elif player['pos'] == 'FWD':
                    rating += stats['chances_created'] * 0.2
                    rating += stats['shots_on_target'] * 0.25

                stats['rating'] = min(10.0, max(1.0, rating))

    def generate_match_summary(self, team1_name, team2_name, final_score, match_stats):
        """Generate comprehensive match summary"""
        return {
            'score': f"{team1_name} {final_score['team1_goals']} - {final_score['team2_goals']} {team2_name}",
            'possession': f"{team1_name}: {match_stats['team1']['possession']}% | {team2_name}: {match_stats['team2']['possession']}%",
            'shots': f"{team1_name}: {match_stats['team1']['shots']} | {team2_name}: {match_stats['team2']['shots']}",
            'shots_on_target': f"{team1_name}: {match_stats['team1']['shots_on_target']} | {team2_name}: {match_stats['team2']['shots_on_target']}",
            'fouls': f"{team1_name}: {match_stats['team1']['fouls']} | {team2_name}: {match_stats['team2']['fouls']}",
            'cards': f"{team1_name}: {match_stats['team1']['yellow_cards']}Y {match_stats['team1']['red_cards']}R | {team2_name}: {match_stats['team2']['yellow_cards']}Y {match_stats['team2']['red_cards']}R",
            'injuries': f"{team1_name}: {match_stats['team1']['injuries']} | {team2_name}: {match_stats['team2']['injuries']}"
        }

    def generate_player_performance_report(self, team1_players, team2_players):
        """Generate detailed player performance report"""
        report = {'team1': [], 'team2': []}

        for player in team1_players:
            if player['name'] in self.player_performance:
                stats = self.player_performance[player['name']]
                report['team1'].append({
                    'name': player['name'],
                    'position': player['pos'],
                    'rating': round(stats['rating'], 1),
                    'goals': stats['goals'],
                    'assists': stats['assists'],
                    'shots': stats['shots'],
                    'passes_completed': stats['passes_completed'],
                    'tackles_won': stats['tackles_won'],
                    'key_passes': stats['key_passes']
                })

        for player in team2_players:
            if player['name'] in self.player_performance:
                stats = self.player_performance[player['name']]
                report['team2'].append({
                    'name': player['name'],
                    'position': player['pos'],
                    'rating': round(stats['rating'], 1),
                    'goals': stats['goals'],
                    'assists': stats['assists'],
                    'shots': stats['shots'],
                    'passes_completed': stats['passes_completed'],
                    'tackles_won': stats['tackles_won'],
                    'key_passes': stats['key_passes']
                })

        report['team1'].sort(key=lambda x: x['rating'], reverse=True)
        report['team2'].sort(key=lambda x: x['rating'], reverse=True)

        return report

    def generate_tactical_analysis(self, team1_name, team2_name, team1_tactics, team2_tactics, team1_analysis, team2_analysis):
        """Generate detailed tactical analysis"""
        return {
            'team1': {
                'name': team1_name,
                'formation': team1_tactics.get('formation', '4-4-2'),
                'pressing_intensity': team1_tactics.get('pressing_intensity', 50),
                'defensive_line': team1_tactics.get('defensive_line_height', 50),
                'attacking_width': team1_tactics.get('attacking_width', 50),
                'passing_style': team1_tactics.get('passing_style', 'Balanced'),
                'effectiveness': team1_analysis
            },
            'team2': {
                'name': team2_name,
                'formation': team2_tactics.get('formation', '4-4-2'),
                'pressing_intensity': team2_tactics.get('pressing_intensity', 50),
                'defensive_line': team2_tactics.get('defensive_line_height', 50),
                'attacking_width': team2_tactics.get('attacking_width', 50),
                'passing_style': team2_tactics.get('passing_style', 'Balanced'),
                'effectiveness': team2_analysis
            }
        }

    def generate_statistics_comparison(self, match_stats):
        """Generate detailed statistics comparison"""
        return {
            'possession': {
                'team1': match_stats['team1']['possession'],
                'team2': match_stats['team2']['possession']
            },
            'shots': {
                'team1': match_stats['team1']['shots'],
                'team2': match_stats['team2']['shots']
            },
            'shots_on_target': {
                'team1': match_stats['team1']['shots_on_target'],
                'team2': match_stats['team2']['shots_on_target']
            },
            'fouls': {
                'team1': match_stats['team1']['fouls'],
                'team2': match_stats['team2']['fouls']
            },
            'cards': {
                'team1': {'yellow': match_stats['team1']['yellow_cards'], 'red': match_stats['team1']['red_cards']},
                'team2': {'yellow': match_stats['team2']['yellow_cards'], 'red': match_stats['team2']['red_cards']}
            }
        }

    def generate_coaching_recommendations(self, team1_analysis, team2_analysis, advice_log):
        """Generate actionable coaching recommendations"""
        recommendations = []

        if advice_log:
            recommendations.extend(advice_log[:5])

        recommendations.append("🎯 Key Recommendations:")

        if team1_analysis['attacking_efficiency'] < 5:
            recommendations.append("🔴 Team 1: Needs to improve attack")
            recommendations.append("  • Focus on more accurate shots and creating better chances")
            recommendations.append("  • Increase the number of players in the penalty area")
        elif team1_analysis['attacking_efficiency'] > 8:
            recommendations.append("✅ Team 1: Excellent attack - maintain this level")
        elif team1_analysis['attacking_efficiency'] < 7:
            recommendations.append("🟡 Team 1: Improve attacking efficiency - focus on key passes")

        if team1_analysis['defensive_solidity'] < 5:
            recommendations.append("🔴 Team 1: Needs to strengthen defense")
            recommendations.append("  • Improve defensive organization and reduce mistakes")
            recommendations.append("  • Focus on precise tackles and clearances")
        elif team1_analysis['defensive_solidity'] > 8:
            recommendations.append("✅ Team 1: Solid defense - maintain this level")
        elif team1_analysis['defensive_solidity'] < 7:
            recommendations.append("🟡 Team 1: Improve defense - focus on positioning")

        if team1_analysis['possession_control'] < 5:
            recommendations.append("🟡 Team 1: Improve ball control")
            recommendations.append("  • Focus on keeping possession and more accurate passing")
            recommendations.append("  • Reduce turnovers in midfield")
        elif team1_analysis['possession_control'] > 8:
            recommendations.append("✅ Team 1: Excellent ball control!")

        if team2_analysis['attacking_efficiency'] > 7:
            recommendations.append("🟡 Opponent is strong in attack")
            recommendations.append("  • Need a tighter defense and to close down open spaces")
            recommendations.append("  • Pressure the opponent's key players")

        if team2_analysis['defensive_solidity'] > 7:
            recommendations.append("🟡 Opponent has a solid defense")
            recommendations.append("  • Need more creativity in attack")
            recommendations.append("  • Use unexpected movement and long-range shots")

        if team2_analysis['possession_control'] > 7:
            recommendations.append("🟡 Opponent is strong in ball control")
            recommendations.append("  • Need high pressing and pressure on the opponent")
            recommendations.append("  • Focus on counter-attacks and exploiting open spaces")

        recommendations.append("📐 Suggested Formation:")
        recommendations.append("  • 4-4-2: Balanced with midfield control")
        recommendations.append("  • 4-3-3: Attacking with high pressure")
        recommendations.append("  • 3-5-2: Midfield control and possession")
        recommendations.append("  • 5-3-2: Defensive and counter-attacking")

        recommendations.append("💪 Suggested Training:")
        recommendations.append("  • Technical training: ball control and accurate passing")
        recommendations.append("  • Tactical training: understanding positioning and movement")
        recommendations.append("  • Physical training: stamina and speed")
        recommendations.append("  • Mental training: decision-making and composure")

        recommendations.append("📋 Match Preparation:")
        recommendations.append("  • Opponent analysis: identify strengths and weaknesses")
        recommendations.append("  • Tactical plan: adjust formation and strategy")
        recommendations.append("  • Mental preparation: motivation and focus")

        return recommendations

    def generate_formation_analysis(self, team1_players, team2_players, team1_tactics, team2_tactics):
        """Analyze formation effectiveness"""
        return {
            'team1': {
                'formation': team1_tactics.get('formation', '4-4-2'),
                'players_by_position': self.count_players_by_position(team1_players),
                'strength_distribution': self.analyze_strength_distribution(team1_players)
            },
            'team2': {
                'formation': team2_tactics.get('formation', '4-4-2'),
                'players_by_position': self.count_players_by_position(team2_players),
                'strength_distribution': self.analyze_strength_distribution(team2_players)
            }
        }

    def count_players_by_position(self, players):
        """Count players by position"""
        counts = {'GK': 0, 'DEF': 0, 'MID': 0, 'FWD': 0}
        for player in players:
            if player['pos'] in counts:
                counts[player['pos']] += 1
        return counts

    def analyze_strength_distribution(self, players):
        """Analyze strength distribution across positions"""
        strengths = {'GK': [], 'DEF': [], 'MID': [], 'FWD': []}
        for player in players:
            if player['pos'] in strengths:
                strengths[player['pos']].append(get_player_overall_score(player))

        return {
            pos: {
                'avg': round(sum(scores) / len(scores), 1) if scores else 0,
                'count': len(scores),
            }
            for pos, scores in strengths.items()
        }