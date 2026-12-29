{{ config(materialized='view') }}

select
  payment_id,
  order_id,
  amount,
  method,
  status,
  payment_date,
  _ingested_at as ldts,
  _source_file as record_source
from {{ source('bronze', 'payments') }}
