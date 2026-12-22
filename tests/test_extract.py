"""Layout and conversion of the official files, with small files written here."""

import duckdb
import pytest

from extract import lake
from extract.download import files, months

RAIS_2020 = [
    "Vínculo Ativo 31/12",
    "CBO Ocupação 2002",
    "CNAE 2.0 Subclasse",
    "Escolaridade após 2005",
    "Qtd Hora Contr",
    "Idade",
    "Município",
    "Raça Cor",
    "Vl Remun Dezembro Nom",
    "Vl Remun Média Nom",
    "Sexo Trabalhador",
    "Tamanho Estabelecimento",
    "Tempo Emprego",
    "Tipo Vínculo",
]
CAGED = [
    "competênciamov",
    "região",
    "uf",
    "município",
    "seção",
    "subclasse",
    "saldomovimentação",
    "cbo2002ocupação",
    "categoria",
    "graudeinstrução",
    "idade",
    "horascontratuais",
    "raçacor",
    "sexo",
    "tipomovimentação",
    "indtrabintermitente",
    "salário",
    "valorsaláriofixo",
]


def write(path, header, rows, encoding, sep=";"):
    path.write_bytes("\n".join([sep.join(header), *(sep.join(r) for r in rows)]).encode(encoding) + b"\n")
    return path


def read(path):
    return duckdb.sql(f"select * from read_parquet('{path.as_posix()}')").df()


def test_rais_text_becomes_typed_columns(tmp_path):
    text = write(
        tmp_path / "r.txt",
        RAIS_2020,
        [
            ["1", "212405", "6201501", "09", "44", "31", "355030", "02", "0000009500,50", "0000009000,00", "02", "05", "12,5", "10"],
            ["0", "317210", "0111301", "07", "40", "22", "261160", "08", "0,00", "1500,00", "01", "03", "3,0", "10"],
        ],
        "latin-1",
    )
    out = tmp_path / "r.parquet"
    assert lake.convert(text, out, "RAIS", 2020) == 2
    df = read(out).set_index("occupation")
    assert df.pay_december["212405"] == pytest.approx(9500.5) and df.state["212405"] == 35 and df.sex["212405"] == 2
    assert df.industry["317210"] == "0111301" and (df.year == 2020).all() and df.active.tolist() == [1, 0]


@pytest.mark.parametrize(("kind", "balance", "weight"), [("MOV", 1, 1), ("FOR", 1, 1), ("EXC", -1, -1)])
def test_exclusion_enters_with_the_opposite_sign(tmp_path, kind, balance, weight):
    row = ["202609", "3", "35", "355030", "J", "6201501", "1", "212405", "101", "9", "31", "44", "1", "3", "20", "0", "8000,00", ""]
    out = tmp_path / "c.parquet"
    lake.convert(write(tmp_path / "c.txt", CAGED, [row], "utf-8"), out, kind)
    r = read(out).iloc[0]
    assert (r.balance, r.weight, r.month, r.pay) == (balance, weight, 202609, 8000)


def test_missing_column_stops():
    with pytest.raises(lake.LayoutError, match="occupation"):
        lake.match([h for h in RAIS_2020 if "CBO" not in h], lake.RAIS)


def test_list_of_files_is_complete():
    names = files()
    assert len(months(202101, 202610)) == 70 and len(names) == 12 + 210
    assert all(lake.target_of(lake.RAW / n) for n in names)
