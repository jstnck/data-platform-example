import dagster as dg
from dagster_slack import SlackResource


@dg.run_failure_sensor
def slack_failure_sensor(context: dg.RunFailureSensorContext, slack: SlackResource):
    """Send a Slack message when a run fails"""

    slack.get_client().chat_postMessage(
        channel="#dagster-prod-alerts",
        text=f"Job {context.dagster_run.job_name} failed!\nRun ID: {context.dagster_run.run_id}\nError: {context.failure_event.message if context.failure_event else 'Unknown error'}"
    )

@dg.definitions
def sensors() -> dg.Definitions:
    return dg.Definitions(
        sensors=[slack_failure_sensor]
    )
