"""Turns the official text files (RAIS and Novo CAGED) into Parquet, with the few columns the study needs.

python -m extract.lake            converts what was downloaded and not converted yet

Text is read once. After that every query reads only the columns and the partitions it needs.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW, TMP, LAKE = ROOT / "data" / "raw", ROOT / "data" / "tmp", ROOT / "data" / "lake"
# our name: start of the name in the file (the header changes from year to year)
RAIS = {
    "occupation": r"CBO (2002 Ocupação|Ocupação 2002)", "industry": r"CNAE 2\.0 Subclasse", "active": r"(Ind )?Vínculo Ativo 31/12", "schooling": r"Escolaridade após 2005", "hours": r"Qtd Hora Contr",
    "age": r"Idade", "city": r"Município( - Código)?$", "race": r"Raça Cor", "sex": r"Sexo", "pay_december": r"Vl Rem(un)? Dezembro Nom", "pay_average": r"Vl Rem(un)? Média Nom",
    "size": r"Tamanho Estabelecimento", "months": r"Tempo Emprego", "contract": r"Tipo Vínculo",
}
CAGED = {
    "month": r"competênciamov", "state": r"uf", "city": r"município", "industry": r"subclasse", "balance": r"saldomovimentação", "occupation": r"cbo2002ocupação", "category": r"categoria",
    "schooling": r"graudeinstrução", "age": r"idade", "hours": r"horascontratuais", "race": r"raçacor", "sex": r"sexo", "movement": r"tipomovimentação", "intermittent": r"indtrabintermitente",
    "pay": r"salário$",
}


class LayoutError(Exception):
    """The file is not what the pipeline expects."""


def match(header: list[str], wanted: dict[str, str]) -> dict[str, str]:
    """Our name -> name in the file. Stops if a column is missing."""
    out = {}
    for ours, pattern in wanted.items():
        found = [h for h in header if re.match(pattern + r"( |$|-)", h, re.IGNORECASE)] or [h for h in header if re.match(pattern, h, re.IGNORECASE)]
        if not found:
            raise LayoutError(f"column not found: {ours} ({pattern})")
        out[ours] = found[0]
    return out


def number(column: str) -> str:
    """'0000003009,56', '3009.56' and '{ñ class}' in the same function."""
    return f"try_cast(replace(trim({column}), ',', '.') as double)"


def code(column: str, digits: int) -> str:
    return f"lpad(trim({column}), {digits}, '0')"


def rais_select(c: dict[str, str], year: int) -> str:
    q = {k: '"' + v.replace('"', '""') + '"' for k, v in c.items()}
    return f"""select {year}::smallint as year, left(trim({q['city']}), 2)::tinyint as state, trim({q['city']}) as city,
        {code(q['occupation'], 6)} as occupation, {code(q['industry'], 7)} as industry,
        {number(q['schooling'])}::tinyint as schooling, {number(q['hours'])}::smallint as hours, {number(q['age'])}::smallint as age,
        {number(q['race'])}::tinyint as race, {number(q['sex'])}::tinyint as sex,
        {number(q['pay_december'])}::float as pay_december, {number(q['pay_average'])}::float as pay_average,
        {number(q['size'])}::tinyint as size, {number(q['months'])}::float as months,
        {number(q['contract'])}::smallint as contract, {number(q['active'])}::tinyint as active"""


def caged_select(c: dict[str, str], kind: str) -> str:
    q = {k: '"' + v + '"' for k, v in c.items()}
    sign = -1 if kind == "EXC" else 1  # an exclusion cancels a movement sent before, so it enters with the opposite sign
    return f"""select {q['month']}::integer as month, {q['state']}::tinyint as state, trim({q['city']}) as city,
        {code(q['occupation'], 6)} as occupation, {code(q['industry'], 7)} as industry,
        ({sign} * {number(q['balance'])})::tinyint as balance, {sign}::tinyint as weight, {number(q['category'])}::smallint as category,
        {number(q['schooling'])}::tinyint as schooling, {number(q['hours'])}::float as hours, {number(q['age'])}::smallint as age,
        {number(q['race'])}::tinyint as race, {number(q['sex'])}::tinyint as sex, {number(q['movement'])}::tinyint as movement,
        {number(q['intermittent'])}::tinyint as intermittent, {number(q['pay'])}::float as pay"""


def unpack(archive: Path) -> Path:
    """Text file inside the 7z. Windows and Linux both have libarchive's tar (bsdtar)."""
    folder = TMP / archive.stem
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    tar = Path(os.environ.get("SYSTEMROOT", "")) / "System32" / "tar.exe"
    subprocess.run([str(tar) if tar.exists() else "bsdtar", "-xf", str(archive), "-C", str(folder)], check=True)
    files = [f for f in folder.rglob("*") if f.is_file()]
    if len(files) != 1:
        raise LayoutError(f"{archive.name}: expected one file inside, found {len(files)}")
    return files[0]


def convert(text: Path, target: Path, kind: str, year: int | None = None) -> int:
    with text.open("rb") as f:
        raw = f.readline()
    encoding = "utf-8" if b"\xc3" in raw else "latin-1"
    line = raw.decode(encoding).lstrip("\ufeff").rstrip("\r\n")
    sep = ";" if line.count(";") > line.count(",") else ","
    header = [h.strip().strip('"') for h in line.split(sep)]
    names, seen = [], set()
    for h in header:  # "Tipo Estab" comes twice
        names.append(h if h not in seen else h + " 2")
        seen.add(h)
    select = rais_select(match(names, RAIS), year) if kind == "RAIS" else caged_select(match(names, CAGED), kind)
    columns = ", ".join("'" + n.replace("'", "''") + "': 'varchar'" for n in names)
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(".part")
    with duckdb.connect(config={"threads": 6, "memory_limit": "6GB", "temp_directory": str(TMP / "duck")}) as con:
        con.execute(f"""copy ({select} from read_csv('{text.as_posix()}', delim='{sep}', quote='"', header=true, columns={{{columns}}}, encoding='{encoding}', null_padding=false) order by occupation)
                        to '{part.as_posix()}' (format parquet, compression zstd, row_group_size 250000)""")
        rows = con.execute(f"select count(*) from read_parquet('{part.as_posix()}')").fetchone()[0]
    part.replace(target)
    return rows


def target_of(archive: Path) -> tuple[Path, str, int | None]:
    if m := re.fullmatch(r"rais_(\d{4})_(\w+)", archive.stem):
        return LAKE / "rais" / f"year={m[1]}" / f"{m[2]}.parquet", "RAIS", int(m[1])
    m = re.fullmatch(r"caged_(MOV|FOR|EXC)_(\d{4})(\d{2})", archive.stem)
    return LAKE / "caged" / f"year={m[2]}" / f"{m[1]}_{m[2]}{m[3]}.parquet", m[1], None


def main() -> None:
    for archive in sorted(RAW.glob("*.7z")):
        target, kind, year = target_of(archive)
        if not target.exists():
            text = unpack(archive)
            print(archive.name, f"{convert(text, target, kind, year):,} rows", flush=True)
            shutil.rmtree(text.parent)


if __name__ == "__main__":
    main()
