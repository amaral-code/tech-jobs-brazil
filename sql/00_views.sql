-- Views over the Parquet files. RAIS: one row per employment contract in the year. CAGED: one row per hiring or dismissal.
create or replace view rais as select * from read_parquet('{lake}/rais/*/*.parquet', hive_partitioning = false);
create or replace view caged as select * from read_parquet('{lake}/caged/*/*.parquet', hive_partitioning = false);
create or replace table occupation as select * from read_csv('{root}/sql/occupations.csv', header = true, types = {{'occupation': 'varchar'}});
create or replace table state as select * from read_csv('{root}/sql/states.csv', header = true);
-- prices to bring any month to the last month of the study
create or replace table price as
select month, last_value(level) over (order by month rows between unbounded preceding and unbounded following) / level as to_last
from (select month, exp(sum(ln(1 + ipca / 100)) over (order by month)) as level from read_csv('{root}/data/ipca.csv', header = true) where month <= {last});
