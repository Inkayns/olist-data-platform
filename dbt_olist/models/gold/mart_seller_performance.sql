select
    s.seller_id,
    s.seller_city,
    s.seller_state,
    count(distinct fi.order_id) as total_orders,
    count(*) as total_items_sold,
    sum(fi.price)::numeric(14, 2) as total_product_revenue,
    sum(fi.freight_value)::numeric(14, 2) as total_freight,
    round(avg(fo.avg_review_score)::numeric, 2) as avg_review_score,
    round(
        100.0 * count(distinct fi.order_id) filter (where fo.is_late_delivery is true)
        / nullif(count(distinct fi.order_id) filter (where fo.order_status = 'delivered'), 0),
        2
    ) as late_delivery_rate_pct
from {{ ref('fct_order_items') }} fi
inner join {{ ref('dim_sellers') }} s
    on fi.seller_id = s.seller_id
inner join {{ ref('fct_orders') }} fo
    on fi.order_id = fo.order_id
where fo.order_status not in ('canceled', 'unavailable')
group by s.seller_id, s.seller_city, s.seller_state
order by total_product_revenue desc
