select
    c.customer_state,
    count(*) as delivered_orders,
    count(*) filter (where f.is_late_delivery is true) as late_orders,
    round(
        100.0 * count(*) filter (where f.is_late_delivery is true) / nullif(count(*), 0),
        2
    ) as late_rate_pct,
    round(avg(f.delivery_days)::numeric, 2) as avg_delivery_days,
    round(avg(f.estimated_days)::numeric, 2) as avg_estimated_days,
    round(avg(f.avg_review_score)::numeric, 2) as avg_review_score
from {{ ref('fct_orders') }} f
inner join {{ ref('dim_customers') }} c
    on f.customer_id = c.customer_id
where f.order_status = 'delivered'
group by c.customer_state
order by delivered_orders desc
