"""Hard-constraint backtracking solver for nurse rostering."""

from random import Random

from shared.fitness import calculate_fitness, calculate_penalties


def run_backtracking(
    days, shifts, nurses, coverage, shift_on_requests=None,
    shift_off_requests=None, shift_durations=None, forbidden_shifts=None,
    nurse_min_minutes=None, nurse_max_minutes=None, constraints=None,
    progress_callback=None, improvement_seeds=4, improvement_iterations=5000,
):
    """Build a coverage-exact roster satisfying every hard constraint.

    Candidate ordering gives preference to requested shifts and nurses below
    their minimum workload, reducing soft fitness without weakening the
    depth-first backtracking search.
    """
    if constraints is None:
        raise ValueError("Backtracking requires the complete constraint set.")

    (
        constraint_days, _constraint_shifts, constraint_nurses, _coverage,
        on_requests, off_requests, durations, forbidden, min_minutes,
        _max_minutes, max_shifts, rules, days_off,
    ) = constraints
    if days != constraint_days or list(nurses) != list(constraint_nurses):
        raise ValueError("The supplied dimensions do not match the constraints.")

    # Use the canonical constraint set so no hard rule can be omitted by a
    # partial function call.
    shift_durations = durations
    forbidden_shifts = forbidden
    shift_on_requests = on_requests
    shift_off_requests = off_requests
    nurse_min_minutes = min_minutes

    nurse_count = len(nurses)
    nurse_to_index = {nurse: index for index, nurse in enumerate(nurses)}
    requirements = {(day, shift): required for day, shift, required, *_ in coverage}
    schedule = [["OFF"] * days for _ in nurses]
    assigned_by_shift = [{shift: 0 for shift in shifts} for _ in nurses]
    worked_days = [0] * nurse_count

    on_weight = {(nurse_to_index[nurse], day, shift): weight
                 for nurse, day, shift, weight in shift_on_requests}
    off_weight = {(nurse_to_index[nurse], day, shift): weight
                  for nurse, day, shift, weight in shift_off_requests}
    shortest_shift = min(shift_durations.values())
    minimum_work_days = {
        index: (nurse_min_minutes[nurse] + shortest_shift - 1) // shortest_shift
        for index, nurse in enumerate(nurses)
    }

    for day in range(days):
        if sum(requirements.get((day, shift), 0) for shift in shifts) > nurse_count:
            raise ValueError(f"Day {day} requires more nurses than are available.")

    def allowed(nurse_index, day, shift):
        """Test hard rules that are decidable for one roster cell."""
        nurse = nurses[nurse_index]
        return (
            day not in days_off.get(nurse, set())
            and assigned_by_shift[nurse_index][shift] < max_shifts[nurse].get(shift, 0)
            and (day == 0 or shift not in forbidden_shifts.get(schedule[nurse_index][day - 1], []))
        )

    def candidate_key(nurse_index, day, shift):
        nurse = nurses[nurse_index]
        request_gain = on_weight.get((nurse_index, day, shift), 0)
        request_cost = off_weight.get((nurse_index, day, shift), 0)
        minimum_gap = max(0, minimum_work_days[nurse_index] - worked_days[nurse_index])
        consecutive = 0
        previous_day = day - 1
        while previous_day >= 0 and schedule[nurse_index][previous_day] != "OFF":
            consecutive += 1
            previous_day -= 1
        run_overflow = max(0, consecutive + 1 - rules[nurse]["max_consecutive_shifts"])
        return (
            -request_gain + request_cost, -minimum_gap, run_overflow,
            worked_days[nurse_index], assigned_by_shift[nurse_index][shift], nurse_index,
        )

    def tomorrow_is_feasible(day):
        """Forward-check the next day before descending into it."""
        if day == days - 1:
            return True
        next_day = day + 1
        return all(
            sum(allowed(index, next_day, shift) for index in range(nurse_count))
            >= requirements.get((next_day, shift), 0)
            for shift in shifts
        )

    nodes_visited = 0

    def assign_day(day):
        nonlocal nodes_visited
        if day == days:
            return True
        if progress_callback is not None:
            progress_callback(day, nodes_visited)

        slots = [
            shift for shift in shifts
            for _ in range(requirements.get((day, shift), 0))
        ]
        # Most constrained slots first greatly reduces needless backtracking.
        slots.sort(key=lambda shift: sum(allowed(index, day, shift)
                                        for index in range(nurse_count)))
        used_today = set()

        def assign_slot(slot_index):
            nonlocal nodes_visited
            nodes_visited += 1
            if progress_callback is not None and nodes_visited % 50000 == 0:
                progress_callback(day, nodes_visited)
            if slot_index == len(slots):
                return tomorrow_is_feasible(day) and assign_day(day + 1)

            shift = slots[slot_index]
            candidates = [
                index for index in range(nurse_count)
                if index not in used_today and allowed(index, day, shift)
            ]
            candidates.sort(key=lambda index: candidate_key(index, day, shift))
            for nurse_index in candidates:
                schedule[nurse_index][day] = shift
                assigned_by_shift[nurse_index][shift] += 1
                worked_days[nurse_index] += 1
                used_today.add(nurse_index)

                if assign_slot(slot_index + 1):
                    return True

                used_today.remove(nurse_index)
                worked_days[nurse_index] -= 1
                assigned_by_shift[nurse_index][shift] -= 1
                schedule[nurse_index][day] = "OFF"
            return False

        return assign_slot(0)

    if not assign_day(0):
        raise ValueError("No schedule satisfies the hard constraints for this instance.")

    # A same-day exchange preserves the exact coverage built by backtracking.
    # Explore only exchanges that remain hard-feasible, retaining the best
    # complete roster rather than returning the first feasible leaf.
    best_schedule = [row[:] for row in schedule]
    best_fitness = calculate_fitness(best_schedule, constraints)
    for seed in range(improvement_seeds):
        random = Random(seed)
        candidate = [row[:] for row in schedule]
        candidate_fitness = calculate_fitness(candidate, constraints)
        for _ in range(improvement_iterations):
            day = random.randrange(days)
            first, second = random.sample(range(nurse_count), 2)
            if candidate[first][day] == candidate[second][day]:
                continue

            candidate[first][day], candidate[second][day] = (
                candidate[second][day], candidate[first][day]
            )
            hard_penalty, soft_penalty = calculate_penalties(candidate, constraints)
            proposed_fitness = calculate_fitness(candidate, constraints)

            # Equal-cost exchanges allow the search to move across plateaus.
            if hard_penalty == 0 and proposed_fitness >= candidate_fitness:
                candidate_fitness = proposed_fitness
                if proposed_fitness > best_fitness:
                    best_fitness = proposed_fitness
                    best_schedule = [row[:] for row in candidate]
            else:
                candidate[first][day], candidate[second][day] = (
                    candidate[second][day], candidate[first][day]
                )

    hard_penalty, soft_penalty = calculate_penalties(best_schedule, constraints)
    if hard_penalty:
        raise RuntimeError("Backtracking returned a roster with hard violations.")
    return best_fitness, hard_penalty, soft_penalty, best_schedule
