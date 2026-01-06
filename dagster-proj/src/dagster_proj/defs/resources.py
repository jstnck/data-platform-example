from pydantic import Field

import dagster as dg
from dagster import EnvVar, ConfigurableResource

from dagster_duckdb import DuckDBResource
from dagster_dlt import DagsterDltResource
from dagster_k8s import PipesK8sClient
from dagster_slack import SlackResource
from dlt.sources.helpers.rest_client import RESTClient

from dagster_dbt import DbtCliResource
from dagster_proj.defs.project import dbt_project

duckdb_resource = DuckDBResource(database="testduck.duckdb")
slack_resource = SlackResource(token=EnvVar("SLACK_TOKEN"))

# Use the same database name as dlt configuration
# Note that dlt does not use this md resource, it configures md as a dlt destination internally
_md_db_name = EnvVar(
    "DESTINATION__MOTHERDUCK__CREDENTIALS__DATABASE").get_value(default="sports_analytics_dev")
motherduck_resource_testing = DuckDBResource(
    database=f"md:{_md_db_name}",
    )

dbt_resource = DbtCliResource(
    project_dir=dbt_project,
)

USER_AGENT = "sports-analytics-pipeline-dlt/0.1 (+https://github.com/jstnck)"
BASE_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"

class ESPNAPIResource(ConfigurableResource):
    base_url: str = Field(default=BASE_URL)
    user_agent: str = Field(default=USER_AGENT)

    def get_client(self) -> RESTClient:
        return RESTClient(
            base_url=self.base_url,
            headers={"User-Agent": self.user_agent}
        )

    def _fetch(self, endpoint: str, params: dict = None) -> dict:
        """Internal method to fetch data from API"""
        client = self.get_client()
        response = client.get(endpoint, params=params or {})
        return response.json()

    def get_teams(self) -> dict:
        return self._fetch("teams")

    def get_roster(self, team_id: str) -> dict:
        return self._fetch(f"teams/{team_id}/roster")

    def get_scoreboard(self, date_str: str) -> dict:

        # TODO: handling for days with no events
        return self._fetch("scoreboard", params={"dates": date_str})

    def get_summary(self, event_id: str) -> dict:
        return self._fetch("summary", params={"event": event_id})

@dg.definitions
def resources() -> dg.Definitions:
    return dg.Definitions(
        resources={
            "dlt": DagsterDltResource(),
            "duckdb": duckdb_resource,
            "motherduck": motherduck_resource_testing,
            "espn_api": ESPNAPIResource(),
            "dbt": dbt_resource,
            "slack": slack_resource,
            "pipes_k8s_client": PipesK8sClient(),
        }
    )
