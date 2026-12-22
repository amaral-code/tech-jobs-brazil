"""Runs the files of sql/ on the Parquet lake and measures how much each one reads."""

import re
import time
from pathlib import Path

import duckdb
import pandas as pd
import sqlglot
from sqlglot import exp

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"
LAST = 202610  # last month of CAGED in the study; salaries are in the prices of this month
PRICE_PER_TIB = 6.25  # BigQuery on demand, US$ (first TiB of the month is free)
STRING = {"city": 6, "occupation": 6, "industry": 7}  # characters; BigQuery counts 2 bytes more for each string and 8 for each number
SOURCE_COLUMNS = {"rais": 60, "caged": 28}  # columns of the original files


def connect(lake: Path = ROOT / "data" / "lake", root: Path = ROOT, last: int = LAST) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(config={"threads": 6, "memory_limit": "6GB"})
    con.execute((SQL / "00_views.sql").read_text(encoding="utf-8").format(lake=lake.as_posix(), root=root.as_posix(), last=last))
    return con


def query(name: str) -> str:
    return (SQL / f"{name}.sql").read_text(encoding="utf-8")


def columns_read(sql: str, con: duckdb.DuckDBPyConnection) -> dict[str, set[str]]:
    """Columns that each big table needs, from the text of the query. That is what BigQuery bills: whole columns of the partitions read."""
    tree = sqlglot.parse_one(sql, dialect="duckdb")
    names = {c.name for c in tree.find_all(exp.Column)} | {i.name for u in tree.find_all(exp.Join) for i in (u.args.get("using") or [])}
    out = {}
    for table in ("rais", "caged"):
        if any(t.name == table for t in tree.find_all(exp.Table)):
            own = {r[0] for r in con.execute(f"describe {table}").fetchall()}
            out[table] = names & own
    return out


def rows_read(sql: str, table: str, con: duckdb.DuckDBPyConnection) -> int:
    """Rows of the yearly partitions the query needs."""
    if table == "rais" and re.search(r"r\.year = 2025 and", sql):
        return con.execute("select count(*) from rais where year = 2025").fetchone()[0]
    return con.execute(f"select count(*) from {table}").fetchone()[0]


def cost(sql: str, con: duckdb.DuckDBPyConnection) -> dict:
    """Bytes the query reads by column and partition, against reading everything."""
    read = everything = rows = 0
    for table, columns in columns_read(sql, con).items():
        n = rows_read(sql, table, con)
        rows += n
        read += n * sum(STRING[c] + 2 if c in STRING else 8 for c in columns)
        everything += con.execute(f"select count(*) from {table}").fetchone()[0] * SOURCE_COLUMNS[table] * 8
    return {"rows": rows, "gb": read / 1e9, "gb_all": everything / 1e9, "usd": read / 2**40 * PRICE_PER_TIB, "usd_all": everything / 2**40 * PRICE_PER_TIB}


def run(name: str, con: duckdb.DuckDBPyConnection) -> tuple[pd.DataFrame, dict]:
    sql, start = query(name), time.perf_counter()
    df = con.execute(sql).df()
    return df, {"query": name, "seconds": round(time.perf_counter() - start, 1), **cost(sql, con)}


def total_rows(con: duckdb.DuckDBPyConnection) -> int:
    return con.execute("select (select count(*) from rais) + (select count(*) from caged)").fetchone()[0]
