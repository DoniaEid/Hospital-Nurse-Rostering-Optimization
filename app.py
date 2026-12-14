import contextlib
import copy
import io
import random
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from shared.instance import load_constraints
from shared.population import create_population
from shared.fitness import to_penalties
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
    nurse_max_shifts, nurse_rules, days_off,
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
show_details = st.sidebar.checkbox("Show GA / MA approach analysis", value=True)
st.sidebar.subheader("Backtracking")
bt_seeds = st.sidebar.number_input(
    "Improvement seeds", min_value=1, max_value=200, value=4, step=1,
    help="Number of independent random-swap improvement attempts after the first valid roster is found."
)
bt_iterations = st.sidebar.number_input(
    "Iterations per seed", min_value=100, max_value=200000, value=5000, step=500,
    help="Number of same-day swaps tried in each improvement attempt."
)

def score_values(result):
    """All penalty and fitness values of one algorithm, including totals."""
    hard, soft = result["hard"], result["soft"]
    hard_fitness, soft_fitness = result["fitness"]
    total = hard + soft
    return {
        "Hard penalty": hard,
        "Soft penalty": soft,
        "Total penalty": total,
        "Hard fitness": hard_fitness,
        "Soft fitness": soft_fitness,
        "Total fitness": 1 / (1 + total),
    }


def score_chart(table, column, number_format):
    """One bar per algorithm with its value written above it."""
    base = alt.Chart(table).encode(
        x=alt.X("Algorithm:N", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(f"{column}:Q", title=None),
    )
    bars = base.mark_bar().encode(
        color=alt.Color("Algorithm:N", legend=None),
        tooltip=["Algorithm", alt.Tooltip(f"{column}:Q", format=number_format)],
    )
    labels = base.mark_text(dy=-8, color="gray").encode(
        text=alt.Text(f"{column}:Q", format=number_format)
    )
    return (bars + labels).properties(title=column, height=260)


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
                "Max shifts": str(nurse_max_shifts.get(nurse, {})),
                "Max consecutive": nurse_rules[nurse]["max_consecutive_shifts"],
                "Min consecutive": nurse_rules[nurse]["min_consecutive_shifts"],
                "Min days off": nurse_rules[nurse]["min_consecutive_days_off"],
                "Max weekends": nurse_rules[nurse]["max_weekends"],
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

    st.subheader("Constraint Guide")
    st.caption("A quick overview of the rules applied to the nurse schedules.")

    st.markdown("""
    <style>
    .constraint-card {
        border: 1px solid rgba(128, 128, 128, 0.28);
        border-radius: 12px;
        padding: 13px 15px;
        margin-bottom: 10px;
        background: rgba(128, 128, 128, 0.045);
        min-height: 112px;
    }
    .constraint-title {
        font-size: 0.98rem;
        font-weight: 650;
        margin-bottom: 6px;
    }
    .constraint-description {
        font-size: 0.88rem;
        line-height: 1.45;
        opacity: 0.88;
        margin-bottom: 10px;
    }
    .constraint-badge {
        display: inline-block;
        border-radius: 20px;
        padding: 3px 9px;
        font-size: 0.72rem;
        font-weight: 650;
        letter-spacing: 0.2px;
    }
    .badge-hard { background: rgba(220, 70, 70, 0.13); color: #d95b5b; }
    .badge-soft { background: rgba(35, 160, 105, 0.14); color: #26966a; }
    .badge-built { background: rgba(100, 130, 190, 0.15); color: #6f91c8; }
    </style>
    """, unsafe_allow_html=True)

    constraint_guide = [
        ("1. One shift per nurse per day", "Each nurse has one schedule cell per day, so two shifts cannot be assigned on the same day.", "Built into the schedule format"),
        ("2. Unavailable shifts", "If a nurse has a maximum of 0 for a shift, that nurse cannot work that shift.", "Hard"),
        ("3. Fixed days off", "A nurse must stay OFF on every day listed in SECTION_DAYS_OFF.", "Hard"),
        ("4. Forbidden shift order", "A shift cannot be followed by any shift listed after it in SECTION_SHIFTS. Example: N cannot be followed by D.", "Hard"),
        ("5. Maximum number of each shift", "A nurse must not exceed the D/N/O count written in their staff contract. A limit of 0 means the nurse cannot work that shift.", "Hard"),
        ("6. Minimum total minutes", "The nurse should work at least the minimum contract minutes. Missing minutes add a penalty.", "Soft"),
        ("7. Maximum total minutes", "The nurse should not work more than the maximum contract minutes. Extra minutes add a penalty.", "Soft"),
        ("8. Maximum consecutive working days", "A nurse should not work more days in a row than the contract allows.", "Soft"),
        ("9. Minimum consecutive working days", "When a nurse starts a working run, that run should be at least the contract minimum.", "Soft"),
        ("10. Minimum consecutive days off", "A break between working runs should contain at least the required number of OFF days.", "Soft"),
        ("11. Maximum working weekends", "A weekend counts as worked if the nurse works Saturday or Sunday. The number should not exceed the contract limit.", "Soft"),
        ("12. Shift-on requests", "The nurse is asked to work a specific shift on a specific day. Missing the request adds its dataset weight.", "Soft"),
        ("13. Shift-off requests", "The nurse is asked not to work a specific shift on a specific day. Assigning it adds its dataset weight.", "Soft"),
        ("14. Minimum coverage", "Each day and shift must have at least the required number of nurses. Every missing nurse is a hard violation.", "Hard"),
        ("15. Overstaffing", "Having more nurses than required adds the over weight from the dataset.", "Soft"),
    ]

    guide_columns = st.columns(2)
    for index, (title, explanation, kind) in enumerate(constraint_guide):
        badge_class = "badge-hard" if kind == "Hard" else "badge-soft" if kind == "Soft" else "badge-built"
        badge_label = "HARD CONSTRAINT" if kind == "Hard" else "SOFT CONSTRAINT" if kind == "Soft" else "BUILT-IN RULE"
        with guide_columns[index % 2]:
            st.markdown(
                f'<div class="constraint-card">'
                f'<div class="constraint-title">{title}</div>'
                f'<div class="constraint-description">{explanation}</div>'
                f'<span class="constraint-badge {badge_class}">{badge_label}</span>'
                f'</div>',
                unsafe_allow_html=True,
            )

    st.markdown(
        "<div class='constraint-card'><div class='constraint-title'>Penalty Scoring</div>"
        "<div class='constraint-description'>Lower penalty is better; fitness = 1 / (1 + penalty), so higher fitness is better. Each hard violation adds <b>100 points</b>, and each soft penalty uses <b>1 point</b>. "
        "Schedules are <b>not</b> ranked by adding the two together. The fitness is the pair (hard fitness, soft fitness), "
        "compared in order: (1) higher hard fitness is better, (2) if equal, higher soft fitness is better, "
        "(3) if both are equal, the schedules are tied. "
        "Coverage and request penalties use their configured dataset weights.</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    st.subheader("Fixed Days Off")
    days_off_rows = [{"Nurse": nurse, "Days Off": ", ".join(str(day) for day in sorted(days_off.get(nurse, set()))) or "-"} for nurse in nurses]
    st.dataframe(pd.DataFrame(days_off_rows), hide_index=True, use_container_width=True)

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
                        current, total, best_fitness = values
                        best = to_penalties(best_fitness)
                        progress.progress(min(current / total, 1.0))
                        status.caption(
                            f"Generation {current}/{total} | "
                            f"Best: hard {best[0]:.0f}, soft {best[1]:.2f}"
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
                                approach_stats=approach_stats,
                            )
                        else:
                            answer = run_backtracking(
                                days, shifts, nurses, coverage,
                                shift_on_requests, shift_off_requests,
                                shift_durations, forbidden_shifts,
                                nurse_min_minutes, nurse_max_minutes,
                                constraints=constraints,
                                progress_callback=callback,
                                improvement_seeds=int(bt_seeds),
                                improvement_iterations=int(bt_iterations),
                            )

                    fitness, hard, soft, schedule = answer
                    results[algorithm] = {
                        "fitness": fitness,  # (hard, soft) pair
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
            values = score_values(result)
            for kind, number_format in (("penalty", ",.2f"), ("fitness", ".6f")):
                columns = st.columns(3)
                for column, part in zip(columns, ("Hard", "Soft", "Total")):
                    label = f"{part} {kind}"
                    column.metric(label, format(values[label], number_format))
            st.caption(
                "Feasible (no hard violations): "
                + ("Yes" if result["hard"] == 0 else "No")
            )

            if name in ("GA", "MA") and result["fitness_history"]:
                st.subheader(f"{name} Progress per Generation")
                st.caption(
                    "Best solution so far, compared hard first and then soft. "
                    "Soft may rise when a hard violation is removed."
                )
                history_df = pd.DataFrame({
                    "Generation": range(1, len(result["fitness_history"]) + 1),
                    "Hard penalty": [value[0] for value in result["fitness_history"]],
                    "Soft penalty": [value[1] for value in result["fitness_history"]],
                }).set_index("Generation")
                hard_col, soft_col = st.columns(2)
                hard_col.line_chart(history_df[["Hard penalty"]], use_container_width=True)
                soft_col.line_chart(history_df[["Soft penalty"]], use_container_width=True)
                fitness_df = (1 / (1 + history_df)).rename(columns={
                    "Hard penalty": "Hard fitness",
                    "Soft penalty": "Soft fitness",
                })
                hard_col.line_chart(fitness_df[["Hard fitness"]], use_container_width=True)
                soft_col.line_chart(fitness_df[["Soft fitness"]], use_container_width=True)

            if name in ("GA", "MA") and result.get("approach_stats") and show_details:
                st.subheader(f"Best {name} Approach for Each Operation")
                operations = [
                    "Parent Selection", "Crossover", "Mutation", "Survivor Selection"
                ]
                available = [
                    (operation, result["approach_stats"].get(operation))
                    for operation in operations
                    if result["approach_stats"].get(operation)
                    and result["approach_stats"].get(operation) != "N/A"
                ]
                if available:
                    approach_columns = st.columns(len(available))
                    for column, (operation, method) in zip(approach_columns, available):
                        column.metric(operation, method)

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
        comparison_df = pd.DataFrame(
            [{"Algorithm": name, **score_values(result)}
             for name, result in results.items()]
        ).sort_values(
            ["Hard penalty", "Soft penalty"], kind="stable"
        ).reset_index(drop=True)
        comparison_df.insert(0, "Rank", comparison_df.index + 1)
        st.caption(
            "Ranking: higher hard fitness (fewer hard penalty) wins; if equal, "
            "higher soft fitness wins. Totals are shown for information only."
        )
        st.dataframe(
            comparison_df,
            hide_index=True,
            use_container_width=True,
            column_config={
                label: st.column_config.NumberColumn(format="%.6f")
                for label in ("Hard fitness", "Soft fitness", "Total fitness")
            },
        )

        for heading, kind, number_format in (
            ("Penalty (lower is better)", "penalty", ",.0f"),
            ("Fitness (higher is better)", "fitness", ".3g"),
        ):
            st.subheader(heading)
            columns = st.columns(3)
            for column, part in zip(columns, ("Hard", "Soft", "Total")):
                column.altair_chart(
                    score_chart(comparison_df, f"{part} {kind}", number_format),
                    use_container_width=True,
                )

        winner = comparison_df.iloc[0]
        st.success(
            f"Best result: {winner['Algorithm']} | "
            f"Hard penalty: {winner['Hard penalty']:,.0f} | "
            f"Soft penalty: {winner['Soft penalty']:,.2f}"
        )
