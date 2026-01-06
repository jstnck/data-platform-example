import datetime
import dagster as dg
from dagster_duckdb import DuckDBResource
from dagster_slack import SlackResource


@dg.asset
def test_motherduck(context: dg.AssetExecutionContext, motherduck: DuckDBResource):
    """Test asset for motherduck config"""

    context.log.info(f"Connecting to database: {motherduck.database}")

    current_time = datetime.datetime.now()
    with motherduck.get_connection() as conn:
        conn.execute(f"CREATE TABLE IF NOT EXISTS hello AS SELECT '{current_time}' AS msg")
        result = conn.execute("SELECT * FROM hello").fetchall()
        context.log.info(f"Query result: {result}")      

@dg.asset
def test_slack(context: dg.AssetExecutionContext, slack: SlackResource):
    """Test asset that sends a message to Slack"""

    slack.get_client().chat_postMessage(
        channel="#dagster-prod-alerts",  
        text="Test message from 'test_slack' asset."
    )
    context.log.info("Sent test message to Slack")
