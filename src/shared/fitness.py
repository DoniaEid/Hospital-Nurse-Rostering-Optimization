
from shared.instance import load_constraints

(
    days,
    shifts,
    nurses,
    coverage,
    shift_on_requests,
    shift_off_requests,
    shift_durations,
    forbidden_shifts,
    nurse_min_minutes,
    nurse_max_minutes
) = load_constraints()

DEFAULT_CONSTRAINTS = (
    days,
    shifts,
    nurses,
    coverage,
    shift_on_requests,
    shift_off_requests,
    shift_durations,
    forbidden_shifts,
    nurse_min_minutes,
    nurse_max_minutes
)


HARD_PENALTY = 100
NIGHT_PENALTY = 10
WORKLOAD_WEIGHT = 1


def calculate_penalties(individual, constraints=None):

    if constraints is None:
        constraints = DEFAULT_CONSTRAINTS

    (
        days,
        shifts,
        nurses,
        coverage,
        shift_on_requests,
        shift_off_requests,
        shift_durations,
        forbidden_shifts,
        nurse_min_minutes,
        nurse_max_minutes
    ) = constraints

    hard_penalty = 0
    soft_penalty = 0

    # 1. Minimum Staffing Coverage (Hard)
    for requirement in coverage:

        day = requirement[0]
        shift = requirement[1]
        required = requirement[2]

        assigned = 0

        for schedule in individual:
            if schedule[day] == shift:
                assigned += 1

        if assigned < required:
            hard_penalty += (required - assigned) * HARD_PENALTY


    # 2. Forbidden Shift Order (Hard)
    for schedule in individual:

        for day in range(len(schedule) - 1):

            current_shift = schedule[day]
            next_shift = schedule[day + 1]

            if next_shift in forbidden_shifts.get(current_shift, []):
                hard_penalty += HARD_PENALTY


    # 3. Nurse Shift Preferences (Soft)
    for request in shift_on_requests:

        nurse_name = request[0]
        day = request[1]
        requested_shift = request[2]
        weight = request[3]

        nurse_index = nurses.index(nurse_name)

        if individual[nurse_index][day] != requested_shift:
            soft_penalty += weight


    for request in shift_off_requests:

        nurse_name = request[0]
        day = request[1]
        requested_shift = request[2]
        weight = request[3]

        nurse_index = nurses.index(nurse_name)

        if individual[nurse_index][day] == requested_shift:
            soft_penalty += weight


    # 4. Minimize Consecutive Night Shifts (Soft)
    for schedule in individual:

        consecutive_nights = 0

        for shift in schedule:

            if shift == "N":
                consecutive_nights += 1

                if consecutive_nights > 1:
                    soft_penalty += NIGHT_PENALTY

            else:
                consecutive_nights = 0


    # 5. Workload Fairness (Soft)
    workloads = {}

    for i in range(len(nurses)):

        total_minutes = 0

        for shift in individual[i]:

            if shift != "OFF":
                total_minutes += shift_durations[shift]

        contract = (
            nurse_min_minutes[nurses[i]],
            nurse_max_minutes[nurses[i]]
        )

        if contract not in workloads:
            workloads[contract] = []

        workloads[contract].append(total_minutes)


    for group in workloads.values():

        average = sum(group) / len(group)

        for workload in group:

            difference_in_hours = abs(workload - average) / 60

            soft_penalty += difference_in_hours * WORKLOAD_WEIGHT


    # Return both penalties
    return hard_penalty, soft_penalty


# Calculate Fitness
def calculate_fitness(individual, constraints=None):

    hard_penalty, soft_penalty = calculate_penalties(individual, constraints)

    return hard_penalty + soft_penalty
