{{ config(materialized='incremental', schema='raw_vault', unique_key='order_payment_lk') }}

with src as (
  select
    order_id,
    payment_id,
    ldts,
    record_source
  from {{ ref('stg_payments') }}
),

keys as (
  select
    {{ dbt_utils.generate_surrogate_key(['order_id']) }} as order_hk,
    {{ dbt_utils.generate_surrogate_key(['payment_id']) }} as payment_hk,
    ldts,
    record_source
  from src
),

dedup as (
  select *,
    row_number() over (
      partition by order_hk, payment_hk
      order by ldts desc
    ) as rn
  from keys
)

select
  {{ dbt_utils.generate_surrogate_key(['order_hk','payment_hk']) }} as order_payment_lk,
  order_hk,
  payment_hk,
  ldts,
  record_source
from dedup
where rn = 1
