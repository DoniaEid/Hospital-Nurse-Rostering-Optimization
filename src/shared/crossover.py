import random
from shared.fitness import calculate_fitness


def one_point_crossover(parent1, parent2):
    point = random.randint(1, len(parent1[0]) - 1)
    child1, child2 = [], []
    for row1, row2 in zip(parent1, parent2):
        child1.append(row1[:point] + row2[point:])
        child2.append(row2[:point] + row1[point:])
    return child1, child2


def two_point_crossover(parent1, parent2):
    days = len(parent1[0])
    if days < 3:
        return one_point_crossover(parent1, parent2)
    point1, point2 = sorted(random.sample(range(1, days), 2))
    child1, child2 = [], []
    for row1, row2 in zip(parent1, parent2):
        child1.append(row1[:point1] + row2[point1:point2] + row1[point2:])
        child2.append(row2[:point1] + row1[point1:point2] + row2[point2:])
    return child1, child2


def uniform_crossover(parent1, parent2):
    child1, child2 = [], []
    for row1, row2 in zip(parent1, parent2):
        new1, new2 = [], []
        for a, b in zip(row1, row2):
            if random.random() < 0.5:
                new1.append(a)
                new2.append(b)
            else:
                new1.append(b)
                new2.append(a)
        child1.append(new1)
        child2.append(new2)
    return child1, child2


def best_crossover(parent1, parent2, fitness_function, best_approaches):
    methods = [
        ("One-Point", one_point_crossover),
        ("Two-Point", two_point_crossover),
        ("Uniform", uniform_crossover)
    ]

    best_children = None
    best_score = float("inf")
    best_name = "N/A"

    for name, method in methods:
        children = method(parent1, parent2)
        score = fitness_function(children[0]) + fitness_function(children[1])
        if score < best_score:
            best_children = children
            best_score = score
            best_name = name

    best_approaches["Crossover"] = best_name
    return best_children


def crossover(parent1, parent2):
    return best_crossover(
        parent1,
        parent2,
        calculate_fitness,
        {}
    )
