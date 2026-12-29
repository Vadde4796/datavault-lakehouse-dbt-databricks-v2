{{ config(materialized='view') }}

select
  order_id,
  product_id,
  line_number,
  quantity,
  unit_price,
  line_amount,
  _ingested_at as ldts,
  _source_file as record_source
from {{ source('bronze', 'order_line_items') }}
