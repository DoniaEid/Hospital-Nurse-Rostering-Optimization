# Dataset Constraints — Simple Guide

The application reads the rules from `Dataset/Instance3.txt`.

## Hard constraints

1. **One shift per nurse per day:** the schedule stores one value for each nurse/day, so a nurse cannot receive two shifts on one day.
2. **Shift limits / eligibility:** each nurse has a maximum count for D, N, and O. A zero means that shift is not allowed. Exceeding any maximum is a hard violation.
3. **Fixed days off:** a nurse must be `OFF` on every day listed in `SECTION_DAYS_OFF`.
4. **Forbidden shift order:** a shift must not be followed by a shift listed in its forbidden list. For example, `N,480,D` means Night cannot be followed by Day.

## Soft constraints

5. **Minimum total minutes:** working fewer minutes than the contract minimum adds a penalty.
6. **Maximum total minutes:** working more minutes than the contract maximum adds a penalty.
7. **Maximum consecutive working days:** a continuous work run longer than the limit adds a penalty.
8. **Minimum consecutive working days:** a work run shorter than the minimum adds a penalty.
9. **Minimum consecutive days off:** an OFF run shorter than the minimum adds a penalty.
10. **Maximum working weekends:** a weekend is counted as worked if the nurse works Saturday or Sunday. Weekends above the limit add a penalty.
11. **Shift-on requests:** not assigning the requested shift on that day adds the request weight.
12. **Shift-off requests:** assigning the requested shift on that day adds the request weight.
13. **Coverage:** staffing below or above the required number adds the corresponding under/over weight from `SECTION_COVER`.

## Penalty values

- Schedules are **not** ranked by adding hard and soft together. Each penalty is converted to `fitness = 1 / (1 + penalty)` (higher is better). Fitness is the pair `(hard, soft)`, compared in order:
  1. higher hard fitness is better;
  2. if the hard fitness is equal, higher soft fitness is better;
  3. if both are equal, the schedules are tied.
- Each hard violation adds `100`.
- Contract soft violations add `10` per unit. Minute differences are converted to hours before applying the penalty.
- Coverage and request penalties use the exact weights in the dataset.

`OFF` means that the nurse is not assigned to a shift. Day indexes in the dataset start at zero. The planning horizon starts on Monday.
