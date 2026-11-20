import random

def crossover(parent1, parent2):

    child1 = []
    child2 = []

    point = random.choice(range(1, len(parent1[0])))

    for i in range(len(parent1)):

        part1 = parent1[i][:point]
        part2 = parent2[i][point:]

        part3 = parent2[i][:point]
        part4 = parent1[i][point:]

        child1.append(part1 + part2)
        child2.append(part3 + part4)

    return child1, child2