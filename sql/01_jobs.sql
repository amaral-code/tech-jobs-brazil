-- Question: how many formal jobs in technology exist, and how much did they grow in five years?
-- RAIS counts who was employed on 31 December. The total of the economy is the reference.
select coalesce(o.family, 'all jobs') as family, r.year, count(*) as jobs
from rais r
left join occupation o using (occupation)
where r.active = 1
group by grouping sets ((o.family, r.year), (r.year))
having o.family is not null or grouping(o.family) = 1
order by family, year;
