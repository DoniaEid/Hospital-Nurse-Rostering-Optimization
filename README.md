# Hospital-Nurse-Rostering-Optimization-Algorithms
this repo for our ai project



note for the team i modified the letters of the shifts in the dataset from E D L to D N O dueto the reqs

95% of the project was done

## Project Structure

- `Dataset/`: input nurse-rostering instance.
- `src/shared/`: modules shared by Genetic Algorithm, Memetic Algorithm, and Backtracking (where applicable).
- `src/genetic_algorithm/`: Genetic Algorithm execution.
- `src/memetic_algorithm/`: Memetic Algorithm and local search.
- `src/backtracking/`: Backtracking algorithm.
- `src/main.py`: runs and compares the algorithms.

## Run

From the project root:

```bash
python src/main.py
```

The dataset path is resolved relative to the project files, so the command works regardless of the current working directory.

## GUI (Streamlit)

A web interface is included at the project root:

```bash
pip install -r requirements.txt
streamlit run app.py
```

It lets you view the instance, choose which algorithms to run (GA / Memetic / Backtracking), tune parameters (population size, generations, seed), and inspect the resulting schedules, penalties, and workload charts. You can also upload a custom instance `.txt` file in the same format as `Dataset/Instance3.txt`.
