-- Question: what are companies offering now? Salary in the contract of who was hired in each quarter, full time.
-- An exclusion (weight -1) cancels a hiring sent before, so medians use only the months' own files.
select (c.month // 100) as year, ((c.month % 100) + 2) // 3 as quarter, o.family, coalesce(s.code, 'BR') as state,
    count(*) as hired, median(c.pay * p.to_last) as median
from caged c
join occupation o using (occupation)
join state s on s.id = c.state
join price p on p.month = c.month
where c.balance = 1 and c.weight = 1 and c.hours >= 30 and c.pay between 1000 and 200000 and c.intermittent = 0 and c.month >= 202101
group by grouping sets ((1, 2, 3, s.code), (1, 2, 3))
having count(*) >= 30
order by all;
