from random import Random
from shared.fitness import calculate_fitness, calculate_penalties


def run_backtracking(
    days, shifts, nurses, coverage, constraints=None, progress_callback=None
):

    # Assign variables from 'connstrains' tuble
    if constraints is None:
        raise ValueError("Backtracking requires the complete constraint set.")

    (
        constraint_days,
        _shifts,
        constraint_nurses,
        coverage,
        on_requests,
        off_requests,
        durations,
        forbidden,
        min_minutes,
        _max_minutes,
        max_shifts,
        rules,
        days_off,
    ) = constraints

    # Check if the dimensions match the constraints
    if days != constraint_days or list(nurses) != list(constraint_nurses):
        raise ValueError("The supplied dimensions do not match the constraints.")

    nurse_count = len(nurses)
    nurse_index = {nurse: index for index, nurse in enumerate(nurses)}

    # eg:- required[(0, "D")] = 3 (day 0 needs 3 nurses for shift D)
    required = {(day, shift): count for day, shift, count, *_ in coverage}

    # eg:- schedule[0][0] = "D" (nurse 0 works day 0 in shift D)
    schedule = [["OFF"] * days for _ in nurses]
    
    # eg:- Nurse "A" take 5 "D" shifts
    shift_counts = [{shift: 0 for shift in shifts} for _ in nurses]
    
    # eg:- Nurse "A" worked 20 days
    worked_days = [0] * nurse_count

    # eg:- on_request[(0, 0, "D")] = 5 (nurse 0 wants to work day 0 in shift D with weight 5)
    on_request = {(nurse_index[nurse], day, shift): weight
                  for nurse, day, shift, weight in on_requests}
                  
    # eg:- off_request[(0, 0, "D")] = 5 (nurse 0 does not want to work day 0 in shift D with weight 5)
    off_request = {(nurse_index[nurse], day, shift): weight
                   for nurse, day, shift, weight in off_requests}

    shortest_shift = min(durations.values())

    # double '-' to celling the result
    minimum_days = {
        index: -(-min_minutes[nurse] // shortest_shift)
        for index, nurse in enumerate(nurses)
    }

    # Run Error if nurses less than required shifts
    for day in range(days):
        if sum(required.get((day, shift), 0) for shift in shifts) > nurse_count:
            raise ValueError(f"Day {day} requires more nurses than are available.")

    # Check if the nurse can work the shift: Day off , count,Forbidden
    def can_assign(index, day, shift):
        """Check the hard rules affected by one assignment."""
        nurse = nurses[index]
        previous_shift = schedule[index][day - 1] if day else "OFF"
        return (
            day not in days_off.get(nurse, set())
            and shift_counts[index][shift] < max_shifts[nurse].get(shift, 0)
            and shift not in forbidden.get(previous_shift, [])
        )

    # Order nurses by priority to enhance the speed
    def priority(index, day, shift):
        nurse = nurses[index]

        #Calculate consecutive shifts "No OFF"
        consecutive = 0
        previous_day = day - 1
        while previous_day >= 0 and schedule[index][previous_day] != "OFF":
            consecutive += 1
            previous_day -= 1

        # Calculate request score (Nurses requests)
        request_score = (
            -on_request.get((index, day, shift), 0)
            + off_request.get((index, day, shift), 0)
        )

        # Order by request_score, if it's equal go to the next (Lower number is better)
        return (
            request_score,
            -max(0, minimum_days[index] - worked_days[index]),
            max(0, consecutive + 1 - rules[nurse]["max_consecutive_shifts"]),
            worked_days[index],
            shift_counts[index][shift],
            index,
        )

    
    nodes_visited = 0
    def assign_day(day):
        nonlocal nodes_visited

        # Base Case
        if day == days:
            return True

        if progress_callback:
            progress_callback(day, nodes_visited)

        # Repeat each shift required times  eg:- shifts = ["D", "D", "N", "O"]
        slots = [
            shift for shift in shifts 
            for _ in range(required.get((day, shift), 0))
        ]

        # Order by number of available nurses for each shift (Lower first)
        slots.sort(key=lambda shift: sum(can_assign(index, day, shift) for index in range(nurse_count)))

        # Assign the nurses that was assigned to shift
        used_today = set()

        # Assign the shifts to deteted day
        def assign_slot(slot):
            nonlocal nodes_visited
            nodes_visited += 1

            if progress_callback and nodes_visited % 50000 == 0:
                progress_callback(day, nodes_visited)

            # go to the next day after finishing all shifts for the current day
            if slot == len(slots):
                return assign_day(day + 1)

            shift = slots[slot]

            # get all nurses that can work this shift and order them by priority
            candidates = sorted(
                (index for index in range(nurse_count)
                 if index not in used_today and can_assign(index, day, shift)),
                key=lambda index: priority(index, day, shift),
            )

            for index in candidates:
                schedule[index][day] = shift

                shift_counts[index][shift] += 1
                worked_days[index] += 1
                used_today.add(index)

                # go to the next shift in the day
                if assign_slot(slot + 1):
                    return True

                # backtrack if sheft failed to be assigned
                used_today.remove(index)
                worked_days[index] -= 1
                shift_counts[index][shift] -= 1
                schedule[index][day] = "OFF"
            return False

        return assign_slot(0)

    # Start The Algorithm
    if not assign_day(0):
        raise ValueError("No schedule satisfies the hard constraints for this instance.")

    # Backtracking gives a feasible roster. Improve it with safe same-day swaps.
    best_individual = [row[:] for row in schedule]
    best_fitness = calculate_fitness(best_individual, constraints)
    for seed in range(4):
        random = Random(seed)
        candidate = [row[:] for row in schedule]
        hard, soft = calculate_penalties(candidate, constraints)
        candidate_fitness = hard + soft
        for _ in range(5000):
            day = random.randrange(days)
            first, second = random.sample(range(nurse_count), 2)
            if candidate[first][day] == candidate[second][day]:
                continue

            candidate[first][day], candidate[second][day] = candidate[second][day], candidate[first][day]
            hard, soft = calculate_penalties(candidate, constraints)
            score = hard + soft
            if hard == 0 and score <= candidate_fitness:
                candidate_fitness = score
                if score < best_fitness:
                    best_fitness = score
                    best_individual = [row[:] for row in candidate]
            else:
                candidate[first][day], candidate[second][day] = candidate[second][day], candidate[first][day]

    hard_penalty, soft_penalty = calculate_penalties(best_individual, constraints)
    if hard_penalty:
        raise RuntimeError("Backtracking returned a roster with hard violations.")
    return best_fitness, hard_penalty, soft_penalty, best_individual
