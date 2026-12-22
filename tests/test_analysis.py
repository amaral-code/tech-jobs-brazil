"""The real SQL files run on a small lake where the answers are known."""

import duckdb
import numpy as np
import pandas as pd
import pytest

from analysis import db, gaps

RAIS = {
    "year": "smallint",
    "state": "tinyint",
    "city": "varchar",
    "occupation": "varchar",
    "industry": "varchar",
    "schooling": "tinyint",
    "hours": "smallint",
    "age": "smallint",
    "race": "tinyint",
    "sex": "tinyint",
    "pay_december": "float",
    "pay_average": "float",
    "size": "tinyint",
    "months": "float",
    "contract": "smallint",
    "active": "tinyint",
}
CAGED = {
    "month": "integer",
    "state": "tinyint",
    "city": "varchar",
    "occupation": "varchar",
    "industry": "varchar",
    "balance": "tinyint",
    "weight": "tinyint",
    "category": "smallint",
    "schooling": "tinyint",
    "hours": "float",
    "age": "smallint",
    "race": "tinyint",
    "sex": "tinyint",
    "movement": "tinyint",
    "intermittent": "tinyint",
    "pay": "float",
}
WORKER = {
    "year": 2025,
    "state": 35,
    "city": "355030",
    "occupation": "212405",
    "industry": "6201501",
    "schooling": 9,
    "hours": 44,
    "age": 31,
    "race": 2,
    "sex": 1,
    "pay_december": 10000.0,
    "pay_average": 10000.0,
    "size": 5,
    "months": 12.0,
    "contract": 10,
    "active": 1,
}
MOVE = {
    "month": 202103,
    "state": 35,
    "city": "355030",
    "occupation": "212405",
    "industry": "6201501",
    "balance": 1,
    "weight": 1,
    "category": 101,
    "schooling": 9,
    "hours": 44.0,
    "age": 31,
    "race": 1,
    "sex": 1,
    "movement": 20,
    "intermittent": 0,
    "pay": 8000.0,
}


def save(path, rows, types):
    path.parent.mkdir(parents=True)
    df = pd.DataFrame(rows)  # noqa: F841 (read by DuckDB)
    duckdb.sql(f"copy (select {', '.join(f'{c}::{t} as {c}' for c, t in types.items())} from df) to '{path.as_posix()}' (format parquet)")


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    lake = tmp_path_factory.mktemp("lake")
    people = [WORKER | {"year": 2020, "pay_december": 8000.0}] * 40  # São Paulo, 2020
    people += [WORKER] * 60 + [WORKER | {"sex": 2, "pay_december": 9000.0}] * 40  # women earn 10% less, same profile
    people += [WORKER | {"state": 26, "pay_december": 7500.0}] * 300  # Pernambuco pays 25% less
    people += [WORKER | {"pay_december": 99999.0, "active": 0}] * 50 + [WORKER | {"pay_december": 99999.0, "contract": 30}] * 50  # left the job; civil servant
    people += [WORKER | {"occupation": "411010"}] * 10  # not technology
    people += [WORKER | {"state": 33, "schooling": 7, "pay_december": 8000.0}] * 30 + [WORKER | {"state": 33}] * 30  # Rio: the degree pays 25% more
    save(lake / "rais" / "year=2025" / "a.parquet", people, RAIS)
    moves = [MOVE] * 50 + [MOVE | {"balance": -1}] * 20 + [MOVE | {"balance": -1, "weight": -1}] * 5 + [MOVE | {"balance": 1, "weight": -1}] * 2  # 5 hirings and 2 dismissals cancelled
    save(lake / "caged" / "year=2021" / "a.parquet", moves, CAGED)
    return db.connect(lake=lake)


def test_jobs_count_only_who_was_employed(con):
    t = db.run("01_jobs", con)[0].set_index(["family", "year"]).jobs
    assert t["development", 2025] == 60 + 40 + 300 + 50 + 60 and t["all jobs", 2025] == t["development", 2025] + 10


def test_pay_is_in_the_prices_of_the_last_month(con):
    t = db.run("03_pay", con)[0].set_index(["year", "state", "name"])["median"]
    ipca = pd.read_csv(db.ROOT / "data" / "ipca.csv").set_index("month").ipca
    since = (1 + ipca[(ipca.index > 202012) & (ipca.index <= db.LAST)] / 100).prod()
    assert t[2020, "SP", "all"] == pytest.approx(8000 * since, rel=1e-6)
    assert t[2025, "SP", "all"] < 12000  # civil servants and people who left are out


def test_exclusions_cancel_movements(con):
    r = db.run("05_flow", con)[0].iloc[0]
    assert (r.hired, r.left_job, r.net) == (45, 18, 27)


def test_gap_between_women_and_men(con):
    g = gaps.gap(db.run("06_like_for_like", con)[0], "women", "men")
    assert g["percent"] == pytest.approx(-10, abs=0.01) and g["people"] == 40


def test_degree_in_the_same_job(con):
    assert gaps.gap(db.run("07_schooling", con)[0], "degree", "secondary")["percent"] == pytest.approx(25, abs=0.01)


def test_same_profile_in_another_state(con):
    t = gaps.against_state(db.run("09_same_profile_by_state", con)[0]).iloc[0]
    mix = np.exp(0.6 * np.log(10000) + 0.4 * np.log(9000))
    assert t.state == "PE" and t.percent == pytest.approx(100 * (7500 / mix - 1), abs=0.01)


def test_like_for_like_removes_a_false_gap():
    """Same pay in each occupation, but women work more in the one that pays less."""
    c = pd.DataFrame({"occupation": ["a", "b"], "state": [35, 35], "women": [90, 10], "men": [10, 90], "women_log_pay": np.log([5000, 9000]), "men_log_pay": np.log([5000, 9000])})
    assert gaps.raw_gap(c, "women", "men") < -30 and gaps.gap(c, "women", "men")["percent"] == pytest.approx(0)


def test_cost_counts_columns_and_partitions(con):
    all_years, one_year = db.cost(db.query("03_pay"), con), db.cost(db.query("06_like_for_like"), con)
    assert db.columns_read(db.query("01_jobs"), con) == {"rais": {"occupation", "active", "year"}}
    assert one_year["rows"] == all_years["rows"] - 40 and one_year["gb"] < one_year["gb_all"] / 5


@pytest.mark.parametrize("name", [p.stem for p in sorted(db.SQL.glob("0[1-9]_*.sql"))])
def test_every_query_runs(con, name):
    assert len(db.run(name, con)[0])
