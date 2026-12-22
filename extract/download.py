"""Downloads the official files: RAIS (every formal contract of a year) and Novo CAGED (every hiring and dismissal).

python -m extract.download        about 9 GB, resumes where it stopped
"""

import csv
import shutil
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import requests

from extract.lake import RAW, ROOT

FTP = "ftp://ftp.mtps.gov.br/pdet/microdados"
REGIONS = ("CENTRO_OESTE", "MG_ES_RJ", "NORDESTE", "NORTE", "SP", "SUL")
YEARS, FIRST, LAST = (2020, 2025), 202101, 202610
IPCA = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json&dataInicial=01/12/2019&dataFinal=30/11/2026"


def months(first: int, last: int) -> list[int]:
    return [y * 100 + m for y in range(first // 100, last // 100 + 1) for m in range(1, 13) if first <= y * 100 + m <= last]


def files() -> dict[str, str]:
    """Name on this computer -> address."""
    out = {f"rais_{y}_{r}.7z": f"{FTP}/RAIS/{y}/RAIS_VINC_PUB_{r}.7z" for y in YEARS for r in REGIONS}
    for m in months(FIRST, LAST):
        for kind in ("MOV", "FOR", "EXC"):  # sent on time, sent late, excluded
            out[f"caged_{kind}_{m}.7z"] = f"{FTP}/NOVO%20CAGED/{m // 100}/{m}/CAGED{kind}{m}.7z"
    return out


def get(name: str, url: str, tries: int = 4) -> None:
    target = RAW / name
    if target.exists():
        return
    part = target.with_suffix(".part")
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as source, part.open("wb") as f:
                shutil.copyfileobj(source, f, 1 << 20)
            break
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(10 * 2**attempt)
    with part.open("rb") as f:
        if f.read(6) != b"7z\xbc\xaf\x27\x1c":
            raise ValueError(f"{name}: not a 7z file")
    part.replace(target)


def ipca() -> None:
    answer = requests.get(IPCA, timeout=60)
    answer.raise_for_status()
    with (ROOT / "data" / "ipca.csv").open("w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["month", "ipca"])
        out.writerows([r["data"][6:] + r["data"][3:5], r["valor"]] for r in answer.json())


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    if not (ROOT / "data" / "ipca.csv").exists():
        ipca()
    with ThreadPoolExecutor(3) as pool:  # a public server: few connections at a time
        list(pool.map(lambda item: get(*item), files().items()))


if __name__ == "__main__":
    main()
