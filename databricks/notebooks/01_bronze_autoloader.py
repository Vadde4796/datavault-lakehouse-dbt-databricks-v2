# Databricks notebook source
# MAGIC %md
# MAGIC ## Bronze ingestion — Auto Loader
# MAGIC Streams each entity's landing files (`/Volumes/my_dv_catalog/bronze/landing/<entity>/`) into a
# MAGIC bronze Delta table, one file per source batch. Runs as a triggered batch (`availableNow`), not
# MAGIC continuous — matches the scheduled-batch ingestion pattern the simulator produces.

# COMMAND ----------

from datetime import datetime, timezone

from pyspark.sql.functions import col, current_timestamp

catalog = "my_dv_catalog"
entities = ["customers", "products", "orders", "order_line_items", "payments"]

landing_root = f"/Volumes/{catalog}/bronze/landing"
checkpoint_root = f"/Volumes/{catalog}/bronze/pipeline_meta/checkpoints"
schema_root = f"/Volumes/{catalog}/bronze/pipeline_meta/schemas"
ingestion_log_table = f"{catalog}.bronze._ingestion_log"

# COMMAND ----------

run_ts = datetime.now(timezone.utc)
log_rows = []

for entity in entities:
    stream = (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "csv")
        .option("cloudFiles.schemaLocation", f"{schema_root}/{entity}")
        .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
        .option("header", "true")
        .load(f"{landing_root}/{entity}")
        .withColumn("_ingested_at", current_timestamp())
        .withColumn("_source_file", col("_metadata.file_path"))
    )

    query = (
        stream.writeStream
        .option("checkpointLocation", f"{checkpoint_root}/{entity}")
        .option("mergeSchema", "true")
        .trigger(availableNow=True)
        .toTable(f"{catalog}.bronze.{entity}")
    )
    query.awaitTermination()

    rows_this_run = sum(p.numInputRows for p in query.recentProgress)
    cumulative_rows = spark.table(f"{catalog}.bronze.{entity}").count()
    log_rows.append((run_ts, entity, rows_this_run, cumulative_rows))
    print(f"{entity}: +{rows_this_run} rows this run, {cumulative_rows} total")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Log this run to the ingestion audit table

# COMMAND ----------

log_df = spark.createDataFrame(
    log_rows, schema="run_ts timestamp, entity string, rows_ingested int, cumulative_rows int"
)
log_df.write.mode("append").saveAsTable(ingestion_log_table)
display(spark.table(ingestion_log_table).orderBy(col("run_ts").desc()))
