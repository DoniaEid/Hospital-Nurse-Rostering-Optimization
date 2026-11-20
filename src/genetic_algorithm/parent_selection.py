import random


def select_parent(population, fitness_scores):

    i = random.choice(range(len(population)))
    j = random.choice(range(len(population)))
    k = random.choice(range(len(population)))

    best = i

    if fitness_scores[j] < fitness_scores[best]:
        best = j

    if fitness_scores[k] < fitness_scores[best]:
        best = k

    return population[best]


def select_parents(population, fitness_scores):

    parent1 = select_parent(population, fitness_scores)
    parent2 = select_parent(population, fitness_scores)

    return parent1, parent2
