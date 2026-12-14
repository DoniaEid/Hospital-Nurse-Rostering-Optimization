import random

from shared.fitness import WORST_FITNESS, add_fitness


def roulette_wheel_selection(population, fitness_scores):
    # A roulette wheel needs one positive number per individual, but fitness is
    # a (hard, soft) pair that must never be summed.  So the wheel slices are
    # built from the lexicographic RANK (best = biggest slice); individuals with
    # exactly the same fitness share the same slice.
    order = sorted(range(len(population)), key=lambda i: fitness_scores[i], reverse=True)
    weights = [0.0] * len(population)
    rank = 0
    for position, index in enumerate(order):
        if position > 0 and fitness_scores[index] != fitness_scores[order[position - 1]]:
            rank = position
        weights[index] = 0.95 ** rank
    return random.choices(population, weights=weights, k=2)


def tournament_selection(population, fitness_scores):
    first = random.sample(range(len(population)), min(3, len(population)))
    second = random.sample(range(len(population)), min(3, len(population)))
    parent1 = max(first, key=lambda i: fitness_scores[i])
    parent2 = max(second, key=lambda i: fitness_scores[i])
    return population[parent1], population[parent2]


def rank_selection(population, fitness_scores):
    ranked = sorted(zip(population, fitness_scores), key=lambda item: item[1], reverse=True)
    weights = list(range(len(ranked), 0, -1))
    choices = [item[0] for item in ranked]
    return random.choices(choices, weights=weights, k=2)


def select_best_parents(population, fitness_scores, fitness_function, best_approaches):
    methods = [
        ("Roulette Wheel", roulette_wheel_selection),
        ("Tournament", tournament_selection),
        ("Rank", rank_selection)
    ]

    best_parents = None
    best_score = WORST_FITNESS
    best_name = "N/A"

    for name, method in methods:
        parents = method(population, fitness_scores)
        score = add_fitness(fitness_function(parents[0]), fitness_function(parents[1]))
        if score > best_score:
            best_parents = parents
            best_score = score
            best_name = name

    best_approaches["Parent Selection"] = best_name
    return best_parents
