from pathlib import Path


def load_constraints(path=None):
    """Load every constraint defined in the text dataset."""
    if path is None:
        path = Path(__file__).resolve().parents[2] / "Dataset" / "Instance3.txt"

    days = 0
    shifts, nurses, coverage = [], [], []
    shift_on_requests, shift_off_requests, days_off = [], [], {}
    shift_durations, forbidden_shifts = {}, {}
    nurse_min_minutes, nurse_max_minutes = {}, {}
    nurse_max_shifts, nurse_rules = {}, {}
    section = ""

    with open(path, "r", encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("SECTION_"):
                section = line
                continue

            parts = line.split(",")
            if section == "SECTION_HORIZON":
                days = int(line)
            elif section == "SECTION_SHIFTS":
                shift = parts[0]
                shifts.append(shift)
                shift_durations[shift] = int(parts[1])
                forbidden_shifts[shift] = parts[2].split("|") if len(parts) > 2 and parts[2] else []
            elif section == "SECTION_STAFF":
                nurse = parts[0]
                nurses.append(nurse)
                max_counts = {}
                for item in parts[1].split("|"):
                    shift, count = item.split("=")
                    max_counts[shift] = int(count)
                nurse_max_shifts[nurse] = max_counts
                nurse_max_minutes[nurse] = int(parts[2])
                nurse_min_minutes[nurse] = int(parts[3])
                nurse_rules[nurse] = {
                    "max_consecutive_shifts": int(parts[4]),
                    "min_consecutive_shifts": int(parts[5]),
                    "min_consecutive_days_off": int(parts[6]),
                    "max_weekends": int(parts[7]),
                }
            elif section == "SECTION_DAYS_OFF":
                nurse, day_list = parts[0], parts[1]
                days_off.setdefault(nurse, set()).update(int(day) for day in day_list.split("|"))
            elif section == "SECTION_SHIFT_ON_REQUESTS":
                shift_on_requests.append([parts[0], int(parts[1]), parts[2], int(parts[3])])
            elif section == "SECTION_SHIFT_OFF_REQUESTS":
                shift_off_requests.append([parts[0], int(parts[1]), parts[2], int(parts[3])])
            elif section == "SECTION_COVER":
                coverage.append([int(parts[0]), parts[1], int(parts[2]), int(parts[3]), int(parts[4])])

    return (
        days, shifts, nurses, coverage, shift_on_requests, shift_off_requests,
        shift_durations, forbidden_shifts, nurse_min_minutes, nurse_max_minutes,
        nurse_max_shifts, nurse_rules, days_off,
    )
