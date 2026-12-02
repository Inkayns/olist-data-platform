with ranked as (
    select
        trim(review_id) as review_id,
        trim(order_id) as order_id,
        review_score::integer as review_score,
        nullif(trim(review_comment_title), '') as review_comment_title,
        nullif(trim(review_comment_message), '') as review_comment_message,
        nullif(review_creation_date, '')::timestamp as review_creation_date,
        nullif(review_answer_timestamp, '')::timestamp as review_answer_timestamp,
        row_number() over (
            partition by trim(review_id), trim(order_id)
            order by nullif(review_answer_timestamp, '')::timestamp desc nulls last
        ) as rn
    from {{ source('bronze', 'order_reviews') }}
    where review_id is not null and order_id is not null
)

select
    review_id || '_' || order_id as review_order_key,
    review_id,
    order_id,
    review_score,
    review_comment_title,
    review_comment_message,
    review_creation_date,
    review_answer_timestamp
from ranked
where rn = 1
