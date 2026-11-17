from instance import load_dataset
from population import create_population
from fitness import calculate_fitness


days, shifts, nurses, coverage = load_dataset()

population = create_population(nurses, days, shifts, 10)

for i in range(len(population)):

    fitness = calculate_fitness(population[i], coverage)

    print("Individual", i + 1, "Penalty:", fitness)