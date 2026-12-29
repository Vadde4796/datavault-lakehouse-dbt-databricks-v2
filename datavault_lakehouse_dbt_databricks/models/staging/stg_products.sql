{{ config(materialized='view') }}

select
  product_id,
  product_name,
  category,
  unit_price,
  status,
  _ingested_at as ldts,
  _source_file as record_source
from {{ source('bronze', 'products') }}
