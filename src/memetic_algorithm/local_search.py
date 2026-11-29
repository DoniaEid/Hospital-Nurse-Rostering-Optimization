
import random
import copy

from shared.fitness import calculate_penalties

def local_search(individual, shifts, max_attempts=10, constraints=None):

    best_individual = copy.deepcopy(individual)

    best_hard, best_soft = calculate_penalties(best_individual, constraints)

    for attempt in range(max_attempts):

        candidate = copy.deepcopy(best_individual)

        # Choose a random operation
        operation = random.choice([
            "change",
            "swap",
            "move",
            "swap_days"
        ])

        # 1. Change: Change one nurse's shift
        if operation == "change":

            nurse_index = random.randrange(len(candidate))
            day_index = random.randrange(len(candidate[nurse_index]))

            new_shift = random.choice(shifts + ["OFF"])

            candidate[nurse_index][day_index] = new_shift


        # 2. Swap: Swap shifts between two nurses on the same day
        elif operation == "swap":

            if len(candidate) < 2:
                continue

            nurse1, nurse2 = random.sample(
                range(len(candidate)), 2
            )

            day_index = random.randrange(len(candidate[0]))

            candidate[nurse1][day_index], candidate[nurse2][day_index] = (
                candidate[nurse2][day_index],
                candidate[nurse1][day_index]
            )

        # 3. Move: Move a shift to another day for the same nurse
        elif operation == "move":

            nurse_index = random.randrange(len(candidate))

            day1, day2 = random.sample(
                range(len(candidate[nurse_index])), 2
            )

            candidate[nurse_index][day2] = candidate[nurse_index][day1]
            candidate[nurse_index][day1] = "OFF"

        # 4. Swap Days: Swap two days for the same nurse
        elif operation == "swap_days":

            nurse_index = random.randrange(len(candidate))

            day1, day2 = random.sample(
                range(len(candidate[nurse_index])), 2
            )

            candidate[nurse_index][day1], candidate[nurse_index][day2] = (
                candidate[nurse_index][day2],
                candidate[nurse_index][day1]
            )

        # Calculate candidate penalties
        candidate_hard, candidate_soft = calculate_penalties(candidate, constraints)

        # Accept only if the candidate is better
        if (
            candidate_hard < best_hard or
            (
                candidate_hard == best_hard
                and candidate_soft < best_soft
            )
        ):

            best_individual = candidate
            best_hard = candidate_hard
            best_soft = candidate_soft

    return best_individual
