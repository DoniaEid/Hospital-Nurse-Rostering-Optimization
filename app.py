import contextlib
import copy
import io
import random
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from shared.instance import load_constraints
from shared.population import create_population
from genetic_algorithm.genetic_algorithm import run_genetic_algorithm
from memetic_algorithm.memetic_algorithm import run_memetic_algorithm
from backtracking.backtracking_algorithm import run_backtracking


st.set_page_config(page_title="Nurse Rostering Optimizer", page_icon="🏥", layout="wide")
st.title("Nurse Rostering Optimizer")

# Fixed dataset: Instance3
constraints = load_constraints()
(
    days, shifts, nurses, coverage, shift_on_requests, shift_off_requests,
    shift_durations, forbidden_shifts, nurse_min_minutes, nurse_max_minutes,
) = constraints

st.caption(f"Instance3 | {len(nurses)} nurses | {days} days")

# Settings
st.sidebar.header("Settings")
run_ga = st.sidebar.checkbox("Genetic Algorithm", value=True)
run_ma = st.sidebar.checkbox("Memetic Algorithm", value=True)
run_bt = st.sidebar.checkbox("Backtracking", value=True)

population_size = st.sidebar.number_input(
    "Population size", min_value=4, max_value=500, value=50, step=2
)
generations = st.sidebar.number_input(
    "Generations", min_value=1, max_value=5000, value=500, step=10
)
mutations = st.sidebar.number_input(
    "Mutations per child", min_value=1, max_value=10, value=2
)
show_details = st.sidebar.checkbox("Show detailed GA approach analysis", value=True)


def show_schedule(schedule):
    data = {
        f"Day {day + 1}": [schedule[i][day] for i in range(len(nurses))]
        for day in range(days)
    }
    table = pd.DataFrame(data, index=nurses)
    table.index.name = "Nurse"
    st.dataframe(table, use_container_width=True)


# Dataset tables and results
instance_tab, run_tab = st.tabs(["Instance", "Run & Results"])

with instance_tab:
    st.header("Problem Instance")

    left, right = st.columns(2)

    with left:
        st.subheader("Shifts")
        shift_rows = []
        for shift in shifts:
            forbidden = forbidden_shifts.get(shift, [])
            shift_rows.append({
                "Shift": shift,
                "Duration (min)": shift_durations.get(shift, ""),
                "Cannot be followed by": ", ".join(forbidden) if forbidden else "-",
            })
        st.dataframe(pd.DataFrame(shift_rows), hide_index=True)

        st.subheader("Staff Contracts")
        staff_rows = []
        for nurse in nurses:
            staff_rows.append({
                "Nurse": nurse,
                "Min minutes": nurse_min_minutes.get(nurse, ""),
                "Max minutes": nurse_max_minutes.get(nurse, ""),
            })
        st.dataframe(pd.DataFrame(staff_rows), hide_index=True)

    with right:
        st.subheader("Coverage Requirements")
        coverage_df = pd.DataFrame(
            coverage,
            columns=["Day", "Shift", "Required", "Under weight", "Over weight"],
        )
        coverage_table = coverage_df.pivot_table(
            index="Day", columns="Shift", values="Required", aggfunc="sum"
        ).fillna(0).astype(int)
        coverage_table.index = [f"Day {day}" for day in coverage_table.index]
        st.dataframe(coverage_table, use_container_width=True)
        st.caption("Detailed coverage requirements and penalty weights")
        st.dataframe(
            pd.DataFrame(coverage, columns=[
                "Day", "Shift", "Required", "Under weight", "Over weight"
            ]),
            hide_index=True, use_container_width=True
        )

    st.subheader("Forbidden Shift Sequences")
    forbidden_rows = [
        {"After shift": shift, "Forbidden next shifts": ", ".join(values) if values else "-"}
        for shift, values in forbidden_shifts.items()
    ]
    st.dataframe(pd.DataFrame(forbidden_rows), hide_index=True, use_container_width=True)

    st.subheader("Shift-On Requests")
    if shift_on_requests:
        st.dataframe(pd.DataFrame(
            shift_on_requests, columns=["Nurse", "Day", "Shift", "Weight"]
        ), hide_index=True)
    else:
        st.info("None.")

    st.subheader("Shift-Off Requests")
    if shift_off_requests:
        st.dataframe(pd.DataFrame(
            shift_off_requests, columns=["Nurse", "Day", "Shift", "Weight"]
        ), hide_index=True)
    else:
        st.info("None.")

with run_tab:
    st.header("Run Algorithms")

    if st.button("Run Selected Algorithms", type="primary"):
        selected = []
        if run_ga:
            selected.append("GA")
        if run_ma:
            selected.append("MA")
        if run_bt:
            selected.append("BT")

        if not selected:
            st.warning("Select at least one algorithm.")
        else:
            random.seed(42)
            results = {}
            population = None

            if "GA" in selected or "MA" in selected:
                population = create_population(
                    nurses, days, shifts, int(population_size)
                )

            for algorithm in selected:
                st.subheader(f"Running {algorithm}")
                progress = st.progress(0.0)
                status = st.empty()
                fitness_history = []
                approach_stats = {}

                def callback(*values):
                    if algorithm in ("GA", "MA"):
                        current, total, best = values
                        progress.progress(min(current / total, 1.0))
                        status.caption(
                            f"Generation {current}/{total} | Best fitness: {best:.2f}"
                        )
                        fitness_history.append(best)
                    else:
                        day, nodes = values
                        status.caption(f"Day {day + 1}/{days} | Nodes: {nodes}")

                try:
                    with contextlib.redirect_stdout(io.StringIO()):
                        if algorithm == "GA":
                            answer = run_genetic_algorithm(
                                days, shifts, copy.deepcopy(population),
                                max_generations=int(generations),
                                mutations_per_child=int(mutations),
                                constraints=constraints,
                                progress_callback=callback,
                                approach_stats=approach_stats,
                            )
                        elif algorithm == "MA":
                            answer = run_memetic_algorithm(
                                days, shifts, copy.deepcopy(population),
                                max_generations=int(generations),
                                constraints=constraints,
                                progress_callback=callback,
                            )
                        else:
                            answer = run_backtracking(
                                days, shifts, nurses, coverage,
                                shift_on_requests, shift_off_requests,
                                shift_durations, forbidden_shifts,
                                nurse_min_minutes, nurse_max_minutes,
                                constraints=constraints,
                                progress_callback=callback,
                            )

                    fitness, hard, soft, schedule = answer
                    results[algorithm] = {
                        "fitness": fitness,
                        "hard": hard,
                        "soft": soft,
                        "schedule": schedule,
                        "fitness_history": fitness_history,
                        "approach_stats": approach_stats,
                    }
                    progress.progress(1.0)
                    status.success("Finished")

                except Exception as error:
                    status.error(f"{algorithm} failed: {error}")
                    break

            st.session_state["results"] = results

    results = st.session_state.get("results", {})

    if results:
        st.header("Results")

        for name, result in results.items():
            st.subheader(name)
            col1, col2, col3 = st.columns(3)
            col1.metric("Fitness", round(result["fitness"], 2))
            col2.metric("Hard violations", round(result["hard"], 2))
            col3.metric("Soft violations", round(result["soft"], 2))

            if name in ("GA", "MA") and result["fitness_history"]:
                st.subheader(f"{name} Fitness per Generation")
                fitness_df = pd.DataFrame({
                    "Generation": range(1, len(result["fitness_history"]) + 1),
                    "Fitness": result["fitness_history"],
                }).set_index("Generation")
                st.line_chart(fitness_df)

            if name == "GA" and result.get("approach_stats") and show_details:
                st.subheader("Best GA Approach for Each Operation")
                approach_columns = st.columns(4)
                for column, operation in zip(approach_columns, [
                    "Parent Selection", "Crossover", "Mutation", "Survivor Selection"
                ]):
                    column.metric(operation, result["approach_stats"].get(operation, "N/A"))

            show_schedule(result["schedule"])
            schedule_df = pd.DataFrame(
                result["schedule"],
                index=nurses,
                columns=[f"Day {day + 1}" for day in range(days)]
            )
            schedule_df.index.name = "Nurse"
            st.download_button(
                f"Download {name} schedule (CSV)",
                schedule_df.to_csv().encode("utf-8-sig"),
                file_name=f"{name.lower()}_schedule.csv",
                mime="text/csv",
                key=f"download_{name}"
            )
            st.divider()

        st.header("Algorithm Comparison")
        comparison = []
        for name, result in results.items():
            comparison.append({
                "Algorithm": name,
                "Fitness": round(result["fitness"], 2),
                "Hard Violations": round(result["hard"], 2),
                "Soft Violations": round(result["soft"], 2),
            })
        comparison_df = pd.DataFrame(comparison).sort_values("Fitness")
        st.dataframe(comparison_df, hide_index=True, use_container_width=True)
        winner = comparison_df.iloc[0]
        st.success(f"Best result: {winner['Algorithm']} | Fitness: {winner['Fitness']} | Hard: {winner['Hard Violations']} | Soft: {winner['Soft Violations']}")
