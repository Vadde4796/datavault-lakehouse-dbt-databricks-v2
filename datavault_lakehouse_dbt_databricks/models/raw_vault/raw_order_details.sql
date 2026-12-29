{{ config(materialized='incremental', schema='raw_vault', unique_key='order_hk') }}

with hashed as (
  select
    {{ dbt_utils.generate_surrogate_key(['order_id']) }} as order_hk,
    order_date,
    status,
    ldts,
    record_source
  from {{ ref('stg_orders') }}
),

dedup as (
  select *,
    row_number() over (
      partition by order_hk
      order by ldts desc
    ) as rn
  from hashed
)

select
  order_hk,
  order_date,
  status,
  ldts,
  record_source
from dedup
where rn = 1
