from shared.instance import load_constraints

DEFAULT_CONSTRAINTS = load_constraints()

HARD_PENALTY = 100
SOFT_PENALTY = 1


def calculate_penalties(individual, constraints=None):

    if constraints is None:
        constraints = DEFAULT_CONSTRAINTS

    (
        days, shifts, nurses, coverage, shift_on_requests, shift_off_requests,
        shift_durations, forbidden_shifts, nurse_min_minutes, nurse_max_minutes,
        max_shifts, nurse_rules, days_off
    ) = constraints

    hard_penalty = 0
    soft_penalty = 0

    nurse_index = {nurse: i for i, nurse in enumerate(nurses)}

    # ==========================================
    # HARD CONSTRAINTS
    # ==========================================

    for i, nurse in enumerate(nurses):

        schedule = individual[i]

        # 1. Fixed Days Off and Shift Eligibility
        for day, shift in enumerate(schedule):

            if day in days_off.get(nurse, set()) and shift != "OFF":
                hard_penalty += HARD_PENALTY

            #if shift != "OFF" and max_shifts[nurse].get(shift, 0) == 0:
                #hard_penalty += HARD_PENALTY

        # 2. Forbidden Shift Sequences
        for current, following in zip(schedule, schedule[1:]):

            if following in forbidden_shifts.get(current, []):
                hard_penalty += HARD_PENALTY

        # 3. Maximum Number of Each Shift
        for shift in shifts:
            limit = max_shifts[nurse].get(shift, 0)
            extra_shifts = max(0, schedule.count(shift) - limit)
            hard_penalty += extra_shifts * HARD_PENALTY

    # ==========================================
    # SOFT CONSTRAINTS
    # ==========================================

    # 4. Coverage Requirements
    for day, shift, required, under_weight, over_weight in coverage:

        assigned = sum(row[day] == shift for row in individual)

        # hard penalty for under coverage
        if assigned < required:
            hard_penalty += (required - assigned) * under_weight
        
        # soft penalty for over coverage
        else:
            soft_penalty += (assigned - required) * over_weight

    # 5. Shift-On Requests
    for nurse, day, shift, weight in shift_on_requests:

        if individual[nurse_index[nurse]][day] != shift:
            soft_penalty += weight

    # 6. Shift-Off Requests
    for nurse, day, shift, weight in shift_off_requests:

        if individual[nurse_index[nurse]][day] == shift:
            soft_penalty += weight

    # ==========================================
    # 7. NURSE CONTRACT RULES
    # ==========================================

    for i, nurse in enumerate(nurses):

        schedule = individual[i]
        rules = nurse_rules[nurse]

        worked = [shift != "OFF" for shift in schedule]

        # 7.1 Minimum and Maximum Working Minutes
        total_minutes = sum(
            shift_durations[shift] for shift in schedule if shift != "OFF"
        )

        if total_minutes < nurse_min_minutes[nurse]:
            soft_penalty += (
                (nurse_min_minutes[nurse] - total_minutes) / 60
                * SOFT_PENALTY
            )

        if total_minutes > nurse_max_minutes[nurse]:
            soft_penalty += (
                (total_minutes - nurse_max_minutes[nurse]) / 60
                * SOFT_PENALTY
            )

        # 7.2 Maximum and Minimum Consecutive Working Days
        current = 0

        for is_working in worked:

            if is_working:
                current += 1
            else:
                if current > rules["max_consecutive_shifts"]:
                    soft_penalty += (
                        (current - rules["max_consecutive_shifts"])
                        * SOFT_PENALTY
                    )

                if 0 < current < rules["min_consecutive_shifts"]:
                    soft_penalty += (
                        (rules["min_consecutive_shifts"] - current)
                        * SOFT_PENALTY
                    )

                current = 0

        if current > rules["max_consecutive_shifts"]:
            soft_penalty += (
                (current - rules["max_consecutive_shifts"])
                * SOFT_PENALTY
            )

        if 0 < current < rules["min_consecutive_shifts"]:
            soft_penalty += (
                (rules["min_consecutive_shifts"] - current)
                * SOFT_PENALTY
            )

        # 7.3 Minimum Consecutive Days Off
        current = 0

        for is_working in worked:

            if not is_working:
                current += 1
            else:
                if 0 < current < rules["min_consecutive_days_off"]:
                    soft_penalty += (
                        (rules["min_consecutive_days_off"] - current)
                        * SOFT_PENALTY
                    )

                current = 0

        if 0 < current < rules["min_consecutive_days_off"]:
            soft_penalty += (
                (rules["min_consecutive_days_off"] - current)
                * SOFT_PENALTY
            )

        # 7.4 Maximum Working Weekends
        weekends_worked = sum(
            worked[saturday] or
            (saturday + 1 < days and worked[saturday + 1])
            for saturday in range(5, days, 7)
        )

        extra_weekends = max(0, weekends_worked - rules["max_weekends"])

        soft_penalty += extra_weekends * SOFT_PENALTY

    return hard_penalty, soft_penalty


# ==========================================
# Lexicographic fitness  (hard first, then soft)
# ==========================================
#
# A schedule is NOT scored with a single summed number.  Its fitness is the
# pair (hard_penalty, soft_penalty).  Python compares tuples left to right, so
# for any two schedules a and b:
#
#   1. the one with the smaller hard penalty is better;
#   2. if the hard penalties are equal, the one with the smaller soft
#      penalty is better;
#   3. if both are equal, the two schedules are tied.
#
# Because of this, `<`, `min()`, `sorted()` ... work directly on fitness values.
# Lower is better.

WORST_FITNESS = (float("inf"), float("inf"))


def calculate_fitness(individual, constraints=None):
    """Return the fitness pair (hard_penalty, soft_penalty). Lower is better."""
    return calculate_penalties(individual, constraints)


def add_fitness(first, second):
    """Combine two fitness pairs (e.g. two parents / two children).

    Hard and soft are added separately, so the hard part still decides first.
    """
    return (first[0] + second[0], first[1] + second[1])


def mean_fitness(values):
    """Average of fitness pairs, component by component."""
    count = len(values)
    return (
        sum(value[0] for value in values) / count,
        sum(value[1] for value in values) / count,
    )
