from instance import load_constraints
from population import create_population
from fitness import calculate_fitness
from parent_selection import select_parents
from crossover import crossover
from mutation import mutate
from survivor_selection import select_survivors
(
    days,
    shifts,
    nurses,
    coverage,
    shift_on_requests,
    shift_off_requests,
    shift_durations,
    forbidden_shifts,
    nurse_min_minutes,
    nurse_max_minutes
) = load_constraints()


population_size = 10
max_generations = 100

population = create_population(nurses, days, shifts, population_size)


for generation in range(max_generations):

    fitness_scores = []

    for individual in population:
        fitness_scores.append(calculate_fitness(individual))

    new_population = []

    while len(new_population) < population_size:

        parent1, parent2 = select_parents(population, fitness_scores)
        child1, child2 = crossover(parent1, parent2)

        mutate(child1, shifts)
        mutate(child2, shifts)

        new_population.append(child1)
        new_population.append(child2)

    population = population + new_population

    fitness_scores = []

    for individual in population:
        fitness_scores.append(calculate_fitness(individual))

    population = select_survivors(population, fitness_scores, population_size)

    best_penalty = min(calculate_fitness(individual) for individual in population)

    print("Generation:", generation + 1, "Best Penalty:", best_penalty)


best_fitness = float("inf")
best_individual = None

for individual in population:

    fitness = calculate_fitness(individual)

    if fitness < best_fitness:
        best_fitness = fitness
        best_individual = individual


print("\nFinal Best Penalty:", best_fitness)
print("\nBest Schedule:")

for i in range(len(nurses)):
    print(nurses[i], best_individual[i])
