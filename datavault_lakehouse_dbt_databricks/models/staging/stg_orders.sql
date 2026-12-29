{{ config(materialized='view') }}

select
  order_id,
  customer_id,
  order_date,
  status,
  _ingested_at as ldts,
  _source_file as record_source
from {{ source('bronze', 'orders') }}