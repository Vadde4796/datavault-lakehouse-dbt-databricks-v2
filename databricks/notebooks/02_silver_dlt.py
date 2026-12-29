# Databricks notebook source
# MAGIC %md
# MAGIC ## Silver — Delta Live Tables
# MAGIC Bronze -> silver with data-quality expectations and CDC handling via `apply_changes`.
# MAGIC `customers` is tracked as SCD Type 2 (full history); `products`, `orders`, and `payments`
# MAGIC are SCD Type 1 (latest state only); `order_line_items` are immutable events, so they're a
# MAGIC plain streaming pass-through with no CDC merge.

# COMMAND ----------

import dlt
from pyspark.sql.functions import col

CATALOG = "my_dv_catalog"

# COMMAND ----------

# MAGIC %md
# MAGIC ### customers — SCD Type 2

# COMMAND ----------

@dlt.table(name="customers_bronze_clean", temporary=True)
@dlt.expect_or_drop("valid_customer_id", "customer_id IS NOT NULL")
@dlt.expect("has_email", "email IS NOT NULL")
def customers_bronze_clean():
    return spark.readStream.table(f"{CATALOG}.bronze.customers").select(
        "customer_id", "name", "email", "phone", "city", "country", "status",
        col("updated_at").cast("timestamp").alias("updated_at"),
    )


dlt.create_streaming_table("customers")

dlt.apply_changes(
    target="customers",
    source="customers_bronze_clean",
    keys=["customer_id"],
    sequence_by=col("updated_at"),
    stored_as_scd_type=2,
)

# COMMAND ----------

# MAGIC %md
# MAGIC ### products — SCD Type 1

# COMMAND ----------

@dlt.table(name="products_bronze_clean", temporary=True)
@dlt.expect_or_drop("valid_product_id", "product_id IS NOT NULL")
@dlt.expect("positive_price", "unit_price > 0")
def products_bronze_clean():
    return spark.readStream.table(f"{CATALOG}.bronze.products").select(
        "product_id", "product_name", "category", "unit_price", "status",
        col("updated_at").cast("timestamp").alias("updated_at"),
    )


dlt.create_streaming_table("products")

dlt.apply_changes(
    target="products",
    source="products_bronze_clean",
    keys=["product_id"],
    sequence_by=col("updated_at"),
    stored_as_scd_type=1,
)

# COMMAND ----------

# MAGIC %md
# MAGIC ### orders — SCD Type 1

# COMMAND ----------

@dlt.table(name="orders_bronze_clean", temporary=True)
@dlt.expect_or_drop("valid_order_id", "order_id IS NOT NULL")
@dlt.expect_or_drop("valid_customer_ref", "customer_id IS NOT NULL")
@dlt.expect("valid_status", "status IN ('pending', 'shipped', 'delivered', 'cancelled')")
def orders_bronze_clean():
    return spark.readStream.table(f"{CATALOG}.bronze.orders").select(
        "order_id", "customer_id", "order_date", "status",
        col("updated_at").cast("timestamp").alias("updated_at"),
    )


dlt.create_streaming_table("orders")

dlt.apply_changes(
    target="orders",
    source="orders_bronze_clean",
    keys=["order_id"],
    sequence_by=col("updated_at"),
    stored_as_scd_type=1,
)

# COMMAND ----------

# MAGIC %md
# MAGIC ### payments — SCD Type 1

# COMMAND ----------

@dlt.table(name="payments_bronze_clean", temporary=True)
@dlt.expect_or_drop("valid_payment_id", "payment_id IS NOT NULL")
@dlt.expect_or_drop("valid_order_ref", "order_id IS NOT NULL")
@dlt.expect("non_negative_amount", "amount >= 0")
def payments_bronze_clean():
    return spark.readStream.table(f"{CATALOG}.bronze.payments").select(
        "payment_id", "order_id", "amount", "method", "status", "payment_date",
        col("updated_at").cast("timestamp").alias("updated_at"),
    )


dlt.create_streaming_table("payments")

dlt.apply_changes(
    target="payments",
    source="payments_bronze_clean",
    keys=["payment_id"],
    sequence_by=col("updated_at"),
    stored_as_scd_type=1,
)

# COMMAND ----------

# MAGIC %md
# MAGIC ### order_line_items — immutable events, no CDC

# COMMAND ----------

@dlt.table(
    name="order_line_items",
    comment="Line items are immutable transactional events - streamed straight through with quality checks, no CDC merge needed.",
)
@dlt.expect_or_drop("valid_order_ref", "order_id IS NOT NULL")
@dlt.expect_or_drop("valid_product_ref", "product_id IS NOT NULL")
@dlt.expect("positive_quantity", "quantity > 0")
def order_line_items():
    return spark.readStream.table(f"{CATALOG}.bronze.order_line_items").select(
        "order_id", "product_id", "line_number", "quantity", "unit_price", "line_amount",
        col("updated_at").cast("timestamp").alias("updated_at"),
    )
