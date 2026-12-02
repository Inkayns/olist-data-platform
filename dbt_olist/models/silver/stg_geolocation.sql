with cleaned as (
    select
        lpad(trim(geolocation_zip_code_prefix), 5, '0') as zip_code_prefix,
        geolocation_lat::double precision as latitude,
        geolocation_lng::double precision as longitude,
        lower(trim(geolocation_city)) as city,
        upper(trim(geolocation_state)) as state
    from {{ source('bronze', 'geolocation') }}
    where geolocation_zip_code_prefix is not null
)

select
    zip_code_prefix,
    round(avg(latitude)::numeric, 6) as avg_latitude,
    round(avg(longitude)::numeric, 6) as avg_longitude,
    min(city) as city,
    min(state) as state,
    count(*) as raw_point_count
from cleaned
group by zip_code_prefix
