from shared.fitness import calculate_fitness, calculate_penalties
from shared.parent_selection import select_parents
from shared.crossover import crossover
from shared.mutation import mutate
from shared.survivor_selection import select_survivors


def run_genetic_algorithm(
    days, shifts, initial_population, max_generations=100,
    mutations_per_child=2, constraints=None, progress_callback=None
):

    population = initial_population
    population_size = len(population)

    for generation in range(max_generations):

        fitness_scores = []

        for individual in population:
            fitness_scores.append(calculate_fitness(individual, constraints))

        new_population = []

        while len(new_population) < population_size:

            parent1, parent2 = select_parents(
                population, fitness_scores
            )

            child1, child2 = crossover(parent1, parent2)

            # More than one mutation per child -> better exploration
            for _ in range(mutations_per_child):
                mutate(child1, shifts)
                mutate(child2, shifts)

            new_population.append(child1)
            new_population.append(child2)

        new_population = new_population[:population_size]

        # Combine old and new populations
        population = population + new_population

        fitness_scores = []

        for individual in population:
            fitness_scores.append(calculate_fitness(individual, constraints))

        # Select survivors
        population = select_survivors(
            population,
            fitness_scores,
            population_size
        )

        best_penalty = min(
            calculate_fitness(individual, constraints)
            for individual in population
        )

        if progress_callback is not None:
            progress_callback(generation + 1, max_generations, best_penalty)

    # Find best individual
    best_individual = min(
        population,
        key=lambda ind: calculate_fitness(ind, constraints)
    )

    best_fitness = calculate_fitness(best_individual, constraints)

    best_hard, best_soft = calculate_penalties(best_individual, constraints)

    return best_fitness, best_hard, best_soft, best_individual
