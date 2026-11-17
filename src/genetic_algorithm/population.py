import random


def create_individual(nurses, days, shifts):

    individual = []

    for nurse in nurses:

        schedule = []

        for day in range(days):

            shift = random.choice(shifts + ["OFF"])

            schedule.append(shift)

        individual.append(schedule)

    return individual


def create_population(nurses, days, shifts, population_size):

    population = []

    for i in range(population_size):

        individual = create_individual(nurses, days, shifts)

        population.append(individual)

    return population