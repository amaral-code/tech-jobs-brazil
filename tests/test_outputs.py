"""What is published must be what was calculated."""

import json

import pandas as pd
import pytest

from analysis.db import ROOT, SQL
from dashboard.build import build

N = json.loads((ROOT / "results/numbers.json").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8")
JOBS, NET, PAY, WOMEN, SAME, COST = N["jobs"], N["net_same_months"], N["pay"], N["women"], N["same_profile"], N["cost"]


def test_dashboard_file_is_current():
    assert json.loads((ROOT / "dashboard/data.json").read_text(encoding="utf-8")) == json.loads(json.dumps(build()))


def test_two_official_sources_agree():
    """Jobs of 2020 plus hirings minus dismissals must be close to the jobs of 2025."""
    assert N["stock_check"]["expected"] == pytest.approx(N["stock_check"]["found"], rel=0.03)


def test_occupations_have_one_family():
    o = pd.read_csv(SQL / "occupations.csv", dtype=str)
    assert o.occupation.is_unique and o.occupation.str.fullmatch(r"\d{6}").all() and o.family.nunique() == 5


def test_states_add_up_to_the_country():
    s = pd.read_csv(ROOT / "results/jobs_by_state.csv").groupby("family").jobs_2025.sum()
    assert all(s[f] == pytest.approx(JOBS[f]["2025"], rel=0.001) for f in s.index)


@pytest.mark.parametrize(
    "text",
    [
        f"{JOBS['technology']['2025'] / 1000:.0f} thousand",
        f"{JOBS['technology']['growth']:.0f}%",
        f"{JOBS['all jobs']['growth']:.0f}%",
        f"{NET['2026']['technology'] / 1000:.1f} thousand",
        f"{NET['2021']['technology'] / 1000:.0f} thousand",
        f"{JOBS['data']['growth']:.0f}%",
        f"{JOBS['data']['2025'] / 1000:.0f} thousand",
        f"{N['hired_share_of_growth']['data']:.0f}%",
        f"R$ {PAY['data']['SP']['2025']:,.0f}",
        f"{PAY['data']['SP']['real_growth']:.0f}%",
        f"R$ {PAY['data']['BR']['2025']:,.0f}",
        f"R$ {N['data_scientist']['SP']:,.0f}",
        f"{-WOMEN['percent']:.0f}% less",
        f"{-WOMEN['high']:.0f} to {-WOMEN['low']:.0f}",
        f"{N['degree']['percent']:.0f}%",
        f"{-SAME['PE']['percent']:.0f}% less",
        f"{-SAME['PE']['high']:.0f} to {-SAME['PE']['low']:.0f}",
        f"R$ {N['example']['saving_million']:.1f} million",
        f"{COST['rows_total'] / 1e6:.0f} million",
        f"{COST['gb']:.0f} GB",
        f"{COST['gb_all']:.0f} GB",
        f"US$ {COST['usd']:.2f}",
        f"US$ {COST['usd_all']:.2f}",
    ],
)
def test_readme_numbers_come_from_the_results(text):
    assert text in README


def test_bigquery_gives_the_same_answers():
    """bigquery_answers.csv was copied from the BigQuery console; the other side is DuckDB."""
    a = pd.read_csv(ROOT / "results/bigquery_answers.csv").set_index("item").bigquery
    for item, value in a.items():
        kind, *name, last = item.split()
        if kind == "jobs":
            assert value == JOBS[name[0]][last]
        elif kind == "median":
            assert value == pytest.approx(PAY[name[0]]["BR"][last], rel=0.001)
        elif kind == "net":
            assert value == NET[last]["technology"]
        else:
            assert value == pytest.approx(SAME[last]["percent"], abs=0.06)


def test_readme_has_the_real_bigquery_bill():
    b = pd.read_csv(ROOT / "results/bigquery.csv")
    assert f"{b.bytes_processed.sum() / 1e6:.0f} MB" in README
