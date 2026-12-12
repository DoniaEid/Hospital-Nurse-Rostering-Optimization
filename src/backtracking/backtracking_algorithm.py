from shared.fitness import calculate_fitness, calculate_penalties

def run_backtracking(
    days,
    shifts,
    nurses,
    coverage,
    shift_on_requests=None,
    shift_off_requests=None,
    shift_durations=None,
    forbidden_shifts=None,
    nurse_min_minutes=None,
    nurse_max_minutes=None,
    constraints=None,
    progress_callback=None,
):

    del shift_on_requests, shift_off_requests, shift_durations
    del nurse_min_minutes, nurse_max_minutes

    forbidden_shifts = forbidden_shifts or {}
    nurse_count = len(nurses)
    requirements = {(day, shift): required for day, shift, required, *_ in coverage}

    schedule = [["OFF" for _ in range(days)] for _ in nurses]
    assignments = [0 for _ in nurses]

    for day in range(days):
        if sum(requirements.get((day, shift), 0) for shift in shifts) > nurse_count:
            raise ValueError(f"Day {day} requires more nurses than are available.")

    def is_allowed(nurse_index, day, shift):
        if day == 0:
            return True
        previous_shift = schedule[nurse_index][day - 1]
        return shift not in forbidden_shifts.get(previous_shift, [])

    def ordered_candidates(day, shift, used_today):
        candidates = [
            nurse_index
            for nurse_index in range(nurse_count)
            if nurse_index not in used_today and is_allowed(nurse_index, day, shift)
        ]

        
        candidates.sort(key=lambda nurse_index: (assignments[nurse_index], nurse_index))
        return candidates

    def next_day_is_feasible(day):
        """Prune assignments that would make tomorrow's coverage impossible."""
        if day == days - 1:
            return True

        next_day = day + 1
        for next_shift in shifts:
            available = sum(
                next_shift not in forbidden_shifts.get(schedule[nurse_index][day], [])
                for nurse_index in range(nurse_count)
            )
            if available < requirements.get((next_day, next_shift), 0):
                return False
        return True

    nodes_visited = 0

    def assign_day(day):
        nonlocal nodes_visited
        if day == days:
            return True

        if progress_callback is not None:
            progress_callback(day, nodes_visited)

        slots = []
        for shift in shifts:
            slots.extend([shift] * requirements.get((day, shift), 0))
        slots.sort(
            key=lambda shift: len(ordered_candidates(day, shift, set()))
        )

        used_today = set()

        def assign_slot(slot_index):
            nonlocal nodes_visited
            nodes_visited += 1
            if (
                progress_callback is not None
                and nodes_visited % 50000 == 0
            ):
                progress_callback(day, nodes_visited)

            if slot_index == len(slots):
                return next_day_is_feasible(day) and assign_day(day + 1)

            shift = slots[slot_index]
            for nurse_index in ordered_candidates(day, shift, used_today):
                schedule[nurse_index][day] = shift
                assignments[nurse_index] += 1
                used_today.add(nurse_index)

                if assign_slot(slot_index + 1):
                    return True

                used_today.remove(nurse_index)
                assignments[nurse_index] -= 1
                schedule[nurse_index][day] = "OFF"

            return False

        return assign_slot(0)

    if not assign_day(0):
        raise ValueError("No schedule satisfies the hard constraints for this instance.")

    best_fitness = calculate_fitness(schedule, constraints)
    best_hard, best_soft = calculate_penalties(schedule, constraints)
    return best_fitness, best_hard, best_soft, schedule
