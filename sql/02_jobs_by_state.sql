-- Question: where are the jobs, and where do they grow faster?
select o.family, s.code as state, count(*) filter (r.year = 2020) as jobs_2020, count(*) filter (r.year = 2025) as jobs_2025
from rais r
join occupation o using (occupation)
join state s on s.id = r.state
where r.active = 1
group by all
order by family, state;
