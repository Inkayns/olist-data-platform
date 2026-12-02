with orders as (
    select * from {{ ref('stg_orders') }}
),

items_agg as (
    select
        order_id,
        count(*) as item_count,
        sum(price) as total_price,
        sum(freight_value) as total_freight,
        sum(total_item_value) as order_gmv
    from {{ ref('stg_order_items') }}
    group by order_id
),

payments_agg as (
    select
        order_id,
        count(*) as payment_count,
        sum(payment_value) as total_payment_value
    from {{ ref('stg_order_payments') }}
    group by order_id
),

reviews_agg as (
    select
        order_id,
        round(avg(review_score)::numeric, 2) as avg_review_score
    from {{ ref('stg_order_reviews') }}
    group by order_id
)

select
    o.order_id,
    o.customer_id,
    to_char(o.purchase_timestamp::date, 'YYYYMMDD')::integer as purchase_date_key,
    o.order_status,
    o.purchase_timestamp,
    o.approved_at,
    o.delivered_carrier_date,
    o.delivered_customer_date,
    o.estimated_delivery_date,
    o.delivery_days,
    o.estimated_days,
    o.is_late_delivery,
    coalesce(i.item_count, 0) as item_count,
    coalesce(i.total_price, 0)::numeric(12, 2) as total_price,
    coalesce(i.total_freight, 0)::numeric(12, 2) as total_freight,
    coalesce(i.order_gmv, 0)::numeric(12, 2) as order_gmv,
    coalesce(p.payment_count, 0) as payment_count,
    coalesce(p.total_payment_value, 0)::numeric(12, 2) as total_payment_value,
    r.avg_review_score
from orders o
left join items_agg i on o.order_id = i.order_id
left join payments_agg p on o.order_id = p.order_id
left join reviews_agg r on o.order_id = r.order_id
