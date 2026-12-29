{{ config(materialized='incremental', schema='raw_vault', unique_key='customer_hk') }}

with src as (
  select
    customer_id as customer_bk,
    ldts,
    record_source
  from {{ ref('stg_customers') }}
),

dedup as (
  select *,
    row_number() over (
      partition by customer_bk
      order by ldts desc
    ) as rn
  from src
)

select
  {{ dbt_utils.generate_surrogate_key(['customer_bk']) }} as customer_hk,
  customer_bk,
  ldts,
  record_source
from dedup
where rn = 1