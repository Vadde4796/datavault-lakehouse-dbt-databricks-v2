from pathlib import Path

import yaml
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.pipelines import NotebookLibrary, PipelineLibrary

PIPELINE_NAME = "datavault-lakehouse-silver"

profiles = yaml.safe_load((Path.home() / ".dbt" / "profiles.yml").read_text())
out = profiles["datavault_lakehouse_dbt_databricks"]["outputs"]["dev"]
catalog = out["catalog"]

w = WorkspaceClient(host=out["host"], token=out["token"])
me = w.current_user.me()

notebook_path = f"/Workspace/Users/{me.user_name}/datavault-lakehouse/02_silver_dlt"
libraries = [PipelineLibrary(notebook=NotebookLibrary(path=notebook_path))]

existing = next((p for p in w.pipelines.list_pipelines() if p.name == PIPELINE_NAME), None)

if existing:
    w.pipelines.update(
        pipeline_id=existing.pipeline_id,
        name=PIPELINE_NAME,
        catalog=catalog,
        schema="silver",
        libraries=libraries,
        serverless=True,
        continuous=False,
        development=True,
    )
    pipeline_id = existing.pipeline_id
    print(f"Updated existing pipeline {pipeline_id}")
else:
    created = w.pipelines.create(
        name=PIPELINE_NAME,
        catalog=catalog,
        schema="silver",
        libraries=libraries,
        serverless=True,
        continuous=False,
        development=True,
    )
    pipeline_id = created.pipeline_id
    print(f"Created pipeline {pipeline_id}")

print(f"Open it at: https://{out['host']}/#joblist/pipelines/{pipeline_id}")
