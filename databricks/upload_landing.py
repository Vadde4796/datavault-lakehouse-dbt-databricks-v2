from pathlib import Path

import yaml
from databricks.sdk import WorkspaceClient

profiles = yaml.safe_load((Path.home() / ".dbt" / "profiles.yml").read_text())
out = profiles["datavault_lakehouse_dbt_databricks"]["outputs"]["dev"]
catalog = out["catalog"]

w = WorkspaceClient(host=out["host"], token=out["token"])

local_landing = Path(__file__).parent.parent / "simulator" / "landing"
volume_root = f"/Volumes/{catalog}/bronze/landing"

for entity_dir in sorted(local_landing.iterdir()):
    if not entity_dir.is_dir():
        continue
    for csv_file in sorted(entity_dir.glob("*.csv")):
        remote_path = f"{volume_root}/{entity_dir.name}/{csv_file.name}"
        with csv_file.open("rb") as f:
            w.files.upload(remote_path, f, overwrite=True)
        print(f"uploaded {csv_file.relative_to(local_landing.parent.parent)} -> {remote_path}")

print("Done.")
