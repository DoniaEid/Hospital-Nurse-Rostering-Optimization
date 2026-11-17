def load_dataset():

    file = open("Dataset/Instance3.txt", "r") 

    days = 0
    shifts = []
    nurses = []
    coverage = []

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
            shifts.append(line.split(",")[0])

        elif section == "SECTION_STAFF":
            nurse = line.split(",")[0]
            nurses.append(nurse)

        elif section == "SECTION_COVER":
            parts = line.split(",")

            coverage.append([
                int(parts[0]),
                parts[1],
                int(parts[2]),
                int(parts[3]),
                int(parts[4])
            ])

    file.close()

    return days, shifts, nurses, coverage