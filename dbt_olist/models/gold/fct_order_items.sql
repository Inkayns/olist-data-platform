select
    i.order_id || '_' || i.order_item_id as order_item_key,
    i.order_id,
    i.order_item_id,
    o.customer_id,
    i.product_id,
    i.seller_id,
    to_char(o.purchase_timestamp::date, 'YYYYMMDD')::integer as purchase_date_key,
    o.order_status,
    i.shipping_limit_date,
    i.price,
    i.freight_value,
    i.total_item_value
from {{ ref('stg_order_items') }} i
inner join {{ ref('stg_orders') }} o
    on i.order_id = o.order_id
