"""Runs every query, writes results/numbers.json and the tables behind the dashboard."""

import json

import numpy as np
import pandas as pd

from analysis import db, gaps

RESULTS = db.ROOT / "results"
TECH = ["data", "development", "infrastructure and support", "security", "management"]
TEAM, SALARIES = 50, 13.33  # developers in the example; salaries a year with the 13th and the holiday bonus
CHEAPER = "PE"  # state of the example: more than 10,000 developers and the interval far from zero


def rounded(x):
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    return round(float(x), 3) if isinstance(x, (float, np.floating)) else int(x) if isinstance(x, (int, np.integer)) else x


def growth(before: float, after: float) -> float:
    return 100 * (after / before - 1)


def numbers(t: dict[str, pd.DataFrame]) -> dict:
    jobs = t["01_jobs"].pivot(index="family", columns="year", values="jobs")
    tech = jobs.loc[TECH].sum()
    by_group = t["03_pay"].set_index(["year", "state", "family", "name"])
    pay, people = by_group["median"], by_group.workers
    flow = t["05_flow"].assign(year=lambda d: d.month // 100)
    flow = flow[flow.month % 100 <= db.LAST % 100]  # same months of every year
    net = flow.pivot_table(index="year", columns="family", values="net", aggfunc="sum")
    check = t["08_check"].set_index("family")
    states = gaps.against_state(t["09_same_profile_by_state"]).set_index(["family", "state"])
    sex, school = t["06_like_for_like"], t["07_schooling"]
    sp_dev = pay[2025, "SP", "development", "all"]
    return {
        "jobs": {f: {"2020": v[2020], "2025": v[2025], "growth": growth(v[2020], v[2025])} for f, v in [*jobs.iterrows(), ("technology", tech)]},
        "net_same_months": {str(y): {"technology": r.sum(), **r.to_dict()} for y, r in net.iterrows()},
        "hired_share_of_growth": {f: 100 * check.net[f] / (check.jobs_2025[f] - check.jobs_2020[f]) for f in ("data", "development")},
        "stock_check": {"expected": check.jobs_2020.sum() + check.net.sum(), "found": check.jobs_2025.sum()},
        "pay": {f: {s: {"2020": pay[2020, s, f, "all"], "2025": pay[2025, s, f, "all"], "real_growth": growth(pay[2020, s, f, "all"], pay[2025, s, f, "all"])} for s in ("BR", "SP")} for f in TECH},
        "data_scientist": {"people": people[2025, "BR", "data", "Data scientist"], "BR": pay[2025, "BR", "data", "Data scientist"], "SP": pay[2025, "SP", "data", "Data scientist"]},
        "women": {"raw": gaps.raw_gap(sex, "women", "men"), **gaps.gap(sex, "women", "men"), "by_family": {f: gaps.gap(g, "women", "men") for f, g in sex.groupby("family")}},
        "degree": gaps.gap(school, "degree", "secondary"),
        "postgraduate": gaps.gap(school, "postgraduate", "degree"),
        "same_profile": {s: states.loc[("development", s)].to_dict() for s in ("PE", "MG", "BA", "CE", "RS", "SC", "RJ")},
        "example": {"state": CHEAPER, "team": TEAM, "saving_million": TEAM * SALARIES * sp_dev * -states.percent["development", CHEAPER] / 1e8},
    }


def main() -> None:
    con, tables, costs = db.connect(), {}, []
    for path in sorted(db.SQL.glob("0[1-9]_*.sql")):
        tables[path.stem], measured = db.run(path.stem, con)
        costs.append(measured)
    n = numbers(tables)
    cost = pd.DataFrame(costs)
    n["cost"] = {"rows_total": db.total_rows(con), "queries": len(cost), **cost[["gb", "gb_all", "usd", "usd_all", "seconds"]].sum().to_dict()}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "numbers.json").write_text(json.dumps(rounded(n), indent=2) + "\n", encoding="utf-8", newline="\n")
    keep = {"01_jobs": "jobs", "02_jobs_by_state": "jobs_by_state", "03_pay": "pay", "04_hiring_pay": "hiring_pay", "05_flow": "flow", "08_check": "check"}
    for name, out in keep.items():
        tables[name].to_csv(RESULTS / f"{out}.csv", index=False, float_format="%.2f", lineterminator="\n")
    gaps.against_state(tables["09_same_profile_by_state"]).to_csv(RESULTS / "same_profile_by_state.csv", index=False, float_format="%.2f", lineterminator="\n")
    cost.drop(columns="seconds").to_csv(RESULTS / "query_cost.csv", index=False, float_format="%.3f", lineterminator="\n")
    print(f"{len(cost)} queries in {cost.seconds.sum():.0f} s over {n['cost']['rows_total'] / 1e6:.0f} million rows")


if __name__ == "__main__":
    main()
