with raw as (
    select * from {{ source('bronze', 'sellers') }}
)

select
    trim(seller_id) as seller_id,
    lpad(trim(seller_zip_code_prefix), 5, '0') as zip_code_prefix,
    lower(trim(seller_city)) as seller_city,
    upper(trim(seller_state)) as seller_state
from raw
where seller_id is not null
