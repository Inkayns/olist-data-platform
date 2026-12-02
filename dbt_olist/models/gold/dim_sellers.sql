select
    s.seller_id,
    s.zip_code_prefix,
    s.seller_city,
    s.seller_state,
    g.avg_latitude as latitude,
    g.avg_longitude as longitude
from {{ ref('stg_sellers') }} s
left join {{ ref('stg_geolocation') }} g
    on s.zip_code_prefix = g.zip_code_prefix
