# Technology jobs in Brazil: where to hire and what to pay

**In which state should a technology company open its next jobs, and what salary should it offer?** The metric that moves is the cost of the team against the market.

[**Open the dashboard**](https://amaral-code.github.io/tech-jobs-brazil/) · [Decisions and limits](docs/decisions.md) · [Resumo em português](#resumo-em-português)

[![CI](https://github.com/amaral-code/tech-jobs-brazil/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/tech-jobs-brazil/actions/workflows/ci.yml)

![Dashboard: hiring, pay by state and the same profile in each state](docs/images/dashboard.png)

## Executive summary

From 434 million official records: every formal contract of 2020 and 2025 (RAIS), and every hiring and dismissal from January 2021 to October 2026 (Novo CAGED). Pay in prices of October 2026.

1. **The market grew, and then almost stopped.** There were 879 thousand formal technology jobs in December 2025, 38% more than in 2020 (all jobs: 31%). But January to October 2026 added only 3.8 thousand, against 71 thousand in the same months of 2021.
2. **Data is small and grew fast: 145% in five years, to 22 thousand people.** Only 55% of that came from hiring. The rest is mostly people whose occupation changed in the records, partly because the code for data scientist was created in 2023. The median in São Paulo is R$ 11,503, 6% above 2020 after inflation (Brazil: R$ 10,359; data scientist in São Paulo: R$ 12,697).
3. **Women earn 10% less than men with the same profile** (95% interval: 9 to 11): same occupation, state, schooling, age and company size. With the same care, a degree is worth 24% more than secondary school.

**Recommendation:** open the next development jobs in Pernambuco. A developer with the same profile earns 22% less there than in São Paulo (interval: 18 to 25), and the state already has more than 10 thousand of them. For a team of 50 this is about R$ 1.5 million a year in salaries, before payroll charges. In Santa Catarina and Rio Grande do Sul there is no proven saving. Before making an offer, check it against the pay of men and women in the same job.

## The SQL

Nine commented files in [`sql/`](sql), one question each.

| File | Question |
|---|---|
| [`01_jobs`](sql/01_jobs.sql), [`02_jobs_by_state`](sql/02_jobs_by_state.sql) | How many jobs, and where? |
| [`03_pay`](sql/03_pay.sql), [`04_hiring_pay`](sql/04_hiring_pay.sql) | What does the market earn, and what are companies offering? |
| [`05_flow`](sql/05_flow.sql) | Did hiring recover? |
| [`06_like_for_like`](sql/06_like_for_like.sql), [`07_schooling`](sql/07_schooling.sql) | What do sex and schooling change, with the rest equal? |
| [`08_check`](sql/08_check.sql) | Do the two sources agree? |
| [`09_same_profile_by_state`](sql/09_same_profile_by_state.sql) | What does the same profile cost in another state? |

**Cost.** The queries run on DuckDB, on this computer, in about 10 seconds. I also estimated what they would cost in BigQuery, which charges for the columns and partitions read: 79 GB and US$ 0.45 for the nine, against 715 GB and US$ 4.07 with `select *`. This is a calculation from column types and row counts ([`query_cost.csv`](results/query_cost.csv)); that part was not run in BigQuery.

**In BigQuery.** The technology part (4.3 million rows) does run there, in the free sandbox: [`bigquery/`](bigquery). Three queries gave the same answers as DuckDB and read 212 MB. One lesson: the sandbox deletes date partitions older than 60 days, with no error. My first table lost 83% of its rows, and only a row count showed it. The table is now clustered by month, without partitions.

## How it works

```
Ministry of Labour (222 files, 7z) → text → Parquet by year, 16 columns, sorted by occupation → 9 SQL files → results → dashboard
```

## Run it

Python 3.13 and `bsdtar` (already in Windows; `libarchive-tools` on Ubuntu), no login. The first run downloads about 9 GB and takes hours; after that, seconds.

```
pip install -r requirements.txt
python run.py
python -m bigquery.export      # optional: the two files to load in BigQuery
pytest          # the same SQL on a small lake with known answers, no download
```

## Limits

- **Only formal employees.** Freelancers and people hired as companies (PJ), common in technology, are not here.
- **There is no code for "data analyst" or "data engineer".** Many of them are registered as systems analysts, in development. The 22 thousand in data are a lower limit.
- **The state is where the company registers the job.** Remote workers may live elsewhere.
- **Like for like is not a cause.** Seniority and performance are not in the records, and may explain part of the differences between groups and states.
- The newest months still receive late files, so the 2026 total may change.

## Data

[RAIS and Novo CAGED microdata](https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/estatisticas-trabalho/microdados-rais-e-caged), Ministry of Labour, and [IPCA](https://www3.bcb.gov.br/sgspub/) (series 433). Extracted on 2026-12-22. Columns: [data dictionary](docs/data-dictionary.md).

## Resumo em português

**Pergunta:** em que estado uma empresa de tecnologia deve abrir as próximas vagas, e que salário oferecer?

- O Brasil tinha 879 mil empregos formais em tecnologia no fim de 2025, 38% a mais que em 2020. Mas de janeiro a outubro de 2026 foram criadas só 3,8 mil vagas, contra 71 mil nos mesmos meses de 2021.
- A área de dados cresceu 145% em cinco anos, para 22 mil pessoas. A mediana em São Paulo é R$ 11.503.
- Mulheres ganham 10% menos que homens com o mesmo cargo, estado, escolaridade, idade e tamanho de empresa.

**Recomendação:** abrir as próximas vagas de desenvolvimento em Pernambuco, onde o mesmo perfil ganha 22% menos que em São Paulo. Para um time de 50 pessoas, são cerca de R$ 1,5 milhão por ano em salários, sem contar encargos.

São 434 milhões de registros oficiais, consultados em SQL com DuckDB. A parte de tecnologia (4,3 milhões de linhas) também rodou no BigQuery, com as mesmas respostas; o custo da base inteira é uma estimativa.
