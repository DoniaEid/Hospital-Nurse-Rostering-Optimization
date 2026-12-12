import random


def elitism_survivor_selection(population, fitness_scores, population_size):
    ranked = sorted(zip(population, fitness_scores), key=lambda item: item[1])
    return [item[0] for item in ranked[:population_size]]


def tournament_survivor_selection(population, fitness_scores, population_size):
    selected = []
    while len(selected) < population_size:
        group = random.sample(list(zip(population, fitness_scores)), min(3, len(population)))
        selected.append(min(group, key=lambda item: item[1])[0])
    return selected


def best_survivors(population, fitness_scores, population_size, fitness_function, best_approaches):
    methods = [
        ("Elitism", elitism_survivor_selection),
        ("Tournament", tournament_survivor_selection),
    ]

    best_result = None
    best_score = float("inf")
    best_name = "N/A"

    for name, method in methods:
        selected = method(population, fitness_scores, population_size)
        score = sum(fitness_function(item) for item in selected) / len(selected)
        if score < best_score:
            best_result = selected
            best_score = score
            best_name = name

    best_approaches["Survivor Selection"] = best_name
    return best_result


def select_survivors(population, fitness_scores, population_size):
    return best_survivors(
        population,
        fitness_scores,
        population_size,
        lambda individual: fitness_scores[population.index(individual)],
        {}
    )
