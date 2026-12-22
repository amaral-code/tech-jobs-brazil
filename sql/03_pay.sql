-- Question: what does the middle of the market earn, in the prices of the last month?
-- Pay of December without the 13th salary, private or public contracts under the labour law (CLT), 30 hours a week or more.
-- Medians, because a few very high salaries move the average.
with worker as (
    select r.year, s.code as state, o.family, o.name, r.pay_december * p.to_last as pay
    from rais r
    join occupation o using (occupation)
    join state s on s.id = r.state
    join price p on p.month = r.year::integer * 100 + 12
    where r.active = 1 and r.pay_december > 0 and r.hours >= 30 and r.contract in (10, 15, 20, 25, 60, 65, 70, 75)
)
select year, coalesce(state, 'BR') as state, family, coalesce(name, 'all') as name, count(*) as workers,
    quantile_cont(pay, 0.25) as p25, median(pay) as median, quantile_cont(pay, 0.75) as p75
from worker
group by grouping sets ((year, state, family, name), (year, state, family), (year, family, name), (year, family))
having count(*) >= 30
order by year, state, family, name;
