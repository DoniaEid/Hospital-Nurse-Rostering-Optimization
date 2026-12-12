
import random
import copy

from shared.fitness import calculate_fitness


def local_search(individual, shifts, max_attempts=10, constraints=None):

    best_individual = copy.deepcopy(individual)

    # Check if the schedule is empty
    if not best_individual or not best_individual[0]:
        return best_individual

    best_score = calculate_fitness(best_individual, constraints)

    for attempt in range(max_attempts):

        candidates = []

        # Available operations
        operations = ["change", "swap"]

        if len(best_individual[0]) >= 2:
            operations.extend(["move", "swap_days"])

        # Try every operation
        for operation in operations:

            candidate = copy.deepcopy(best_individual)

            # 1. Change: Change one nurse's shift
            if operation == "change":

                nurse_index = random.randrange(len(candidate))
                day_index = random.randrange(len(candidate[nurse_index]))

                possible_shifts = [
                    shift for shift in shifts + ["OFF"]
                    if shift != candidate[nurse_index][day_index]
                ]

                if not possible_shifts:
                    continue

                new_shift = random.choice(possible_shifts)
                candidate[nurse_index][day_index] = new_shift

            # 2. Swap: Swap shifts between two nurses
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

            # 3. Move: Move a shift to another day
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

            candidate_score = calculate_fitness(candidate, constraints)

            candidates.append((candidate_score, candidate))

        # Select the best candidate
        if candidates:

            candidate_score, candidate = min(
                candidates, key=lambda item: item[0]
            )

            if candidate_score < best_score:
                best_individual = candidate
                best_score = candidate_score
            else:
                break

    return best_individual
