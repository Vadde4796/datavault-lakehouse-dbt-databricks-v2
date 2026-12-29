from pathlib import Path

import yaml
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.workspace import ImportFormat, Language

profiles = yaml.safe_load((Path.home() / ".dbt" / "profiles.yml").read_text())
out = profiles["datavault_lakehouse_dbt_databricks"]["outputs"]["dev"]

w = WorkspaceClient(host=out["host"], token=out["token"])
me = w.current_user.me()

workspace_dir = f"/Workspace/Users/{me.user_name}/datavault-lakehouse"
local_dir = Path(__file__).parent / "notebooks"

w.workspace.mkdirs(workspace_dir)

for local_path in sorted(local_dir.glob("*.py")):
    notebook_path = f"{workspace_dir}/{local_path.stem}"
    w.workspace.upload(
        path=notebook_path,
        content=local_path.read_bytes(),
        format=ImportFormat.SOURCE,
        language=Language.PYTHON,
        overwrite=True,
    )
    print(f"Deployed -> {notebook_path}")
    print(f"  https://{out['host']}/#workspace{notebook_path}")
