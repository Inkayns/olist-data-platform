with raw as (
    select * from {{ source('bronze', 'order_items') }}
)

select
    trim(order_id) as order_id,
    order_item_id::integer as order_item_id,
    trim(product_id) as product_id,
    trim(seller_id) as seller_id,
    nullif(shipping_limit_date, '')::timestamp as shipping_limit_date,
    price::numeric(12, 2) as price,
    freight_value::numeric(12, 2) as freight_value,
    (price::numeric(12, 2) + freight_value::numeric(12, 2)) as total_item_value
from raw
where order_id is not null
