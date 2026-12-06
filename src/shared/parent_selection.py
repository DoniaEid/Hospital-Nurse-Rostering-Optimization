# # using roulette wheel selection  --> lowest penalty
import random

def select_parent(population, fitness_scores):

    weights = []

    for fitness in fitness_scores:
        weights.append(1 / (1 + fitness))

    parent = random.choices(population,weights=weights,k=1)[0]
    return parent

def select_parents(population, fitness_scores):

    parent1 = select_parent(population, fitness_scores)
    parent2 = select_parent(population, fitness_scores)

    return parent1, parent2
