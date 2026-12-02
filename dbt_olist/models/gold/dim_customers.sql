with customers as (
    select * from {{ ref('stg_customers') }}
),

geo as (
    select * from {{ ref('stg_geolocation') }}
),

order_counts as (
    select
        c.customer_unique_id,
        count(o.order_id) as lifetime_order_count
    from customers c
    left join {{ ref('stg_orders') }} o
        on c.customer_id = o.customer_id
    group by c.customer_unique_id
)

select
    c.customer_id,
    c.customer_unique_id,
    c.zip_code_prefix,
    c.customer_city,
    c.customer_state,
    g.avg_latitude as latitude,
    g.avg_longitude as longitude,
    oc.lifetime_order_count,
    (oc.lifetime_order_count > 1) as is_repeat_customer
from customers c
left join geo g
    on c.zip_code_prefix = g.zip_code_prefix
left join order_counts oc
    on c.customer_unique_id = oc.customer_unique_id
