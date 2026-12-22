-- Question: how much more does a degree pay inside the same occupation, state, sex, age and company size?
with worker as (
    select case when r.schooling in (7, 8) then 'secondary' when r.schooling = 9 then 'degree' when r.schooling in (10, 11) then 'postgraduate' end as level,
        ln(r.pay_december / (r.hours / 44.0)) as log_pay, o.family, r.occupation, r.state, r.sex, r.age // 5 as age_band, r.size
    from rais r
    join occupation o using (occupation)
    where r.year = 2025 and r.active = 1 and r.pay_december > 0 and r.hours >= 30 and r.contract in (10, 15, 20, 25, 60, 65, 70, 75) and r.schooling between 7 and 11
)
select family, occupation, state, sex, age_band, size,
    count(*) filter (level = 'secondary') as secondary, count(*) filter (level = 'degree') as degree, count(*) filter (level = 'postgraduate') as postgraduate,
    avg(log_pay) filter (level = 'secondary') as secondary_log_pay, avg(log_pay) filter (level = 'degree') as degree_log_pay, avg(log_pay) filter (level = 'postgraduate') as postgraduate_log_pay
from worker
group by all
having degree > 0 and (secondary > 0 or postgraduate > 0)
order by all;
