import contextlib
import copy
import io
import random
import sys
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from shared.instance import load_constraints
from shared.population import create_population
from shared.fitness import calculate_penalties
from genetic_algorithm.genetic_algorithm import run_genetic_algorithm
from memetic_algorithm.memetic_algorithm import run_memetic_algorithm
from backtracking.backtracking_algorithm import run_backtracking

st.set_page_config(
    page_title="Nurse Rostering Optimizer",
    page_icon="🏥",
    layout="wide",
)

SHIFT_COLORS = {
    "D": "background-color: #4C9BE8; color: white",
    "N": "background-color: #2B3A67; color: white",
    "O": "background-color: #F4A261; color: black",
    "OFF": "background-color: #E8E8E8; color: #555555",
}


def color_shift(value):
    return SHIFT_COLORS.get(value, "")


def schedule_dataframe(schedule, nurses, days):
    data = {
        f"Day {d}": [schedule[i][d] for i in range(len(nurses))]
        for d in range(days)
    }
    df = pd.DataFrame(data, index=nurses)
    df.index.name = "Nurse"
    return df


def workload_series(schedule, nurses, shift_durations):
    minutes = {}
    for i, nurse in enumerate(nurses):
        total = sum(
            shift_durations[s] for s in schedule[i] if s != "OFF"
        )
        minutes[nurse] = total
    return pd.Series(minutes, name="Total minutes")


def get_dataset():
    """Return the active constraints tuple from session state."""
    if "dataset" not in st.session_state:
        try:
            st.session_state.dataset = load_constraints()
            st.session_state.dataset_label = "Built-in: Dataset/Instance3.txt"
        except Exception as exc:  # noqa: BLE001
            st.error(f"Failed to load default dataset: {exc}")
            st.stop()
    return st.session_state.dataset


constraints = get_dataset()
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
    nurse_max_minutes,
) = constraints

# ---------------- Sidebar ----------------
st.sidebar.title("⚙️ Settings")

st.sidebar.subheader("Dataset")
dataset_mode = st.sidebar.radio(
    "Instance source",
    ["Built-in Instance3", "Upload custom .txt"],
    key="dataset_mode",
)

if dataset_mode == "Built-in Instance3":
    if st.session_state.get("dataset_label") != "Built-in: Dataset/Instance3.txt":
        try:
            st.session_state.dataset = load_constraints()
            st.session_state.dataset_label = "Built-in: Dataset/Instance3.txt"
            constraints = st.session_state.dataset
            (
                days, shifts, nurses, coverage, shift_on_requests,
                shift_off_requests, shift_durations, forbidden_shifts,
                nurse_min_minutes, nurse_max_minutes,
            ) = constraints
        except Exception as exc:  # noqa: BLE001
            st.error(f"Failed to load default dataset: {exc}")
            st.stop()
else:
    uploaded = st.sidebar.file_uploader(
        "Upload instance file", type=["txt"], key="dataset_upload"
    )
    if uploaded is not None:
        try:
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=".txt", mode="wb"
            ) as tmp:
                tmp.write(uploaded.getvalue())
                tmp_path = tmp.name
            new_constraints = load_constraints(tmp_path)
            st.session_state.dataset = new_constraints
            st.session_state.dataset_label = f"Uploaded: {uploaded.name}"
            constraints = new_constraints
            (
                days, shifts, nurses, coverage, shift_on_requests,
                shift_off_requests, shift_durations, forbidden_shifts,
                nurse_min_minutes, nurse_max_minutes,
            ) = constraints
            st.sidebar.success("Custom instance loaded.")
        except Exception as exc:  # noqa: BLE001
            st.sidebar.error(f"Invalid instance file: {exc}")

st.sidebar.caption(st.session_state.get("dataset_label", ""))
st.sidebar.caption(
    f"{len(nurses)} nurses · {days} days · shifts: {', '.join(shifts)}"
)

st.sidebar.subheader("Algorithms")
run_ga = st.sidebar.checkbox("Genetic Algorithm (GA)", value=True)
run_ma = st.sidebar.checkbox("Memetic Algorithm (MA)", value=True)
run_bt = st.sidebar.checkbox(
    "Backtracking Search", value=True,
    help="May take a very long time on this instance size.",
)

st.sidebar.subheader("Parameters")
population_size = st.sidebar.number_input(
    "Population size", min_value=4, max_value=500, value=50, step=2
)
max_generations = st.sidebar.number_input(
    "Max generations", min_value=1, max_value=5000, value=500, step=10
)
mutations_per_child = st.sidebar.number_input(
    "GA mutations per child", min_value=1, max_value=10, value=2
)
seed = st.sidebar.number_input("Random seed", min_value=0, max_value=10_000, value=42)

# ---------------- Tabs ----------------
tab_instance, tab_run = st.tabs(["📋 Instance", "▶️ Run & Results"])

with tab_instance:
    st.header("Problem Instance")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Shifts")
        shift_rows = []
        for s in shifts:
            forbidden = forbidden_shifts.get(s, [])
            shift_rows.append({
                "Shift": s,
                "Duration (min)": shift_durations.get(s, ""),
                "Cannot be followed by": ", ".join(forbidden) if forbidden else "—",
            })
        st.dataframe(pd.DataFrame(shift_rows), hide_index=True)

        st.subheader("Staff Contracts")
        staff_rows = []
        for n in nurses:
            staff_rows.append({
                "Nurse": n,
                "Min minutes": nurse_min_minutes.get(n, ""),
                "Max minutes": nurse_max_minutes.get(n, ""),
            })
        st.dataframe(pd.DataFrame(staff_rows), hide_index=True)

    with col2:
        st.subheader("Coverage Requirements (nurses needed per day/shift)")
        cov_df = pd.DataFrame(
            coverage, columns=["Day", "Shift", "Required", "Under weight", "Over weight"]
        )
        pivot = cov_df.pivot_table(
            index="Day", columns="Shift", values="Required", aggfunc="sum"
        ).fillna(0).astype(int)
        pivot.index = [f"Day {d}" for d in pivot.index]
        st.dataframe(pivot, use_container_width=True)

    st.subheader("Shift-On Requests (soft preferences)")
    if shift_on_requests:
        st.dataframe(
            pd.DataFrame(
                shift_on_requests,
                columns=["Nurse", "Day", "Shift", "Weight"],
            ),
            hide_index=True,
        )
    else:
        st.info("None.")

    st.subheader("Shift-Off Requests (soft preferences)")
    if shift_off_requests:
        st.dataframe(
            pd.DataFrame(
                shift_off_requests,
                columns=["Nurse", "Day", "Shift", "Weight"],
            ),
            hide_index=True,
        )
    else:
        st.info("None.")

with tab_run:
    st.header("Run Algorithms")

    selected = []
    if run_ga:
        selected.append("GA")
    if run_ma:
        selected.append("MA")
    if run_bt:
        selected.append("BT")

    if not selected:
        st.warning("Select at least one algorithm in the sidebar.")
        st.stop()

    if st.button("🚀 Run Selected Algorithms", type="primary"):
        random.seed(seed)
        st.session_state.results = {}
        st.session_state.run_error = None

        initial_population = create_population(
            nurses, days, shifts, int(population_size)
        )

        results = {}

        for algo in selected:
            st.subheader(f"Running {algo}…")
            status = st.empty()
            progress = st.progress(0.0)
            last_update = [0.0]

            def make_cb(kind):
                def cb(*args):
                    import time as _time
                    now = _time.time()
                    if now - last_update[0] < 0.2:
                        return
                    last_update[0] = now
                    if kind in ("GA", "MA"):
                        gen, max_gen, best = args
                        progress.progress(min(gen / max_gen, 1.0))
                        status.caption(
                            f"Generation {gen}/{max_gen} — best penalty: {best}"
                        )
                    else:
                        day, nodes = args
                        status.caption(
                            f"Searching… day {day + 1}/{days}, nodes: {nodes:,}"
                        )
                return cb

            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    if algo == "GA":
                        fitness, hard, soft, best = run_genetic_algorithm(
                            days, shifts, copy.deepcopy(initial_population),
                            max_generations=int(max_generations),
                            mutations_per_child=int(mutations_per_child),
                            constraints=constraints,
                            progress_callback=make_cb("GA"),
                        )
                    elif algo == "MA":
                        fitness, hard, soft, best = run_memetic_algorithm(
                            days, shifts, copy.deepcopy(initial_population),
                            max_generations=int(max_generations),
                            constraints=constraints,
                            progress_callback=make_cb("MA"),
                        )
                    else:
                        status.caption(
                            "Backtracking search — this can take a very long time…"
                        )
                        fitness, hard, soft, best = run_backtracking(
                            days, shifts, nurses, coverage,
                            shift_on_requests, shift_off_requests,
                            shift_durations, forbidden_shifts,
                            nurse_min_minutes, nurse_max_minutes,
                            constraints=constraints,
                            progress_callback=make_cb("BT"),
                        )

                results[algo] = {
                    "fitness": fitness,
                    "hard": hard,
                    "soft": soft,
                    "schedule": best,
                }
                progress.progress(1.0)
                status.success(f"{algo} finished — fitness: {fitness}")
            except Exception as exc:  # noqa: BLE001
                st.session_state.run_error = f"{algo} failed: {exc}"
                status.error(st.session_state.run_error)
                break

        st.session_state.results = results
        st.rerun()

    # ---------------- Results ----------------
    results = st.session_state.get("results", {})

    if st.session_state.get("run_error"):
        st.error(st.session_state.run_error)

    if not results:
        st.info("Configure the sidebar and press **Run Selected Algorithms**.")
    else:
        st.header("Results")

        # Metrics comparison
        metrics_rows = []
        for algo, res in results.items():
            metrics_rows.append({
                "Algorithm": algo,
                "Fitness (lower is better)": res["fitness"],
                "Hard violations": res["hard"],
                "Soft violations": res["soft"],
            })
        st.dataframe(pd.DataFrame(metrics_rows), hide_index=True)

        best_algo = min(results, key=lambda a: results[a]["fitness"])
        st.success(f"Best algorithm this run: **{best_algo}**")

        # Per-algorithm details
        for algo, res in results.items():
            with st.expander(f"{algo} — schedule & details", expanded=(algo == best_algo)):
                m1, m2, m3 = st.columns(3)
                m1.metric("Fitness", res["fitness"])
                m2.metric("Hard violations", res["hard"])
                m3.metric("Soft violations", res["soft"])

                sched_df = schedule_dataframe(res["schedule"], nurses, days)
                st.dataframe(
                    sched_df.style.map(color_shift),
                    use_container_width=True,
                )

                csv = sched_df.to_csv().encode("utf-8")
                st.download_button(
                    f"Download {algo} schedule (CSV)",
                    csv,
                    file_name=f"{algo.lower()}_schedule.csv",
                    mime="text/csv",
                    key=f"dl_{algo}",
                )

                st.subheader("Workload per nurse (minutes)")
                st.bar_chart(workload_series(res["schedule"], nurses, shift_durations))
