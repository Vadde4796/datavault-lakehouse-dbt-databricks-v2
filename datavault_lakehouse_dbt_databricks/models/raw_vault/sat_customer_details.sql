{{ config(materialized='incremental', schema='raw_vault', unique_key='customer_hk') }}

with hashed as (
  select
    {{ dbt_utils.generate_surrogate_key(['customer_id']) }} as customer_hk,
    name,
    email,
    phone,
    city,
    country,
    status,
    ldts,
    record_source
  from {{ ref('stg_customers') }}
),

dedup as (
  select *,
    row_number() over (
      partition by customer_hk
      order by ldts desc
    ) as rn
  from hashed
)

select
  customer_hk,
  name,
  email,
  phone,
  city,
  country,
  status,
  ldts,
  record_source
from dedup
where rn = 1
