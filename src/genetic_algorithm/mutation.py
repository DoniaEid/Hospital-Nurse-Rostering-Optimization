import random

def mutate(individual, shifts):

    nurse = random.choice(individual)
    day = random.choice(range(len(nurse)))

    nurse[day] = random.choice(shifts + ["OFF"])

    return individual