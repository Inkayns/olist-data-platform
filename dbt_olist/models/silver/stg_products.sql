with products as (
    select * from {{ source('bronze', 'products') }}
),

translation as (
    select
        lower(trim(product_category_name)) as category_pt,
        lower(trim(product_category_name_english)) as category_en
    from {{ source('bronze', 'product_category_translation') }}
)

select
    trim(p.product_id) as product_id,
    coalesce(nullif(lower(trim(p.product_category_name)), ''), 'uncategorized') as category_name_pt,
    coalesce(
        t.category_en,
        case lower(trim(p.product_category_name))
            when 'pc_gamer' then 'pc_gamer'
            when 'portateis_cozinha_e_preparadores_de_alimentos' then 'kitchen_portable_appliances'
            else null
        end,
        'uncategorized'
    ) as category_name_en,
    nullif(p.product_name_lenght, '')::integer as product_name_length,
    nullif(p.product_description_lenght, '')::integer as product_description_length,
    nullif(p.product_photos_qty, '')::integer as product_photos_qty,
    nullif(p.product_weight_g, '')::numeric(10, 2) as product_weight_g,
    nullif(p.product_length_cm, '')::numeric(10, 2) as product_length_cm,
    nullif(p.product_height_cm, '')::numeric(10, 2) as product_height_cm,
    nullif(p.product_width_cm, '')::numeric(10, 2) as product_width_cm
from products p
left join translation t
    on lower(trim(p.product_category_name)) = t.category_pt
where p.product_id is not null
