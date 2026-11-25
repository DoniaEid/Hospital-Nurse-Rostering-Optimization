def select_survivors(population, fitness_scores, population_size):

    sorted_population = []

    for i in range(len(population)):
        sorted_population.append([fitness_scores[i], population[i]])

    sorted_population.sort(key=lambda x: x[0])
    new_population = []

    for i in range(population_size):
        new_population.append(sorted_population[i][1])

    return new_population