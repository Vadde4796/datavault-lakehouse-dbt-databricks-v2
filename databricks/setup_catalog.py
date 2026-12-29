from pathlib import Path

import yaml
from databricks import sql

profiles = yaml.safe_load((Path.home() / ".dbt" / "profiles.yml").read_text())
out = profiles["datavault_lakehouse_dbt_databricks"]["outputs"]["dev"]
catalog = out["catalog"]

STATEMENTS = [
    f"CREATE SCHEMA IF NOT EXISTS {catalog}.bronze",
    f"CREATE SCHEMA IF NOT EXISTS {catalog}.silver",
    f"CREATE VOLUME IF NOT EXISTS {catalog}.bronze.landing",
    f"CREATE VOLUME IF NOT EXISTS {catalog}.bronze.pipeline_meta",
]

with sql.connect(server_hostname=out["host"], http_path=out["http_path"], access_token=out["token"]) as conn:
    with conn.cursor() as cur:
        for stmt in STATEMENTS:
            print(f"> {stmt}")
            cur.execute(stmt)

print("Done.")
