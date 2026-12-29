{{ config(materialized='incremental', schema='raw_vault', unique_key=['payment_hk', 'hashdiff']) }}

with src as (
  select
    payment_id as payment_bk,
    amount,
    method,
    status,
    payment_date,
    ldts,
    record_source
  from {{ ref('stg_payments') }}
),

hashed as (
  select
    {{ dbt_utils.generate_surrogate_key(['payment_bk']) }} as payment_hk,
    amount,
    method,
    status,
    payment_date,
    {{ dbt_utils.generate_surrogate_key(['amount', 'method', 'status', 'payment_date']) }} as hashdiff,
    ldts,
    record_source
  from src
),

dedup as (
  select *,
    row_number() over (
      partition by payment_hk, hashdiff
      order by ldts
    ) as rn
  from hashed
),

final as (
  select * from dedup where rn = 1
)

select
  f.payment_hk,
  f.amount,
  f.method,
  f.status,
  f.payment_date,
  f.hashdiff,
  f.ldts,
  f.record_source
from final f
{% if is_incremental() %}
where not exists (
  select 1 from {{ this }} t
  where t.payment_hk = f.payment_hk
    and t.hashdiff = f.hashdiff
)
{% endif %}
