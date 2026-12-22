"""Writes dashboard/data.json from results/. It is the only file the page reads."""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS, OUT = ROOT / "results", ROOT / "dashboard" / "data.json"
LABEL = {"Data": "data", "Development": "development", "Infrastructure and support": "infrastructure and support", "Security": "security", "Management": "management"}
MONEY = {"d": 0, "pre": "R$ "}
FEW = 30


def build() -> dict:
    n = json.loads((RESULTS / "numbers.json").read_text(encoding="utf-8"))
    states, pay, hiring, flow, same = (pd.read_csv(RESULTS / f"{f}.csv") for f in ("jobs_by_state", "pay", "hiring_pay", "flow", "same_profile_by_state"))
    pay = pay[pay.year == 2025]
    jobs, net = n["jobs"], n["net_same_months"]
    flow["net_12"] = flow.sort_values("month").groupby("family").net.transform(lambda s: s.rolling(12).sum())
    charts_pay = {k: pay[(pay.family == f) & (pay.name == "all") & (pay.state != "BR")] for k, f in LABEL.items()}
    return {
        "title": "Technology jobs in Brazil: where they are and what they pay",
        "question": "A technology company decides where to open jobs and what salary to offer. The metric is the cost of the team against the market.",
        "answer": f"The market has {jobs['technology']['2025'] / 1000:.0f} thousand formal jobs, but almost stopped growing: {net['2026']['technology'] / 1000:.1f} thousand new jobs in January to October 2026, against {net['2021']['technology'] / 1000:.0f} thousand in the same months of 2021. The same developer costs {-n['same_profile']['PE']['percent']:.0f}% less in Pernambuco than in São Paulo.",
        "kpis": [
            {"label": "Technology jobs, Dec 2025", "value": f"{jobs['technology']['2025'] / 1000:.0f}k", "note": f"{jobs['technology']['growth']:+.0f}% since 2020; all jobs {jobs['all jobs']['growth']:+.0f}%"},
            {"label": "Jobs in data", "value": f"{jobs['data']['2025'] / 1000:.0f}k", "note": f"{jobs['data']['growth']:+.0f}% since 2020"},
            {"label": "Median pay in data, São Paulo", "value": f"R$ {n['pay']['data']['SP']['2025']:,.0f}", "note": f"R$ {n['pay']['data']['BR']['2025']:,.0f} in Brazil"},
            {"label": "Women, same profile", "value": f"{n['women']['percent']:.0f}%", "note": "against men, all technology"},
        ],
        "filters": [{"key": "family", "label": "Area", "options": list(LABEL), "value": "Development"}],
        "charts": [
            {"title": "New jobs in 12 months", "subtitle": "Hirings minus dismissals, sum of the last 12 months", "type": "line", "by": "family", "format": {"d": 0}, "ref": {"y": 0, "label": ""},
             "data": {k: {"x": [f"{m // 100}-{m % 100:02d}-01" for m in g.month], "series": [{"name": "New jobs", "y": g.net_12.astype(int).tolist()}]} for k, f in LABEL.items() for g in [flow[(flow.family == f) & flow.net_12.notna()].sort_values("month")]}},
            {"title": "Pay of who is being hired", "subtitle": "Median salary in the contract by quarter, full time, prices of October 2026", "type": "line", "by": "family", "format": MONEY, "zero": False,
             "data": {k: {"x": [f"{y}-{3 * q - 2:02d}-01" for y, q in zip(b.index.get_level_values(0), b.index.get_level_values(1), strict=True)], "series": [{"name": n_, "y": b[s].round(0).tolist()} for n_, s in (("Brazil", "BR"), ("São Paulo", "SP"))]}
                      for k, f in LABEL.items() for b in [hiring[(hiring.family == f) & hiring.state.isin(["BR", "SP"])].pivot(index=["year", "quarter"], columns="state", values="median")]}},
            {"title": "Median pay by state", "subtitle": "R$ a month, December 2025, prices of October 2026, 30 hours a week or more", "type": "brazil", "by": "family", "format": MONEY,
             "data": {k: {"values": {r.state: round(r.median) for r in g.itertuples()}, "notes": {r.state: f"{r.workers:,} people" for r in g.itertuples()}} for k, g in charts_pay.items()},
             "note": f"States with less than {FEW} people in the area have no value."},
            {"title": "The same profile in another state", "subtitle": "Pay against São Paulo: same occupation, schooling, age and company size", "type": "bar", "by": "family", "format": {"d": 0, "suf": "%"},
             "data": {k: {"rows": [{"label": r.state, "v": [round(r.percent, 1)], "lo": round(r.low, 1), "hi": round(r.high, 1), "note": f"{r.workers:,} people"} for r in same[same.family == f].sort_values("workers", ascending=False).head(12).sort_values("percent").itertuples()]} for k, f in LABEL.items()},
             "note": "The 12 states with most people in the area. Lines: 95% intervals; when they cross zero, the difference is not proven."},
            {"title": "Pay by occupation", "subtitle": "Brazil, December 2025, prices of October 2026", "type": "table", "wide": True, "by": "family",
             "data": {k: {"cols": ["Occupation", "People", "1 in 4 earns less than", "Median", "1 in 4 earns more than"], "rows": [[r.name, r.workers, round(r.p25), round(r.median), round(r.p75)] for r in pay[(pay.family == f) & (pay.state == "BR") & (pay.name != "all")].sort_values("workers", ascending=False).itertuples(index=False)],
                          "formats": [{}, {"d": 0}, MONEY, MONEY, MONEY]} for k, f in LABEL.items()}},
            {"title": "Jobs by state", "subtitle": "People employed on 31 December", "type": "table", "wide": True, "by": "family",
             "data": {k: {"cols": ["State", "2020", "2025", "Growth"], "rows": [[r.state, r.jobs_2020, r.jobs_2025, round(100 * (r.jobs_2025 / r.jobs_2020 - 1), 1) if r.jobs_2020 >= FEW else None] for r in states[states.family == f].sort_values("jobs_2025", ascending=False).itertuples()],
                          "formats": [{}, {"d": 0}, {"d": 0}, {"d": 0, "suf": "%"}]} for k, f in LABEL.items()}},
        ],
        "source": "Ministry of Labour: RAIS 2020 and 2025, Novo CAGED January 2021 to October 2026. IBGE: IPCA. Formal jobs only: freelancers and people hired as companies (PJ) are not counted.",
        "repo": "https://github.com/amaral-code/tech-jobs-brazil",
    }


def main() -> None:
    OUT.write_text(json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("dashboard/data.json written")


if __name__ == "__main__":
    main()
