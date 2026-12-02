select
    zip_code_prefix,
    city,
    state,
    avg_latitude as latitude,
    avg_longitude as longitude,
    raw_point_count
from {{ ref('stg_geolocation') }}
