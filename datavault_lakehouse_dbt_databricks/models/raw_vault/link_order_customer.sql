{{ config(materialized='incremental', schema='raw_vault', unique_key='order_customer_lk') }}

with src as (
  select
    order_id,
    customer_id,
    ldts,
    record_source
  from {{ ref('stg_orders') }}
),

keys as (
  select
    {{ dbt_utils.generate_surrogate_key(['order_id']) }} as order_hk,
    {{ dbt_utils.generate_surrogate_key(['customer_id']) }} as customer_hk,
    ldts,
    record_source
  from src
),

dedup as (
  select *,
    row_number() over (
      partition by order_hk, customer_hk
      order by ldts desc
    ) as rn
  from keys
)

select
  {{ dbt_utils.generate_surrogate_key(['order_hk','customer_hk']) }} as order_customer_lk,
  order_hk,
  customer_hk,
  ldts,
  record_source
from dedup
where rn = 1
