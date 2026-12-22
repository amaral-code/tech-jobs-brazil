"""Writes the technology part of the lake in two small files, to load in BigQuery: data/bigquery/{rais_tech,caged_tech}.parquet.

The free BigQuery sandbox keeps 10 GB. All 434 million rows do not fit; the 29 technology occupations do.
"""

from analysis.db import ROOT, connect

OUT = ROOT / "data" / "bigquery"
TABLES = {
    "rais_tech": """
        select r.year, s.code as state, o.family, o.name as occupation, r.sex, r.schooling, r.age, r.size, r.hours, r.contract, r.pay_december::double * p.to_last as pay
        from rais r join occupation o using (occupation) join state s on s.id = r.state join price p on p.month = r.year::integer * 100 + 12
        where r.active = 1""",
    "caged_tech": """
        select make_date(c.month // 100, c.month % 100, 1) as month, s.code as state, o.family, o.name as occupation, c.balance, c.weight
        from caged c join occupation o using (occupation) left join state s on s.id = c.state
        where c.month >= 202101""",
}


def main() -> None:
    con = connect()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, sql in TABLES.items():
        path = OUT / f"{name}.parquet"
        con.execute(f"copy ({sql} order by all) to '{path.as_posix()}' (format parquet, compression zstd, compression_level 19)")
        rows = con.execute(f"select count(*) from '{path.as_posix()}'").fetchone()[0]
        print(f"{path.name}: {rows:,} rows, {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
