-- Check: stock of 2020 plus hirings minus dismissals of 2021 to 2025 should be close to the stock of 2025.
-- Only contracts under the labour law: CAGED does not have civil servants.
with stock as (
    select o.family, count(*) filter (r.year = 2020) as jobs_2020, count(*) filter (r.year = 2025) as jobs_2025
    from rais r left join occupation o using (occupation)
    where r.active = 1 and r.contract in (10, 15, 20, 25, 60, 65, 70, 75)
    group by 1
),
flow as (
    select o.family, sum(c.balance) as net
    from caged c left join occupation o using (occupation)
    where c.month between 202101 and 202512
    group by 1
)
select coalesce(s.family, 'other jobs') as family, s.jobs_2020, f.net, s.jobs_2025
from stock s join flow f on f.family is not distinct from s.family
order by 1;
