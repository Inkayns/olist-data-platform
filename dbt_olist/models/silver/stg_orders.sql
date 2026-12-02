with raw as (
    select * from {{ source('bronze', 'orders') }}
)

select
    trim(order_id) as order_id,
    trim(customer_id) as customer_id,
    lower(trim(order_status)) as order_status,
    nullif(order_purchase_timestamp, '')::timestamp as purchase_timestamp,
    nullif(order_approved_at, '')::timestamp as approved_at,
    nullif(order_delivered_carrier_date, '')::timestamp as delivered_carrier_date,
    nullif(order_delivered_customer_date, '')::timestamp as delivered_customer_date,
    nullif(order_estimated_delivery_date, '')::timestamp as estimated_delivery_date,
    case
        when nullif(order_delivered_customer_date, '') is not null
         and nullif(order_purchase_timestamp, '') is not null
        then round(
            extract(epoch from (order_delivered_customer_date::timestamp - order_purchase_timestamp::timestamp)) / 86400.0,
            2
        )
    end as delivery_days,
    case
        when nullif(order_estimated_delivery_date, '') is not null
         and nullif(order_purchase_timestamp, '') is not null
        then round(
            extract(epoch from (order_estimated_delivery_date::timestamp - order_purchase_timestamp::timestamp)) / 86400.0,
            2
        )
    end as estimated_days,
    case
        when lower(trim(order_status)) = 'delivered'
         and nullif(order_delivered_customer_date, '') is not null
         and nullif(order_estimated_delivery_date, '') is not null
        then order_delivered_customer_date::timestamp > order_estimated_delivery_date::timestamp
    end as is_late_delivery
from raw
where order_id is not null
