select
    d.year_month,
    d.year,
    d.month,
    count(distinct f.order_id) as total_orders,
    count(distinct c.customer_unique_id) as unique_customers,
    sum(f.order_gmv)::numeric(14, 2) as total_gmv,
    round(avg(f.order_gmv)::numeric, 2) as avg_order_value,
    round(avg(f.avg_review_score)::numeric, 2) as avg_review_score,
    round(
        100.0 * count(*) filter (where f.is_late_delivery is true)
        / nullif(count(*) filter (where f.order_status = 'delivered'), 0),
        2
    ) as late_delivery_rate_pct
from {{ ref('fct_orders') }} f
inner join {{ ref('dim_date') }} d
    on f.purchase_date_key = d.date_key
inner join {{ ref('dim_customers') }} c
    on f.customer_id = c.customer_id
where f.order_status not in ('canceled', 'unavailable')
group by d.year_month, d.year, d.month
order by d.year_month
