-- Question: how much does the same profile cost in another state?
-- Cells of occupation, schooling, age and company size; Python compares each state with São Paulo inside the cell.
with worker as (
    select s.code as state, ln(r.pay_december / (r.hours / 44.0)) as log_pay, o.family, r.occupation, r.schooling, r.age // 5 as age_band, r.size
    from rais r
    join occupation o using (occupation)
    join state s on s.id = r.state
    where r.year = 2025 and r.active = 1 and r.pay_december > 0 and r.hours >= 30 and r.contract in (10, 15, 20, 25, 60, 65, 70, 75) and r.schooling between 1 and 11
)
select family, occupation, schooling, age_band, size, state, count(*) as workers, avg(log_pay) as log_pay
from worker
group by all
order by all;
