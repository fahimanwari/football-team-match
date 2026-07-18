import random
# from app import simulate_match, intelligent_formation_choice, select_best_players # Removed circular import

def calculate_fitness(chromosome_indices, all_players, team2_players, team1_fixed_tactics, team2_fixed_tactics, team1_fixed_match_prep, team2_fixed_match_prep, simulate_match_func, num_simulations=3):
    # Ensure chromosome_indices has 11 unique players
    if len(set(chromosome_indices)) != 11:
        return -1000 # Penalize invalid lineups

    # Extract selected players for Team 1 based on the chromosome
    try:
        team1_selected_players = []
        for idx in chromosome_indices:
            if idx >= len(all_players):
                return -1000
            player = all_players[idx]
            if not isinstance(player, dict):
                return -1000
            # Ensure all required attributes exist
            required_attrs = ['physical', 'technical', 'mental', 'advanced']
            if not all(attr in player for attr in required_attrs):
                return -1000
            team1_selected_players.append(player)
    except Exception as e:
        return -1000

    # For simplicity, for GA, we'll fix opponent players and tactics for the fitness evaluation.
    # In a real scenario, you might want to run multiple simulations against different opponents/tactics.

    # Run the simulation
    # Note: simulate_match expects a complete 11-player lineup for both teams.
    # Ensure team1_selected_players has exactly 11 players.
    if len(team1_selected_players) != 11:
        return -1000 # Severe penalty if the lineup isn't 11 players

    # Validate team2_players
    if not team2_players or len(team2_players) != 11:
        return -1000

    # Validate tactical settings
    if not team1_fixed_tactics or not team2_fixed_tactics:
        return -1000

    # Validate match preparation settings
    if not team1_fixed_match_prep or not team2_fixed_match_prep:
        return -1000

    # A single simulated match is an extremely noisy fitness signal (one lucky
    # bounce can outrank a genuinely better lineup), so average several
    # simulations per evaluation. Each simulation gets shallow copies of every
    # player dict: simulate_match mutates its players in place (fatigue,
    # is_injured, red_card — see Phase 8), so simulating with the caller's real
    # dicts would leak one evaluation's fatigue/red cards into the next AND into
    # the caller's actual squad, permanently. The engine only writes top-level
    # keys, so dict(p) is a sufficient copy.
    total_fitness = 0.0
    for _ in range(num_simulations):
        try:
            result = simulate_match_func(
                [dict(p) for p in team1_selected_players],
                [dict(p) for p in team2_players], # Fixed opponent players
                team1_fixed_tactics, # Fixed tactics for Team 1 (GA will optimize players based on this)
                team2_fixed_tactics, # Fixed opponent tactics
                team1_fixed_match_prep, # Fixed match prep for Team 1
                team2_fixed_match_prep # Fixed opponent match prep
            )
            if result is None or any(r is None for r in result[:2]):
                return -1000
            team1_goals, team2_goals, advice_log, match_stats, _ = result
        except Exception as e:
            return -1000

        # Multi-objective fitness: tune these weights as desired
        try:
            fitness = team1_goals - team2_goals
            # Add bonuses/penalties for other stats (tune weights as needed)
            fitness += match_stats['team1'].get('possession', 0) * 0.05  # Bonus for possession
            fitness += match_stats['team1'].get('shots_on_target', 0) * 0.2  # Bonus for shots on target
            fitness -= match_stats['team1'].get('fouls', 0) * 0.1  # Penalty for fouls
        except Exception as e:
            # Fallback to just goal difference
            fitness = team1_goals - team2_goals
        total_fitness += fitness

    return total_fitness / num_simulations

def create_initial_population(population_size, num_players_in_squad):
    population = []
    while len(population) < population_size:
        # Generate 11 unique indices for a lineup
        lineup = random.sample(range(num_players_in_squad), 11)
        population.append(lineup)
    return population

def selection(population, fitnesses, num_parents_to_select):
    # Roulette wheel selection
    total_fitness = sum(max(0, f) for f in fitnesses) # Ensure positive fitness for selection
    if total_fitness == 0: # Handle case where all fitnesses are non-positive
        return random.sample(population, num_parents_to_select)

    selected_parents = []
    # Create a list of (chromosome, fitness) pairs, filtering out negative fitness for selection probability
    weighted_population = [(pop, max(0, fitnesses[i])) for i, pop in enumerate(population)]
    
    # If all fitnesses are 0 after max(0,f), fall back to random selection
    if sum(w[1] for w in weighted_population) == 0:
        return random.sample(population, num_parents_to_select)

    for _ in range(num_parents_to_select):
        pick = random.uniform(0, sum(w[1] for w in weighted_population))
        current = 0
        for chromosome, fitness in weighted_population:
            current += fitness
            if current > pick:
                selected_parents.append(chromosome)
                break
    return selected_parents

def crossover(parent1, parent2, num_players_in_squad):
    # Two-point crossover
    size = len(parent1)
    if size < 2: # Handle cases where crossover isn't meaningful
        return parent1, parent2
    
    p1, p2 = sorted(random.sample(range(size), 2))
    
    child1 = parent1[:p1] + parent2[p1:p2] + parent1[p2:]
    child2 = parent2[:p1] + parent1[p1:p2] + parent2[p2:]

    # Repair function to ensure uniqueness and correct size (11 players)
    # This is critical for lineup optimization
    def repair_chromosome(child, all_squad_indices):
        unique_child = list(set(child))
        missing_count = 11 - len(unique_child)
        
        if missing_count > 0:
            # Find players not in the child and add missing ones randomly
            available_for_fill = [idx for idx in all_squad_indices if idx not in unique_child]
            random.shuffle(available_for_fill)
            unique_child.extend(available_for_fill[:missing_count])
        elif len(unique_child) > 11:
            # If too many unique players (due to set conversion from invalid crossover), truncate randomly
            unique_child = random.sample(unique_child, 11)
        
        return unique_child

    all_squad_indices = list(range(num_players_in_squad))
    child1 = repair_chromosome(child1, all_squad_indices)
    child2 = repair_chromosome(child2, all_squad_indices)
    
    return child1, child2

def mutation(chromosome, mutation_rate, num_players_in_squad):
    # Swap mutation
    if random.random() < mutation_rate:
        idx1, idx2 = random.sample(range(len(chromosome)), 2)
        chromosome[idx1], chromosome[idx2] = chromosome[idx2], chromosome[idx1]

        # Ensure no duplicates after swap mutation
        # This part might be tricky if the swap accidentally creates a duplicate if the squad is small.
        # A safer mutation is to replace a player with a random NEW player from the squad not in the current lineup.
        
        # Safer mutation: replace a random player in lineup with a random player from squad not in lineup
        player_to_remove_idx = random.randrange(len(chromosome))
        current_lineup_players = set(chromosome)
        
        available_players_for_mutation = [
            idx for idx in range(num_players_in_squad) if idx not in current_lineup_players
        ]
        
        if available_players_for_mutation:
            player_to_add_idx = random.choice(available_players_for_mutation)
            chromosome[player_to_remove_idx] = player_to_add_idx
    return chromosome

def run_ga(all_players_squad, team2_players_fixed, team1_tactics_fixed, team2_tactics_fixed, team1_match_prep_fixed, team2_match_prep_fixed,
           simulate_match_func, intelligent_formation_choice_func, select_best_players_func, # New arguments
           population_size=30, num_generations=40, mutation_rate=0.05, crossover_rate=0.8):
    # Defaults were 50/100 back when fitness ran a single simulation; with
    # calculate_fitness now averaging 3 simulations per evaluation, 30/40 keeps
    # total runtime in the same ballpark while each evaluation is far less noisy —
    # a better trade than many generations chasing lucky one-off results.
    num_players_in_squad = len(all_players_squad)
    # Population size management for large squads
    if num_players_in_squad > 25:
        population_size = 20
        num_generations = 30
    if num_players_in_squad < 11:
        raise ValueError("Squad must have at least 11 players for GA.")

    population = create_initial_population(population_size, num_players_in_squad)
    best_chromosome = None
    best_fitness = -float('inf')

    for generation in range(num_generations):
        fitnesses = [calculate_fitness(chrom, all_players_squad, team2_players_fixed, team1_tactics_fixed, team2_tactics_fixed, team1_match_prep_fixed, team2_match_prep_fixed, simulate_match_func) for chrom in population]
        
        # Update overall best
        current_best_fitness = max(fitnesses)
        current_best_chromosome = population[fitnesses.index(current_best_fitness)]

        if current_best_fitness > best_fitness:
            best_fitness = current_best_fitness
            best_chromosome = current_best_chromosome

        # Selection
        parents = selection(population, fitnesses, population_size // 2) # Select half population as parents

        # Crossover and Mutation to create next generation
        next_population = []
        # Ensure that selected parents are 11 unique players
        cleaned_parents = []
        for p in parents:
            if len(set(p)) == 11:
                cleaned_parents.append(p)
            else:
                # Re-generate invalid parents
                cleaned_parents.append(random.sample(range(num_players_in_squad), 11))
        parents = cleaned_parents # Use cleaned parents

        while len(next_population) < population_size:
            parent1 = random.choice(parents)
            parent2 = random.choice(parents)
            
            if random.random() < crossover_rate:
                child1, child2 = crossover(parent1, parent2, num_players_in_squad)
            else:
                child1, child2 = parent1, parent2 # No crossover, just copy parents

            child1 = mutation(child1, mutation_rate, num_players_in_squad)
            child2 = mutation(child2, mutation_rate, num_players_in_squad)
            
            # Ensure children are unique and 11 players before adding to next_population
            if len(set(child1)) == 11 and child1 not in next_population: # Check for uniqueness in players and in population
                next_population.append(child1)
            if len(next_population) < population_size and len(set(child2)) == 11 and child2 not in next_population:
                next_population.append(child2)
        
        population = next_population[:population_size] # Ensure population size is maintained

    return best_chromosome

# Helper functions for GA operators will be added here in subsequent steps 