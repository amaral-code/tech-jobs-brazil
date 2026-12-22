-- After loading the two files in the dataset tech_jobs: tables organised by the columns used in filters.
-- BigQuery bills the partitions, blocks and columns that a query reads.
create or replace table tech_jobs.rais partition by range_bucket(year, generate_array(2020, 2030, 1)) cluster by family, state as
select * from tech_jobs.rais_tech;

-- No partition by month here, on purpose: the free sandbox deletes date partitions older than 60 days, with no error.
-- The first version lost 83% of the rows this way.
create or replace table tech_jobs.caged cluster by month, family as
select * from tech_jobs.caged_tech;

-- Must be 1,515,871 and 2,793,743.
select (select count(*) from tech_jobs.rais) as rais, (select count(*) from tech_jobs.caged) as caged;
