# Hospital Nurse Rostering – Optimization Algorithms

An AI project that solves the Hospital Nurse Rostering Problem using Genetic Algorithm, Memetic Algorithm, and Backtracking.

**Note:** Shift labels in the dataset were changed from `E, D, L` to `D, N, O` to meet the project requirements.

## Project Structure

- `Dataset/`: Input nurse-rostering instances.
- `src/shared/`: Shared modules.
- `src/genetic_algorithm/`: Genetic Algorithm.
- `src/memetic_algorithm/`: Memetic Algorithm and Local Search.
- `src/backtracking/`: Backtracking algorithm.
- `src/main.py`: Runs and compares the algorithms.
- `app.py`: Streamlit GUI.

## How to Run

Run the algorithms:

```bash
python src/main.py
```

Run the GUI:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## GUI Features

- Select algorithms to run.
- Configure algorithm parameters.
- View schedules and penalty scores.
- Compare workloads using charts.
- Upload custom `.txt` instances.

---
**Project Status:** Approximately 95% completed.
