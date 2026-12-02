select
    r.review_order_key,
    r.review_id,
    r.order_id,
    o.customer_id,
    to_char(o.purchase_timestamp::date, 'YYYYMMDD')::integer as purchase_date_key,
    r.review_score,
    r.review_comment_title,
    r.review_comment_message,
    (r.review_comment_message is not null) as has_comment,
    r.review_creation_date,
    r.review_answer_timestamp
from {{ ref('stg_order_reviews') }} r
inner join {{ ref('stg_orders') }} o
    on r.order_id = o.order_id
