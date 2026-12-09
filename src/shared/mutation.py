import copy
import random
from shared.fitness import calculate_fitness


def random_reset_mutation(individual, shifts):
    nurse = random.randrange(len(individual))
    day = random.randrange(len(individual[nurse]))
    choices = shifts + ["OFF"]
    choices.remove(individual[nurse][day])
    individual[nurse][day] = random.choice(choices)
    return individual


def swap_days_mutation(individual, shifts=None):
    nurse = random.randrange(len(individual))
    if len(individual[nurse]) > 1:
        day1, day2 = random.sample(range(len(individual[nurse])), 2)
        individual[nurse][day1], individual[nurse][day2] = individual[nurse][day2], individual[nurse][day1]
    return individual


def swap_nurses_mutation(individual, shifts=None):
    if len(individual) > 1:
        nurse1, nurse2 = random.sample(range(len(individual)), 2)
        day = random.randrange(len(individual[nurse1]))
        individual[nurse1][day], individual[nurse2][day] = individual[nurse2][day], individual[nurse1][day]
    return individual


def best_mutation(individual, shifts, fitness_function, best_approaches):
    methods = [
        ("Random Reset", random_reset_mutation),
        ("Swap Days", swap_days_mutation),
        ("Swap Nurses", swap_nurses_mutation)
    ]

    best_result = individual
    best_score = fitness_function(individual)
    best_name = "N/A"

    for name, method in methods:
        candidate = method(copy.deepcopy(individual), shifts)
        score = fitness_function(candidate)
        if score < best_score:
            best_result = candidate
            best_score = score
            best_name = name

    best_approaches["Mutation"] = best_name
    return best_result


def mutate(individual, shifts):
    return best_mutation(
        individual,
        shifts,
        calculate_fitness,
        {}
    )
