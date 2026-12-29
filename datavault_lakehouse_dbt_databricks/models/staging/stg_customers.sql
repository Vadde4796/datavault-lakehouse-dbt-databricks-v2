{{ config(materialized='view') }}

select
  customer_id,
  name,
  email,
  phone,
  city,
  country,
  status,
  _ingested_at as ldts,
  _source_file as record_source
from {{ source('bronze', 'customers') }}