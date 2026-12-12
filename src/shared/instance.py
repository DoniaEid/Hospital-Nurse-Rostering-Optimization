
from pathlib import Path


def load_constraints(path=None):

    if path is None:
        dataset_path = Path(__file__).resolve().parents[2] / "Dataset" / "Instance3.txt"
    else:
        dataset_path = Path(path)
    file = open(dataset_path, "r", encoding="utf-8")

    days = 0
    shifts = []
    nurses = []
    coverage = []
    shift_on_requests = []
    shift_off_requests = []
    shift_durations = {}
    forbidden_shifts = {}
    nurse_min_minutes = {}
    nurse_max_minutes = {}

    section = ""

    for line in file:

        line = line.strip()

        if line == "" or line.startswith("#"):
            continue

        if line.startswith("SECTION_"):
            section = line
            continue

        if section == "SECTION_HORIZON":
            days = int(line)

        elif section == "SECTION_SHIFTS":
            parts = line.split(",")
            shift = parts[0]
            shifts.append(shift)
            shift_durations[shift] = int(parts[1])
            forbidden_shifts[shift] = parts[2].split("|")

        elif section == "SECTION_STAFF":
            parts = line.split(",")
            nurse = parts[0]
            nurses.append(nurse)
            nurse_max_minutes[nurse] = int(parts[2])
            nurse_min_minutes[nurse] = int(parts[3])

        elif section == "SECTION_SHIFT_ON_REQUESTS":
            parts = line.split(",")
            shift_on_requests.append([
                parts[0], int(parts[1]), parts[2], int(parts[3])
            ])

        elif section == "SECTION_SHIFT_OFF_REQUESTS":
            parts = line.split(",")
            shift_off_requests.append([
                parts[0], int(parts[1]), parts[2], int(parts[3])
            ])

        elif section == "SECTION_COVER":
            parts = line.split(",")
            coverage.append([
                int(parts[0]), parts[1], int(parts[2]),
                int(parts[3]), int(parts[4])
            ])

    file.close()

    return (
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

