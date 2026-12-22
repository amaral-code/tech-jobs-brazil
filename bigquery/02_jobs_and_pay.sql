-- Question: how many jobs, and what does the middle of the market earn, by family?
-- approx_quantiles is the median made for large tables; it can differ a little from the exact one.
select year, family, count(*) as jobs,
    approx_quantiles(if(pay > 0 and hours >= 30 and contract in (10, 15, 20, 25, 60, 65, 70, 75), pay, null), 1000 ignore nulls)[offset(500)] as median_pay
from tech_jobs.rais
group by year, family
order by year, family;
