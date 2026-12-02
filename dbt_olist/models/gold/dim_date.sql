with dates as (
    select generate_series(
        date '2016-01-01',
        date '2018-12-31',
        interval '1 day'
    )::date as full_date
)

select
    to_char(full_date, 'YYYYMMDD')::integer as date_key,
    full_date,
    extract(year from full_date)::integer as year,
    extract(quarter from full_date)::integer as quarter,
    extract(month from full_date)::integer as month,
    trim(to_char(full_date, 'Month')) as month_name,
    to_char(full_date, 'YYYY-MM') as year_month,
    extract(day from full_date)::integer as day_of_month,
    extract(isodow from full_date)::integer as day_of_week,
    trim(to_char(full_date, 'Day')) as day_name,
    extract(isodow from full_date) in (6, 7) as is_weekend
from dates
