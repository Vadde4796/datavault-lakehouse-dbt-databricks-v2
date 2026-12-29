{{ config(materialized='incremental', schema='raw_vault', unique_key='order_hk') }}

with src as (
  select
    order_id as order_bk,
    ldts,
    record_source
  from {{ ref('stg_orders') }}
),

dedup as (
  select *,
    row_number() over (
      partition by order_bk
      order by ldts desc
    ) as rn
  from src
)

select
  {{ dbt_utils.generate_surrogate_key(['order_bk']) }} as order_hk,
  order_bk,
  ldts,
  record_source
from dedup
where rn = 1