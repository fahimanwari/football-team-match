import random
# from app import simulate_match, intelligent_formation_choice, get_player_overall_score # Removed circular import

class Particle:
    def __init__(self, bounds, categorical_options):
        self.position = {}
        self.velocity = {}
        self.pBest_position = {}
        self.pBest_fitness = -float('inf')

        # Initialize continuous parameters with proper bounds and velocities
        for param, (min_val, max_val) in bounds.items():
            if param in ['pressing_intensity', 'defensive_line_height', 'attacking_width']:
                self.position[param] = random.randint(min_val, max_val)
                # Initialize velocity based on parameter range
                param_range = max_val - min_val
                self.velocity[param] = random.uniform(-param_range * 0.1, param_range * 0.1)
            elif param in ['counter_attack', 'offside_trap']:
                # Boolean parameters: store as 0 or 1, but handle as discrete
                self.position[param] = random.choice([0, 1])
                self.velocity[param] = 0  # No velocity for discrete parameters

        # Initialize categorical parameters
        for cat_param, options in categorical_options.items():
            self.position[cat_param] = random.choice(options)
            self.velocity[cat_param] = 0  # No velocity for categorical parameters

        # Initialize formation (will be set by intelligent_formation_choice)
        self.position['formation'] = '4-3-3'
        self.velocity['formation'] = 0

        self.pBest_position = self.position.copy()

def calculate_fitness_pso(tactical_settings_particle, team1_players_fixed, team2_players_fixed,
                         team1_match_prep_fixed, team2_match_prep_fixed, team2_tactical_settings,
                         simulate_match_func, intelligent_formation_choice_func, num_simulations=3):
    """
    Calculate fitness for PSO particle with robust error handling.

    Averages several simulations per evaluation (a single match is far too noisy
    to rank tactics by), and simulates on shallow copies of every player dict —
    simulate_match mutates players in place (fatigue/is_injured/red_card), so
    using the caller's real dicts would leak state between evaluations and into
    the caller's actual squad.
    """
    try:
        # Ensure tactical_settings_particle has all required parameters
        current_team1_tactics = tactical_settings_particle.copy()
        
        # Set formation if missing
        if 'formation' not in current_team1_tactics or current_team1_tactics['formation'] is None:
            current_team1_tactics['formation'] = intelligent_formation_choice_func(team1_players_fixed)
        
        # Ensure boolean parameters are properly set
        if 'counter_attack' in current_team1_tactics:
            current_team1_tactics['counter_attack'] = bool(current_team1_tactics['counter_attack'])
        if 'offside_trap' in current_team1_tactics:
            current_team1_tactics['offside_trap'] = bool(current_team1_tactics['offside_trap'])
        
        # Ensure categorical parameters have valid values
        categorical_defaults = {
            'passing_style': 'Balanced',
            'attacking_flanks': 'Both',
            'defensive_pressure': 'Sit Back'
        }
        
        for param, default_value in categorical_defaults.items():
            if param not in current_team1_tactics or current_team1_tactics[param] is None:
                current_team1_tactics[param] = default_value
        
        # Simulate several matches and average the fitness
        total_fitness = 0.0
        for _ in range(num_simulations):
            team1_goals, team2_goals, _, match_stats, _ = simulate_match_func(
                [dict(p) for p in team1_players_fixed],
                [dict(p) for p in team2_players_fixed],
                current_team1_tactics,
                team2_tactical_settings,
                team1_match_prep_fixed,
                team2_match_prep_fixed
            )

            # Multi-objective fitness calculation with proper weighting
            goal_diff = team1_goals - team2_goals

            # Get match statistics with safe defaults
            team1_stats = match_stats.get('team1', {})
            possession_bonus = team1_stats.get('possession', 50) * 0.02  # Small bonus for possession
            shots_bonus = team1_stats.get('shots_on_target', 0) * 0.3    # Bonus for shots on target
            fouls_penalty = team1_stats.get('fouls', 0) * 0.15          # Penalty for fouls

            total_fitness += goal_diff + possession_bonus + shots_bonus - fouls_penalty

        return total_fitness / num_simulations
        
    except Exception as e:
        print(f"[PSO] Error in fitness calculation: {e}")
        # Return a poor but not catastrophic fitness to allow recovery
        return -5.0

def run_pso(team1_players_squad, team2_players_fixed, team1_match_prep_fixed, team2_match_prep_fixed,
            team1_tactical_settings, team2_tactical_settings, simulate_match_func, 
            intelligent_formation_choice_func, get_player_overall_score_func,
            num_particles=8, num_iterations=5, w=0.7, c1=1.5, c2=1.5):
    """
    Enhanced PSO implementation with proper handling of mixed parameter types
    """
    
    # Adaptive swarm size based on team size and complexity
    squad_size = len(team1_players_squad)
    if squad_size > 25:
        num_particles = 6
        num_iterations = 3
        print(f"[PSO] Large squad ({squad_size} players). Using {num_particles} particles, {num_iterations} iterations.")
    elif squad_size > 15:
        num_particles = 10
        num_iterations = 6
        print(f"[PSO] Medium squad ({squad_size} players). Using {num_particles} particles, {num_iterations} iterations.")
    else:
        print(f"[PSO] Small squad ({squad_size} players). Using {num_particles} particles, {num_iterations} iterations.")

    # Define parameter bounds and types
    continuous_bounds = {
        'pressing_intensity': (0, 100),
        'defensive_line_height': (0, 100),
        'attacking_width': (0, 100)
    }
    
    # NOTE: the key must be 'counter_attack' — that's what engine.simulation.
    # simulate_match actually reads. This was 'counter_attack_preference' for a
    # long time, which the engine silently ignored: PSO spent effort "optimizing"
    # a switch that had zero effect on any simulated match.
    discrete_bounds = {
        'counter_attack': (0, 1),
        'offside_trap': (0, 1)
    }
    
    categorical_options = {
        'passing_style': ['Short', 'Long', 'Balanced'],
        'attacking_flanks': ['Left', 'Right', 'Both', 'Center'],
        'defensive_pressure': ['High Press', 'Balanced', 'Sit Back']
    }
    
    # Combine bounds for particle initialization
    all_bounds = {**continuous_bounds, **discrete_bounds}
    
    # Initialize particles
    particles = [Particle(all_bounds, categorical_options) for _ in range(num_particles)]
    gBest_position = None
    gBest_fitness = -float('inf')
    
    # Track convergence
    iteration_logs = []
    stagnation_counter = 0
    last_best_fitness = -float('inf')
    
    print("Starting Enhanced Particle Swarm Optimization...")
    
    for iteration in range(num_iterations):
        print(f"[PSO] Iteration {iteration + 1}/{num_iterations}")
        
        # Evaluate all particles
        for i, particle in enumerate(particles):
            try:
                # Prepare tactics for evaluation
                current_tactics = particle.position.copy()
                
                # Convert discrete parameters to boolean
                current_tactics['counter_attack'] = bool(current_tactics['counter_attack'])
                current_tactics['offside_trap'] = bool(current_tactics['offside_trap'])
                
                # Evaluate fitness
                fitness = calculate_fitness_pso(
                    current_tactics, team1_players_squad, team2_players_fixed,
                    team1_match_prep_fixed, team2_match_prep_fixed, team2_tactical_settings,
                    simulate_match_func, intelligent_formation_choice_func
                )
                
                # Update personal best
                if fitness > particle.pBest_fitness:
                    particle.pBest_fitness = fitness
                    particle.pBest_position = particle.position.copy()
                
                # Update global best
                if fitness > gBest_fitness:
                    gBest_fitness = fitness
                    gBest_position = particle.position.copy()
                    print(f"[PSO] New global best: {fitness:.2f}")
                
            except Exception as e:
                print(f"[PSO] Error evaluating particle {i}: {e}")
                continue
        
        # Check for stagnation
        if abs(gBest_fitness - last_best_fitness) < 0.01:
            stagnation_counter += 1
        else:
            stagnation_counter = 0
            last_best_fitness = gBest_fitness
        
        # Adaptive mutation if stagnated
        if stagnation_counter >= 2:
            print("[PSO] Detected stagnation, applying adaptive mutation...")
            for particle in particles:
                # Mutate categorical parameters more aggressively
                for cat_param, options in categorical_options.items():
                    if random.random() < 0.3:  # 30% chance
                        particle.position[cat_param] = random.choice(options)
                
                # Add small random perturbation to continuous parameters
                for param in continuous_bounds:
                    if random.random() < 0.2:  # 20% chance
                        current_val = particle.position[param]
                        perturbation = random.uniform(-10, 10)
                        new_val = max(0, min(100, current_val + perturbation))
                        particle.position[param] = int(round(new_val))
            stagnation_counter = 0
        
        # Update particle velocities and positions
        for particle in particles:
            # Update continuous parameters using standard PSO
            for param, (min_val, max_val) in continuous_bounds.items():
                r1, r2 = random.random(), random.random()
                
                cognitive_component = c1 * r1 * (particle.pBest_position[param] - particle.position[param])
                social_component = c2 * r2 * (gBest_position[param] - particle.position[param])
                
                particle.velocity[param] = w * particle.velocity[param] + cognitive_component + social_component
                
                # Update position with bounds checking
                new_position = particle.position[param] + particle.velocity[param]
                particle.position[param] = max(min_val, min(max_val, int(round(new_position))))
            
            # Update discrete parameters (boolean-like)
            for param in discrete_bounds:
                if random.random() < 0.1:  # 10% chance to flip
                    particle.position[param] = 1 - particle.position[param]
            
            # Mutate categorical parameters with decreasing probability
            mutation_rate = max(0.05, 0.2 * (1 - iteration / num_iterations))
            for cat_param, options in categorical_options.items():
                if random.random() < mutation_rate:
                    particle.position[cat_param] = random.choice(options)
        
        # Log iteration results
        if gBest_position:
            iteration_logs.append({
                'iteration': iteration + 1,
                'fitness': gBest_fitness,
                'tactics': gBest_position.copy()
            })
            
            print(f"[PSO] Iteration {iteration + 1}: Best fitness = {gBest_fitness:.2f}")
    
    # Prepare final result
    if gBest_position:
        final_tactics = gBest_position.copy()
        
        # Ensure proper data types
        final_tactics['counter_attack'] = bool(final_tactics['counter_attack'])
        final_tactics['offside_trap'] = bool(final_tactics['offside_trap'])
        
        # Set formation
        final_tactics['formation'] = intelligent_formation_choice_func(team1_players_squad)
        
        print(f"[PSO] Optimization completed. Final fitness: {gBest_fitness:.2f}")
        return final_tactics
    else:
        print("[PSO] Optimization failed to find valid solution")
        return None