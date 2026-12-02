select
    p.order_id || '_' || p.payment_sequential as payment_key,
    p.order_id,
    o.customer_id,
    to_char(o.purchase_timestamp::date, 'YYYYMMDD')::integer as purchase_date_key,
    p.payment_sequential,
    p.payment_type,
    p.payment_installments,
    p.payment_value
from {{ ref('stg_order_payments') }} p
inner join {{ ref('stg_orders') }} o
    on p.order_id = o.order_id
