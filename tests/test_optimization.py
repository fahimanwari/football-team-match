import random

from engine.simulation import simulate_match, get_player_overall_score
from engine.optimization.ga import calculate_fitness, selection
from engine.optimization.pso import calculate_fitness_pso, run_pso
from engine.simulation import intelligent_formation_choice


def test_ga_fitness_invalid_lineup_size_is_penalized(real_madrid_squad, tactics, match_prep):
    too_few = [0, 1, 2]  # not 11 players
    fitness = calculate_fitness(too_few, real_madrid_squad, real_madrid_squad[:11], tactics, tactics, match_prep, match_prep, simulate_match)
    assert fitness == -1000


def test_ga_fitness_valid_lineup_is_not_always_penalized(real_madrid_squad, tactics, match_prep):
    """Regression test for a real bug: simulate_match returns a 5-tuple but calculate_fitness
    used to unpack it into 4 variables, raising ValueError on every call and silently forcing
    every lineup's fitness to -1000 (the GA optimizer never actually optimized anything).
    If this test ever goes back to failing, that bug is back."""
    random.seed(7)
    fitnesses = []
    for _ in range(5):
        chromosome = random.sample(range(len(real_madrid_squad)), 11)
        fitness = calculate_fitness(
            chromosome, real_madrid_squad, real_madrid_squad[:11],
            tactics, tactics, match_prep, match_prep, simulate_match,
        )
        fitnesses.append(fitness)

    assert not all(f == -1000 for f in fitnesses), (
        "All GA fitness evaluations returned -1000 — the tuple-unpacking bug is back."
    )


def test_selection_handles_population_larger_than_chromosome_length():
    """Regression test for a real bug in roulette-wheel selection(): it built
    (chromosome, fitness) pairs as `pop[i]` instead of `pop`, where `pop` was
    already the i-th chromosome (an 11-element list) and `i` was the population
    index — so it indexed *into* an 11-item chromosome using the outer population
    index. This silently worked by luck whenever every fitness was <= 0 (an early
    return path skips the buggy line entirely), and only actually executed the
    buggy line — raising IndexError — once any individual scored positive fitness
    and the population had more than 11 members (the default GA population size
    is 50, so this was a near-certain crash on any real, evolving run)."""
    population = [[j for j in range(11)] for _ in range(20)]  # 20 > 11 chromosome length
    fitnesses = [float(i) for i in range(20)]  # real, mostly-positive fitness

    parents = selection(population, fitnesses, 6)

    assert len(parents) == 6
    assert all(len(chromosome) == 11 for chromosome in parents)


def test_fitness_evaluation_does_not_mutate_the_real_squad(real_madrid_squad, tactics, match_prep):
    """Regression test for a real bug: GA/PSO fitness ran simulate_match directly
    on the caller's player dicts, and simulate_match mutates its players in place
    (fatigue accumulates, is_injured/red_card get set). So every optimization run
    polluted the *actual squad*: players entered the final displayed match
    pre-fatigued — or already flagged with a red card from some simulated match
    nobody ever saw. Fitness evaluation must leave the squad untouched."""
    random.seed(11)
    chromosome = list(range(11))
    for _ in range(5):  # several evaluations to make fatigue/cards likely
        calculate_fitness(
            chromosome, real_madrid_squad, real_madrid_squad[:11],
            tactics, tactics, match_prep, match_prep, simulate_match,
        )

    polluted = [
        p["name"] for p in real_madrid_squad
        if p.get("fatigue", 0) > 0 or p.get("is_injured") or p.get("red_card")
    ]
    assert not polluted, f"Fitness evaluation leaked match state into the real squad: {polluted}"


def test_pso_optimizes_the_key_the_engine_actually_reads(eleven_players, tactics, match_prep):
    """Regression test for a real bug: PSO searched over a key named
    'counter_attack_preference', but engine.simulation.simulate_match only ever
    reads 'counter_attack' — so the optimizer spent effort tuning a switch that
    had zero effect on any simulated match. The returned tactics must use the
    engine's key."""
    random.seed(3)
    result = run_pso(
        eleven_players, eleven_players, match_prep, match_prep, tactics, tactics,
        simulate_match, intelligent_formation_choice, get_player_overall_score,
        num_particles=2, num_iterations=1,
    )
    assert result is not None
    assert "counter_attack" in result
    assert "counter_attack_preference" not in result
    assert isinstance(result["counter_attack"], bool)


def test_pso_fitness_returns_a_float(real_madrid_squad, tactics, match_prep):
    team1 = real_madrid_squad[:11]
    team2 = real_madrid_squad[:11]
    particle_tactics = dict(tactics)
    particle_tactics["formation"] = intelligent_formation_choice(team1)

    fitness = calculate_fitness_pso(
        particle_tactics, team1, team2, match_prep, match_prep, tactics,
        simulate_match, intelligent_formation_choice,
    )
    assert isinstance(fitness, float)
