-- Question: do women earn less than men with the same job, state, schooling, age and company size?
-- Each cell has people equal in everything we can see. The result is one row per cell with both groups;
-- the average of the differences, weighted by the number of women, is the gap that these variables do not explain.
with worker as (
    select r.sex, ln(r.pay_december / (r.hours / 44.0)) as log_pay, o.family, r.occupation, r.state, r.schooling, r.age // 5 as age_band, r.size
    from rais r
    join occupation o using (occupation)
    where r.year = 2025 and r.active = 1 and r.pay_december > 0 and r.hours >= 30 and r.contract in (10, 15, 20, 25, 60, 65, 70, 75) and r.schooling between 1 and 11
)
select family, occupation, state, schooling, age_band, size,
    count(*) filter (sex = 2) as women, count(*) filter (sex = 1) as men,
    avg(log_pay) filter (sex = 2) as women_log_pay, avg(log_pay) filter (sex = 1) as men_log_pay
from worker
group by all
having women > 0 and men > 0
order by all;
