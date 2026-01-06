import dagster as dg
from dagster_dbt import dbt_assets, DbtCliResource

from dagster_proj.defs.project import dbt_project

@dbt_assets(
    manifest=dbt_project.manifest_path,
    op_tags={"dagster/concurrency_key": "dbt"}
)
def dbt_dwh(context: dg.AssetExecutionContext, dbt: DbtCliResource):
    # Run seed first to load reference data
    dbt.cli(['seed']).wait()
    context.log.info("dbt seed completed")

    # Check if full_refresh is enabled via run config
    full_refresh = context.run.tags.get("full_refresh") == "true"

    cmd = ['run']
    if full_refresh:
        cmd.append('--full-refresh')
        context.log.info("Running dbt with --full-refresh flag")

    yield from dbt.cli(cmd, context=context).stream()


@dg.asset(
    deps=[dbt_dwh],
    compute_kind="dbt",
    group_name="dbt_testing"
)
def dbt_dwh_tests(context: dg.AssetExecutionContext, dbt: DbtCliResource):
    # Run tests without context to avoid dbt manifest metadata requirement
    dbt.cli(['test']).wait()
    context.log.info("dbt tests completed")
    return None
