{{ config(materialized='incremental', schema='raw_vault', unique_key=['order_product_lk', 'hashdiff']) }}

with src as (
  select
    order_id,
    product_id,
    line_number,
    quantity,
    unit_price,
    line_amount,
    ldts,
    record_source
  from {{ ref('stg_order_line_items') }}
),

hashed as (
  select
    {{ dbt_utils.generate_surrogate_key(['order_id', 'product_id', 'line_number']) }} as order_product_lk,
    quantity,
    unit_price,
    line_amount,
    {{ dbt_utils.generate_surrogate_key(['quantity', 'unit_price', 'line_amount']) }} as hashdiff,
    ldts,
    record_source
  from src
),

dedup as (
  select *,
    row_number() over (
      partition by order_product_lk, hashdiff
      order by ldts
    ) as rn
  from hashed
),

final as (
  select * from dedup where rn = 1
)

select
  f.order_product_lk,
  f.quantity,
  f.unit_price,
  f.line_amount,
  f.hashdiff,
  f.ldts,
  f.record_source
from final f
{% if is_incremental() %}
where not exists (
  select 1 from {{ this }} t
  where t.order_product_lk = f.order_product_lk
    and t.hashdiff = f.hashdiff
)
{% endif %}
