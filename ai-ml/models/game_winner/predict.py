import os

import duckdb
import mlflow
import polars as pl
from dagster_pipes import open_dagster_pipes
from data import (
    MD_CONNECT_STR,
    create_features,
    get_future_games,
    get_played_games,
)

# MLflow tracking server - defaults to local dev server, override with env var
MLFLOW_TRACKING_URI: str = os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:8080")
mlflow.set_tracking_uri(uri=MLFLOW_TRACKING_URI)

MD_TARGET_TABLE: str = os.getenv("MD_TARGET_TABLE", "raw.raw_ml_predict_game_winner")


def get_future_games_feature_data(connect_str: str) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Queries motherduck datamart and returns polars df"""
    with duckdb.connect(connect_str) as conn:
        team_per_game = conn.sql("select * from dmt.dmt_team_per_game_stats").pl()
        opp_per_game = conn.sql("select * from dmt.dmt_opponent_per_game_stats").pl()

        return team_per_game, opp_per_game

def create_future_games_predictor_features(
        future_games: pl.DataFrame,
        team_per_game: pl.DataFrame,
        opp_per_game: pl.DataFrame
        ) -> pl.DataFrame:
    """Joins future games with team per game stats to construct X features
    for prediction"""

    future_games_enriched = future_games.join(
        team_per_game,
        left_on="home_team_name",
        right_on="team_name",
        how="left",
        suffix="__home"
        ).join(
            opp_per_game,
            left_on="home_team_name",
            right_on="team_name",
            how="left",
            suffix="__home_opp"
        ).join(
            team_per_game,
            left_on="away_team_name",
            right_on="team_name",
            how="left",
            suffix="__away"
        ).join(
            opp_per_game,
            left_on="away_team_name",
            right_on="team_name",
            how="left",
            suffix="__away_opp"
        )

    X_future = future_games_enriched.with_columns(
            home_3P_pred = (pl.col("three_point_percentage") + pl.col("three_point_percentage__away_opp")) / 2,
            away_3P_pred = (pl.col("three_point_percentage__away") + pl.col("three_point_percentage__home_opp")) / 2,
            home_FTA_pred = (pl.col("free_throws_attempted_per_game") + pl.col("free_throws_attempted_per_game__away_opp")) / 2,
            away_FTA_pred = (pl.col("free_throws_attempted_per_game__away") + pl.col("free_throws_attempted_per_game__home_opp")) / 2,
        ).with_columns(
            home_3P_diff = pl.col("home_3P_pred") - pl.col("away_3P_pred"),
            home_FTA_diff = pl.col("home_FTA_pred") - pl.col("away_FTA_pred"),
            home_rest_diff = pl.col("home_team_days_rest") - pl.col("away_team_days_rest")
        ).select(['home_3P_diff', 'home_FTA_diff','home_rest_diff'])

    return X_future

def write_predictions_to_motherduck(
        predictions: pl.DataFrame,
        connect_str: str,
        table_name: str = MD_TARGET_TABLE
    ) -> None:
    """Write predictions dataframe to MotherDuck raw schema"""
    with duckdb.connect(connect_str) as conn:
        conn.execute(f"CREATE OR REPLACE TABLE {table_name} AS SELECT * FROM predictions")

def main():
    with open_dagster_pipes() as context:
        # Load model
        model = mlflow.sklearn.load_model("models:/game_winner_model/latest")

        played_games = get_played_games(drop_null=False)
        X_played = create_features(played_games)

        future_games = get_future_games()

        # get additional team stats per game stats from data mart
        team_per_game, opp_per_game = get_future_games_feature_data(MD_CONNECT_STR)
        X_future = create_future_games_predictor_features(
            future_games, team_per_game, opp_per_game)

        # use the model and the X_future regressors to create
        # predictions for future games
        y_future_pred = model.predict(X_future)

        # create predictions for future games based on estimated X features
        future_games_pred = future_games.with_columns(
            home_win_pred = y_future_pred
            ).select(['game_date', 'home_team_name', 'away_team_name', 'home_win_pred'])

        # create predictions for all played games (not just test set)
        y_history_pred = model.predict(X_played)

        played_games_pred = played_games.with_columns(
            home_win_pred = y_history_pred
            ).select(['game_date', 'home_team_name', 'away_team_name', 'home_win_pred'])

        full_season_pred = pl.concat([played_games_pred, future_games_pred])
        write_predictions_to_motherduck(full_season_pred, MD_CONNECT_STR)

        context.log.info(f"Full season predictions written to {MD_TARGET_TABLE}")
        context.report_asset_materialization(
            metadata={
                "num_predictions": len(full_season_pred),
                "num_played_games": len(played_games_pred),
                "num_future_games": len(future_games_pred),
                "table": MD_TARGET_TABLE,
            }
        )


if __name__ == "__main__":
    main()
