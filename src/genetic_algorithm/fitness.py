def calculate_fitness(individual, coverage):

    penalty = 0

    for requirement in coverage:

        day = requirement[0]
        shift = requirement[1]
        required = requirement[2]
        under_weight = requirement[3]
        over_weight = requirement[4]

        assigned = 0

        for nurse in individual:

            if nurse[day] == shift:
                assigned += 1

        if assigned < required:

            penalty += (required - assigned) * under_weight

        elif assigned > required:

            penalty += (assigned - required) * over_weight

    return penalty