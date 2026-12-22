# Decisions and limits

## Sources

- **Official files, not a copy in the cloud.** The same data exists in BigQuery (Base dos Dados), but it needs an account. The original files are open and have 2025 complete.
- **Parquet with 16 of the 60 columns**, divided by year and sorted by occupation. The queries filter 29 occupations, so the engine skips most blocks.
- **RAIS counts people, CAGED counts movements.** The number of jobs and the pay of who is employed come from RAIS. The recent trend and the pay offered come from CAGED.
- **The two agree.** Jobs under the labour law in 2020, plus hirings minus dismissals until 2025, give 45.8 million. RAIS found 46.8 million, a difference of 2%.

## CAGED

- Each month has three files: sent on time, sent late and excluded. An exclusion enters with the opposite sign. Without this, the totals are wrong.
- Years are compared from January to October, because December always has many dismissals.
- The study uses the column `salário`. The other one, `valorsaláriofixo`, is empty until the middle of 2021.

## Pay

- December, without the 13th salary, contracts under the labour law with 30 hours a week or more.
- Medians, in prices of October 2026 (IPCA).
- Groups with less than 30 people are not shown.

## Technology

- 29 codes of the official classification of occupations (CBO), in five areas, listed in `sql/occupations.csv`.
- The code 211220 (data scientist) exists since 2023. Part of the growth of data is a new name for people who were already employed, which is why the study separates hiring from the rest.

## Like for like

- Cells with the same occupation, state, schooling, five-year age band and company size. Only cells with both groups count. Differences in the logarithm of the pay per hour, weighted by the number of women (or of people in the other state).
- The interval for sex and schooling draws groups of occupation and state again; the one for states draws cells. The records are the whole population, so the interval shows how much the result depends on a few groups.
- The saving of the example uses the median of São Paulo, the difference for the same profile and 13.33 salaries a year. Payroll charges, office and hiring costs are not included.

## Cost in BigQuery

Billing is by bytes of the columns read, before compression: 8 bytes for each number, 2 plus the length for each text. Partition by year. US$ 6.25 per TiB, with the first TiB of the month free. `select *` assumes the 60 and 28 original columns with 8 bytes each. A real table may have other types, so take it as an order of magnitude.

The free sandbox keeps 10 GB, so only the 29 technology occupations were loaded: 1,515,871 rows of RAIS and 2,793,743 of CAGED. The rule above gives 44.7 MB for the query of CAGED (two columns of 8 bytes), and BigQuery reported 44.7 MB. The measured use of each query is in `results/bigquery.csv`. Medians come from `approx_quantiles` and differ from the exact ones by less than 0.1%. Tables of the sandbox expire after 60 days; `bigquery/` has what is needed to create them again.
