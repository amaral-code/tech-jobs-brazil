-- Question: how much does the same developer cost in another state?
-- People are compared with São Paulo inside the same occupation, schooling, age and company size.
with cell as (
    select state, occupation, schooling, div(age, 5) as age_band, size, count(*) as workers, avg(ln(pay / (hours / 44))) as log_pay
    from tech_jobs.rais
    where year = 2025 and family = 'development' and pay > 0 and hours >= 30 and contract in (10, 15, 20, 25, 60, 65, 70, 75) and schooling between 1 and 11
    group by all
)
select c.state, sum(c.workers) as workers, round(100 * (exp(sum(c.workers * (c.log_pay - sp.log_pay)) / sum(c.workers)) - 1), 1) as against_sao_paulo
from cell c
join cell sp using (occupation, schooling, age_band, size)
where sp.state = 'SP' and c.state != 'SP'
group by c.state
having workers >= 1000
order by against_sao_paulo;
