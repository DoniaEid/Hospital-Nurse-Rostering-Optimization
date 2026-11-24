from memetic_algorithm.memetic_algorithm import run_memetic_algorithm as run_ma
from genetic_algorithm.genetic_algorithm import run_genetic_algorithm as run_ga
from backtracking.backtracking_algorithm import run_backtracking as run_bt
from genetic_algorithm.instance import load_constraints
from genetic_algorithm.population import create_population
import copy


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


population_size = 10
max_generations = 100


# Create Initial Population ONCE
initial_population = create_population(
    nurses,
    days,
    shifts,
    population_size
)


# Run Genetic Algorithm
ga_fitness, ga_hard, ga_soft, ga_best = run_ga(
    days,
    shifts,
    copy.deepcopy(initial_population),
    max_generations
)


# Run Backtracking Search (hard-constraint feasible schedule)
bt_fitness, bt_hard, bt_soft, bt_best = run_bt(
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


# Run Memetic Algorithm
ma_fitness, ma_hard, ma_soft, ma_best = run_ma(
    days,
    shifts,
    copy.deepcopy(initial_population),
    max_generations
)


# Print Final Comparison
print("\n========== FINAL COMPARISON ==========")

print("\nGenetic Algorithm (GA)")
print("Fitness:", ga_fitness)
print("Hard Violations:", ga_hard)
print("Soft Violations:", ga_soft)

print("\nMemetic Algorithm (MA)")
print("Fitness:", ma_fitness)
print("Hard Violations:", ma_hard)
print("Soft Violations:", ma_soft)

print("\nBacktracking Search")
print("Fitness:", bt_fitness)
print("Hard Violations:", bt_hard)
print("Soft Violations:", bt_soft)


# Print GA Best Schedule
print("\n========== GENETIC ALGORITHM BEST SCHEDULE ==========")

for i in range(len(nurses)):
    print(f"\nNurse: {nurses[i]}")
    print("Schedule:", ga_best[i])


# Print MA Best Schedule
print("\n========== MEMETIC ALGORITHM BEST SCHEDULE ==========")

for i in range(len(nurses)):
    print(f"\nNurse: {nurses[i]}")
    print("Schedule:", ma_best[i])


# Print Backtracking Best Schedule
print("\n========== BACKTRACKING BEST SCHEDULE ==========")

for i in range(len(nurses)):
    print(f"\nNurse: {nurses[i]}")
    print("Schedule:", bt_best[i])







