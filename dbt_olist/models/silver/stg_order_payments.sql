with raw as (
    select * from {{ source('bronze', 'order_payments') }}
)

select
    trim(order_id) as order_id,
    payment_sequential::integer as payment_sequential,
    coalesce(nullif(lower(trim(payment_type)), ''), 'not_defined') as payment_type,
    payment_installments::integer as payment_installments,
    payment_value::numeric(12, 2) as payment_value
from raw
where order_id is not null
