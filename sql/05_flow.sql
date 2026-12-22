-- Question: did hiring recover? Hirings minus dismissals by month, already with late files and exclusions.
select c.month, o.family, sum(c.weight) filter (c.balance * c.weight > 0) as hired, sum(c.weight) filter (c.balance * c.weight < 0) as left_job, sum(c.balance) as net
from caged c
join occupation o using (occupation)
where c.month >= 202101
group by all
order by all;
