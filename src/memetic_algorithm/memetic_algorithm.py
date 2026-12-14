
from shared.fitness import WORST_FITNESS, calculate_fitness, calculate_penalties
from shared.parent_selection import select_best_parents as select_parents
from shared.crossover import best_crossover as crossover
from shared.mutation import best_mutation as mutate
from shared.survivor_selection import best_survivors as select_survivors
from memetic_algorithm.local_search import local_search


def run_memetic_algorithm(
    days, shifts, initial_population, max_generations=100,
    mutations_per_child=2, constraints=None, progress_callback=None,
    approach_stats=None
):
    population = initial_population
    population_size = len(population)

    # Check if the initial population is empty
    if population_size == 0:
        raise ValueError("Initial population cannot be empty")

    best_individual = None
    best_fitness = WORST_FITNESS
    best_approaches = {}

    def fitness(individual):
        return calculate_fitness(individual, constraints)

    for generation in range(max_generations):

        fitness_scores = [fitness(individual) for individual in population]

        current_index = fitness_scores.index(min(fitness_scores))

        if fitness_scores[current_index] < best_fitness:
            best_fitness = fitness_scores[current_index]
            best_individual = [row[:] for row in population[current_index]]

        new_population = []

        while len(new_population) < population_size:

            parent1, parent2 = select_parents(
                population, fitness_scores, fitness, best_approaches
            )

            child1, child2 = crossover(
                parent1, parent2, fitness, best_approaches
            )

            # Mutation
            for _ in range(mutations_per_child):
                child1 = mutate(child1, shifts, fitness, best_approaches)
                child2 = mutate(child2, shifts, fitness, best_approaches)

            # Local Search (Memetic Component)
            child1 = local_search(
                child1, shifts, constraints=constraints
            )

            child2 = local_search(
                child2, shifts, constraints=constraints
            )

            new_population.extend([child1, child2])

        new_population = new_population[:population_size]

        # Elitism
        combined = population + new_population
        combined.append([row[:] for row in best_individual])

        combined_scores = [fitness(individual) for individual in combined]

        # Survivor Selection
        population = select_survivors(
            combined,
            combined_scores,
            population_size,
            fitness,
            best_approaches
        )

        generation_best = min(fitness(individual) for individual in population)

        if generation_best < best_fitness:
            candidate = min(population, key=fitness)
            best_individual = [row[:] for row in candidate]
            best_fitness = generation_best

        if progress_callback is not None:
            progress_callback(
                generation + 1, max_generations, best_fitness
            )

    if approach_stats is not None:
        approach_stats.clear()
        approach_stats.update(best_approaches)

    best_hard, best_soft = calculate_penalties(
        best_individual, constraints
    )

    return best_fitness, best_hard, best_soft, best_individual
