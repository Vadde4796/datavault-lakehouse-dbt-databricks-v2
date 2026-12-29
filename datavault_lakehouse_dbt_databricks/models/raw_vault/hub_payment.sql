{{ config(materialized='incremental', schema='raw_vault', unique_key='payment_hk') }}

with src as (
  select
    payment_id as payment_bk,
    ldts,
    record_source
  from {{ ref('stg_payments') }}
),

dedup as (
  select *,
    row_number() over (
      partition by payment_bk
      order by ldts desc
    ) as rn
  from src
)

select
  {{ dbt_utils.generate_surrogate_key(['payment_bk']) }} as payment_hk,
  payment_bk,
  ldts,
  record_source
from dedup
where rn = 1
