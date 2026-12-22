-- Question: did hiring recover? January to October of each year, and the change against the year before.
with year_total as (
    select extract(year from month) as year, sum(balance) as net
    from tech_jobs.caged
    where extract(month from month) <= 10
    group by year
)
select year, net, net - lag(net) over (order by year) as change
from year_total
order by year;
