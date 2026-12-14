from shared.fitness import mean_fitness


def elitism_survivor_selection(population, fitness_scores, population_size):
    ranked = sorted(
        zip(population, fitness_scores),
        key=lambda item: item[1]
    )

    return [item[0] for item in ranked[:population_size]]


def best_survivors(population, fitness_scores, population_size, fitness_function, best_approaches):

    selected = elitism_survivor_selection(
        population,
        fitness_scores,
        population_size
    )

    best_approaches["Survivor Selection"] = "Elitism"

    return selected