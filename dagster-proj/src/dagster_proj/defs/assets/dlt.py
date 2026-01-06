import os
import requests
import datetime
import ast
import dagster as dg
import dlt
import pandas as pd
import duckdb
from dagster import EnvVar, BackfillPolicy, RetryPolicy, Backoff
from dagster_proj.defs.resources import ESPNAPIResource


@dg.asset(
    key_prefix="raw",
    group_name="espn_ingestion"
)
def raw_espn_teams(
    context: dg.AssetExecutionContext,
    espn_api: ESPNAPIResource
    ):
    """ ESPN API Resources that are slowly changing """

    @dlt.source
    def raw_espn_teams_source():
        """Reference tables are slowly changing tables"""

        @dlt.resource(
            write_disposition="replace",
            table_name="raw_espn_teams",
            primary_key="id",
            max_table_nesting=0,
        )
        def load_teams(espn_api: ESPNAPIResource):
            """Team resource minimally transformed, from 'teams' endpoint"""
            data = espn_api.get_teams()

            for t in data["sports"][0]["leagues"][0]["teams"]:
                team = t["team"]
                team.pop("links", None)

                # Flatten first logo into top-level fields
                logos = team.get("logos", [])
                if logos:
                    logo = logos[0]
                    team["logo_href"] = logo.get("href")
                team.pop("logos", None)

                yield team

        return load_teams(espn_api)

    pipeline = dlt.pipeline(
        pipeline_name="espn_api_teams_pipeline",
        destination=dlt.destinations.motherduck(),
        dataset_name="raw",
    )

    load_info = pipeline.run(raw_espn_teams_source())
    print(load_info)
    context.log.info("Completed raw_espn_teams_source")


@dg.asset(
    key_prefix="raw",
    group_name="espn_ingestion"
)
def raw_espn_season_schedule(
    context: dg.AssetExecutionContext,
    espn_api: ESPNAPIResource
    ):
    """Full season schedule for 2025-26 season (Oct 2025 - June 2026)"""

    pipeline = dlt.pipeline(
        pipeline_name="espn_season_schedule_pipeline",
        destination=dlt.destinations.motherduck(),
        dataset_name="raw",
    )

    # Define season date range
    start_date = datetime.datetime(2025, 10, 1)
    end_date = datetime.datetime(2026, 6, 30)

    # Process in 30-day batches to avoid OOM
    batch_size = 30
    current_batch_start = start_date
    batch_num = 0

    while current_batch_start <= end_date:
        batch_num += 1
        batch_end = min(current_batch_start + datetime.timedelta(days=batch_size - 1), end_date)

        context.log.info(f"Loading batch {batch_num}: {current_batch_start.date()} to {batch_end.date()}")

        @dlt.source
        def espn_schedule_batch_source(batch_start=current_batch_start, batch_end=batch_end):
            @dlt.resource(
                write_disposition="replace" if batch_num == 1 else "merge",
                table_name="raw_espn_season_schedule",
                primary_key="date_str",
                max_table_nesting=0,
            )
            def load_batch(espn_api: ESPNAPIResource):
                current_date = batch_start
                while current_date <= batch_end:
                    date_str = current_date.strftime("%Y%m%d")
                    data = espn_api.get_scoreboard(date_str)
                    data['date_str'] = date_str
                    yield data
                    current_date += datetime.timedelta(days=1)

            return load_batch(espn_api)

        load_info = pipeline.run(espn_schedule_batch_source())
        context.log.info(f"Batch {batch_num} loaded: {load_info}")

        current_batch_start = batch_end + datetime.timedelta(days=1)


@dg.asset(
    key_prefix="raw",
    deps=[raw_espn_teams],
    group_name="espn_ingestion"
)
def raw_espn_rosters(
    context: dg.AssetExecutionContext,
    espn_api: ESPNAPIResource
    ):
    """ ESPN API Resources that are slowly changing """

    @dlt.source
    def raw_espn_rosters_source():
        """Reference tables are slowly changing tables"""

        @dlt.resource(
            write_disposition="replace",
            table_name="raw_espn_rosters",
            max_table_nesting=0
        )
        def load_roster(espn_api: ESPNAPIResource):
            """Call Roster resource for each team id"""
            
            # team ids are simply numbered 1 to 30
            for team_id in range(1, 31):
                roster_data = espn_api.get_roster(team_id)
                for athlete in roster_data.get("athletes", []):
                    # Attach FK so analytics works cleanly
                    athlete["team_id"] = team_id
                    yield athlete

        return load_roster(espn_api)

    pipeline = dlt.pipeline(
        pipeline_name="espn_api_reference_pipeline",
        destination=dlt.destinations.motherduck(),
        dataset_name="raw",
    )

    load_info = pipeline.run(raw_espn_rosters_source())
    print(load_info)
    context.log.info("Completed raw_espn_rosters_source")


espn_daily_partitions = dg.DailyPartitionsDefinition(
    start_date="2025-10-21",
)
@dg.asset(
    partitions_def=espn_daily_partitions,
    key_prefix="raw",
    group_name="espn_ingestion",
    backfill_policy=BackfillPolicy.multi_run(max_partitions_per_run=7),
    retry_policy=RetryPolicy(
        max_retries=2,
        delay=5,
        backoff=Backoff.EXPONENTIAL
    )
)
def raw_espn_scoreboard(
    context: dg.AssetExecutionContext,
    espn_api: ESPNAPIResource
) -> None:
    # Get all partition keys in this batch (up to 7)
    partition_keys = context.asset_partition_keys_for_output()

    @dlt.source
    def raw_espn_scoreboard_source():
        @dlt.resource(
            table_name="raw_espn_scoreboard",
            write_disposition="merge",
            primary_key="date_str",
            max_table_nesting=0,
        )
        def load_scoreboard():
            # Batch load multiple days
            for partition_date in partition_keys:
                date_str = datetime.datetime.strptime(partition_date,
                            "%Y-%m-%d").strftime("%Y%m%d")
                data = espn_api.get_scoreboard(date_str)
                data['date_str'] = date_str
                yield data

        return load_scoreboard()

    pipeline = dlt.pipeline(
        pipeline_name=f"raw_espn_scoreboard_pipeline_{partition_keys[0]}",
        destination=dlt.destinations.motherduck(),
        dataset_name="raw"
    )

    load_info = pipeline.run(raw_espn_scoreboard_source())
    print(load_info)
    context.log.info(f"""
    Completed raw_espn_scoreboard_source for partition group {partition_keys[0]}""")

def _get_md_scoreboard_event_ids(date_str: str, scoreboard_table: str):
    """helper function to get list of event ids to pass to summary api call"""

    # MOTHERDUCK_TOKEN needs to be set in ENV
    connect_str = f"md:{os.environ['DESTINATION__MOTHERDUCK__CREDENTIALS__DATABASE']}"

    with duckdb.connect(connect_str) as conn:
        res = conn.sql(
            f"""
            SELECT DISTINCT
                e.value->>'id' AS event_id
            FROM raw.{scoreboard_table},
            LATERAL json_each(json(events)) AS e
            WHERE date_str = '{date_str}'
            """
        ).fetchall()

        # Extract event_ids directly from query results
        return [row[0] for row in res if row[0] is not None]

def _transform_summary_endpoint_data(data: dict, date_str: str, event_id: str) -> dict:
    """ """

    data_to_remove = [
        "format",
        "leaders",
        "seasonseries",
        "broadcasts",
        "against_the_spread",
        "odds",
        "header",
        "news",
        "article",
        "videos",
        "wallclock_available",
        "meta",
        "standings",
    ]
    for rm in data_to_remove:
        data.pop(rm, None)

    data['date_str'] = date_str
    data['event_id'] = event_id

    return data

@dg.asset(
    partitions_def=espn_daily_partitions,
    deps=[raw_espn_scoreboard],
    key_prefix="raw",
    group_name="espn_ingestion",
    backfill_policy=BackfillPolicy.multi_run(max_partitions_per_run=7),
    retry_policy=RetryPolicy(
        max_retries=2,
        delay=5,
        backoff=Backoff.EXPONENTIAL
))
def raw_espn_summary(
    context: dg.AssetExecutionContext,
    espn_api: ESPNAPIResource
) -> None:
    """ Group 2 resources that are both partitioned by dates: 
        - Scoreboard endpoint, which has event info and results
        - Summary endpoint, which contians box score and player data
    """
    # Get all partition keys in this batch (up to 7)
    partition_keys = context.asset_partition_keys_for_output()

    @dlt.source
    def raw_espn_summary_source():
        @dlt.resource(
            table_name="raw_espn_summary",
            write_disposition="merge",
            primary_key=["date_str", "event_id"],
            max_table_nesting=0,
        )
        def load_summary():
            # Batch load multiple days
            for partition_date in partition_keys:
                date_str = datetime.datetime.strptime(partition_date, "%Y-%m-%d").strftime("%Y%m%d")

                # get list of event ids from the scoreboard table in motherduck
                scoreboard_table = "raw_espn_scoreboard"
                event_ids = _get_md_scoreboard_event_ids(date_str, scoreboard_table)

                for event_id in event_ids:
                    data = espn_api.get_summary(event_id)
                    data_transformed = _transform_summary_endpoint_data(data, date_str, event_id)
                    yield data_transformed

        return load_summary()

    pipeline = dlt.pipeline(
        pipeline_name=f"raw_espn_summary_pipeline_{partition_keys[0]}",
        destination=dlt.destinations.motherduck(),
        dataset_name="raw",
    )

    load_info = pipeline.run(raw_espn_summary_source())
    print(load_info)
    context.log.info(f"""
        Completed raw_espn_summary_source for partition group {partition_keys[0]}
        """)
