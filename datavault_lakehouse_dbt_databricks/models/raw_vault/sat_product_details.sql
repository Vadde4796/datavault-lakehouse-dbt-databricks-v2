{{ config(materialized='incremental', schema='raw_vault', unique_key=['product_hk', 'hashdiff']) }}

with src as (
  select
    product_id as product_bk,
    product_name,
    category,
    unit_price,
    status,
    ldts,
    record_source
  from {{ ref('stg_products') }}
),

hashed as (
  select
    {{ dbt_utils.generate_surrogate_key(['product_bk']) }} as product_hk,
    product_name,
    category,
    unit_price,
    status,
    {{ dbt_utils.generate_surrogate_key(['product_name', 'category', 'unit_price', 'status']) }} as hashdiff,
    ldts,
    record_source
  from src
),

dedup as (
  select *,
    row_number() over (
      partition by product_hk, hashdiff
      order by ldts
    ) as rn
  from hashed
),

final as (
  select * from dedup where rn = 1
)

select
  f.product_hk,
  f.product_name,
  f.category,
  f.unit_price,
  f.status,
  f.hashdiff,
  f.ldts,
  f.record_source
from final f
{% if is_incremental() %}
where not exists (
  select 1 from {{ this }} t
  where t.product_hk = f.product_hk
    and t.hashdiff = f.hashdiff
)
{% endif %}
