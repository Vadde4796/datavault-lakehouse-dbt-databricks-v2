{{ config(materialized='incremental', schema='raw_vault', unique_key='order_product_lk') }}

with src as (
  select
    order_id,
    product_id,
    line_number,
    ldts,
    record_source
  from {{ ref('stg_order_line_items') }}
),

keys as (
  select
    {{ dbt_utils.generate_surrogate_key(['order_id']) }} as order_hk,
    {{ dbt_utils.generate_surrogate_key(['product_id']) }} as product_hk,
    line_number,
    ldts,
    record_source
  from src
),

dedup as (
  select *,
    row_number() over (
      partition by order_hk, product_hk, line_number
      order by ldts desc
    ) as rn
  from keys
)

select
  {{ dbt_utils.generate_surrogate_key(['order_hk','product_hk','line_number']) }} as order_product_lk,
  order_hk,
  product_hk,
  line_number,
  ldts,
  record_source
from dedup
where rn = 1
