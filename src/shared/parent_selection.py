import random


def roulette_wheel_selection(population, fitness_scores):
    weights = [1 / (1 + max(0, score)) for score in fitness_scores]
    return random.choices(population, weights=weights, k=2)


def tournament_selection(population, fitness_scores):
    first = random.sample(range(len(population)), min(3, len(population)))
    second = random.sample(range(len(population)), min(3, len(population)))
    parent1 = min(first, key=lambda i: fitness_scores[i])
    parent2 = min(second, key=lambda i: fitness_scores[i])
    return population[parent1], population[parent2]


def rank_selection(population, fitness_scores):
    ranked = sorted(zip(population, fitness_scores), key=lambda item: item[1])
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
    best_score = float("inf")
    best_name = "N/A"

    for name, method in methods:
        parents = method(population, fitness_scores)
        score = fitness_function(parents[0]) + fitness_function(parents[1])
        if score < best_score:
            best_parents = parents
            best_score = score
            best_name = name

    best_approaches["Parent Selection"] = best_name
    return best_parents


def select_parents(population, fitness_scores):
    return select_best_parents(
        population,
        fitness_scores,
        lambda individual: fitness_scores[population.index(individual)],
        {}
    )
