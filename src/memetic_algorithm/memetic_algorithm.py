
from genetic_algorithm.fitness import calculate_fitness, calculate_penalties
from genetic_algorithm.parent_selection import select_parents
from genetic_algorithm.crossover import crossover
from genetic_algorithm.mutation import mutate
from genetic_algorithm.survivor_selection import select_survivors
from memetic_algorithm.local_search import local_search


def run_memetic_algorithm(
    days, shifts, initial_population, max_generations=100
):

    population = initial_population
    population_size = len(population)

    for generation in range(max_generations):

        fitness_scores = []

        for individual in population:
            fitness_scores.append(calculate_fitness(individual))

        new_population = []

        while len(new_population) < population_size:

            parent1, parent2 = select_parents(
                population, fitness_scores
            )

            child1, child2 = crossover(parent1, parent2)

            mutate(child1, shifts)
            mutate(child2, shifts)

            # Apply Local Search
            child1 = local_search(child1, shifts)
            child2 = local_search(child2, shifts)

            new_population.append(child1)
            new_population.append(child2)

        new_population = new_population[:population_size]

        # Combine old and new populations
        population = population + new_population

        fitness_scores = []

        for individual in population:
            fitness_scores.append(calculate_fitness(individual))

        # Select survivors
        population = select_survivors(
            population,
            fitness_scores,
            population_size
        )

        best_penalty = min(
            calculate_fitness(individual)
            for individual in population
        )

        print(
            "MA Generation:", generation + 1,
            "Best Penalty:", best_penalty
        )

    # Find best individual
    best_individual = min(
        population,
        key=calculate_fitness
    )

    best_fitness = calculate_fitness(best_individual)

    best_hard, best_soft = calculate_penalties(best_individual)

    return best_fitness, best_hard, best_soft, best_individual
