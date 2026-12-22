# Data dictionary

The lake (`data/lake`) is created by `python run.py` and is not in the repository.

## `rais`: one row per contract in the year

| Column | Meaning |
|---|---|
| `year` | 2020 or 2025 |
| `state`, `city` | IBGE codes |
| `occupation` | CBO, six digits |
| `industry` | CNAE 2.0, seven digits |
| `schooling` | 1 to 11; 7 = secondary, 9 = degree, 10 and 11 = postgraduate |
| `hours` | Hours a week in the contract |
| `age`, `race`, `sex` | Sex: 1 man, 2 woman |
| `pay_december`, `pay_average` | R$ of the year |
| `size` | Size of the establishment, in bands |
| `months` | Months in the job |
| `contract` | 10 to 25 and 60 to 75 = labour law (CLT) |
| `active` | 1 = employed on 31 December |

## `caged`: one row per movement

| Column | Meaning |
|---|---|
| `month` | Month of the movement (YYYYMM) |
| `balance` | +1 hiring, −1 dismissal; the opposite when it is an exclusion |
| `weight` | −1 for exclusions, +1 for the others |
| `pay` | Salary in the contract, R$ of the month |
| `intermittent` | 1 = paid by the hour, only when called |
| `movement`, `category` | Official codes |
| Others | As in `rais`; sex: 1 man, 3 woman |

## `results/`

`jobs`, `jobs_by_state`, `pay` (25%, median and 75%), `hiring_pay`, `flow`, `same_profile_by_state`, `check` and `query_cost`. `numbers.json` has every number of the README.
