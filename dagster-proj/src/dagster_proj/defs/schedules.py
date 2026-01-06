import dagster as dg
from datetime import timedelta
from dagster_proj.defs.assets.dlt import (
    raw_espn_scoreboard,
    raw_espn_summary,
    raw_espn_teams,
    raw_espn_rosters,
    raw_espn_season_schedule,
    espn_daily_partitions,
)
from dagster_proj.defs.assets.dbt import dbt_dwh_tests


new_espn_games_job = dg.define_asset_job(
    name="new_espn_games_job",
    selection=dg.AssetSelection.assets(raw_espn_scoreboard, raw_espn_summary).downstream(
        include_self=True
    ) - dg.AssetSelection.groups("ml_models"),  # Exclude ML assets
    partitions_def=espn_daily_partitions,
)

@dg.schedule(
    job=new_espn_games_job,
    cron_schedule="0 0,1,2,22,23 * * *",  # Hourly from 10pm to 2AM every day
    execution_timezone="America/New_York",
)
def update_new_espn_evening_games(context: dg.ScheduleEvaluationContext):
    """
    Schedule that runs as the NBA evening games are finishing:
    1. Materialize latest partition of raw_espn_scoreboard
    2. Materialize latest partition of raw_espn_summary
    3. Materialize all downstream assets (e.g., dbt_dwh)
    Games that started at or before 8PM should be finished first, then the later games
    """
    # Get the partition key for the previous day (most recent completed partition)
    scheduled_date = context.scheduled_execution_time
    
    if scheduled_date.hour < 12:  # After midnight
        partition_key = (scheduled_date - timedelta(days=1)).strftime("%Y-%m-%d")
    else:  # Evening (before midnight)
        partition_key = scheduled_date.strftime("%Y-%m-%d")
    
    return dg.RunRequest(
        run_key=f"update_new_espn_evening_games_{partition_key}_{scheduled_date.hour}",
        partition_key=partition_key,
    )


refresh_espn_dimensions_job = dg.define_asset_job(
    name="refresh_espn_dimensions_job",
    selection=dg.AssetSelection.assets(
        raw_espn_teams, raw_espn_rosters, raw_espn_season_schedule
        ).downstream(include_self=True)
)

@dg.schedule(
    job=refresh_espn_dimensions_job,
    cron_schedule="0 4 * * *",  # Run at 4AM every day
    execution_timezone="America/New_York",
)
def daily_espn_dimensions(context: dg.ScheduleEvaluationContext):
    """
    Schedule that runs daily at 4AM to:
    1. Update slowly changing dimensional data like schedule, teams, players
    2. Update bridge tables = rosters, transactions (not implemented yet)
    """
    schedule_key = context.scheduled_execution_time.strftime('%Y%m%d_%H%M')

    return dg.RunRequest(
        run_key=f"daily_espn_dimensions_job_{schedule_key}"
    )


dbt_tests_job = dg.define_asset_job(
    name="dbt_tests_job",
    selection=dg.AssetSelection.assets(dbt_dwh_tests)
)

@dg.schedule(
    job=dbt_tests_job,
    cron_schedule="30 4 * * *",  # Run at 4:30 AM every day
    execution_timezone="America/New_York",
)
def daily_dbt_tests(context: dg.ScheduleEvaluationContext):
    """
    Schedule that runs daily at 4:30 AM EST to run all dbt tests
    """
    schedule_key = context.scheduled_execution_time.strftime('%Y%m%d_%H%M')

    return dg.RunRequest(
        run_key=f"daily_dbt_tests_{schedule_key}"
    )
