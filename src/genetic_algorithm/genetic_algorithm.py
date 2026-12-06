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
    best_individual = None
    best_fitness = float("inf")

    for generation in range(max_generations):

        fitness_scores = []

        for individual in population:
            fitness_scores.append(calculate_fitness(individual, constraints))

        # Save the best individual
        current_best_index = fitness_scores.index(min(fitness_scores))
        current_best = population[current_best_index]
        current_fitness = fitness_scores[current_best_index]

        if current_fitness < best_fitness:
            best_fitness = current_fitness
            best_individual = [row[:] for row in current_best]

        new_population = []

        while len(new_population) < population_size:

            parent1, parent2 = select_parents(
                population, fitness_scores
            )

            child1, child2 = crossover(parent1, parent2)

           
            for i in range(mutations_per_child):
                mutate(child1, shifts)
                mutate(child2, shifts)

            new_population.append(child1)
            new_population.append(child2)

        new_population = new_population[:population_size]

        # Combine old and new populations
        population = population + new_population

        # Keep the best individual (Elitism)
        population.append([row[:] for row in best_individual])

        fitness_scores = []

        for individual in population:
            fitness_scores.append(calculate_fitness(individual, constraints))

        # Select survivors
        population = select_survivors(
            population,
            fitness_scores,
            population_size
        )

        if progress_callback is not None:
            progress_callback(generation + 1, max_generations, best_fitness)

    best_hard, best_soft = calculate_penalties(best_individual, constraints)

    return best_fitness, best_hard, best_soft, best_individual