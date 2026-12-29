{{ config(materialized='incremental', schema='raw_vault', unique_key='product_hk') }}

with src as (
  select
    product_id as product_bk,
    ldts,
    record_source
  from {{ ref('stg_products') }}
),

dedup as (
  select *,
    row_number() over (
      partition by product_bk
      order by ldts desc
    ) as rn
  from src
)

select
  {{ dbt_utils.generate_surrogate_key(['product_bk']) }} as product_hk,
  product_bk,
  ldts,
  record_source
from dedup
where rn = 1
