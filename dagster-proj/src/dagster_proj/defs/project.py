import os
from pathlib import Path

from dagster_dbt import DbtProject

# Use environment variable for production, fallback to relative path for CI/local dev
DBT_PROJECT_DIR = os.getenv(
    "DBT_PROJECT_DIR",
    str(Path(__file__).joinpath("../../../../../dbt-proj/dbt_dwh").resolve())
)

dbt_project = DbtProject(
    project_dir=DBT_PROJECT_DIR
)

dbt_project.prepare_if_dev()
