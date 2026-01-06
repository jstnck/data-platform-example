import datetime
import logging
import os

import duckdb
import numpy as np
import polars as pl

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# data warehouse connection info
TARGET_DB: str = os.getenv("TARGET_DB", 'sports_analytics_dev')
MD_CONNECT_STR = f"md:{TARGET_DB}?motherduck_token={os.environ['MOTHERDUCK_TOKEN']}"
DATA_VERSION: str = os.getenv("DATA_VERSION", "data-version-0.1.0")


def get_feature_data(connect_str: str) -> pl.DataFrame:
    """Queries motherduck datamart and returns polars df"""
    model_table_sql = f"""
        select
            '{DATA_VERSION}' as data_version,
            s.event_id as game_id,
            s.game_date,
            s.home_team_name,
            s.away_team_name,
            home_box.points_scored as home_points,
            away_box.points_scored as away_points,
            home_box.three_point_pct as home_team_three_point_pct,
            away_box.three_point_pct as away_team_three_point_pct,
            home_box.free_throws_attempted as home_team_free_throws_attempted,
            away_box.free_throws_attempted as away_team_free_throws_attempted,
            s.home_rest_days as home_team_days_rest,
            s.away_rest_days as away_team_days_rest
        from dmt.dmt_schedule s
        left join dwh.fct_team_boxscores home_box
            on s.event_id = home_box.event_id
            and home_box.home_away = 'home'
        left join dwh.fct_team_boxscores away_box
            on s.event_id = away_box.event_id
            and away_box.home_away = 'away'
        where s.season_type = 'regular-season'
        order by s.game_date desc
    """
    with duckdb.connect(connect_str) as conn:
        logger.info(f"Fetching training data from {TARGET_DB}")
        return conn.sql(model_table_sql).pl()

def clean_feature_data(data: pl.DataFrame, drop_null: bool=True) -> pl.DataFrame:
    """Drop rows where home_team_days_rest or away_team_days_rest is NULL"""
        # Filter out games missing boxscore data before creating features
    total_rows = len(data)

    # we drop null rows for training, we backfill for prediction
    if drop_null:
        data_clean = data.filter(
            pl.col("home_team_three_point_pct").is_not_null() &
            pl.col("away_team_three_point_pct").is_not_null() &
            pl.col("home_team_free_throws_attempted").is_not_null() &
            pl.col("away_team_free_throws_attempted").is_not_null() &
            pl.col("home_team_days_rest").is_not_null() &
            pl.col("away_team_days_rest").is_not_null()
        )
    else:
        data_clean = data.with_columns(
            pl.col("home_team_days_rest").fill_null(strategy="one"),
            pl.col("away_team_days_rest").fill_null(strategy="one"),
            pl.col("home_team_three_point_pct").fill_null(strategy="mean"),
            pl.col("away_team_three_point_pct").fill_null(strategy="mean"),
            pl.col("home_team_free_throws_attempted").fill_null(strategy="mean"),
            pl.col("away_team_free_throws_attempted").fill_null(strategy="mean")
        )
        logger.info("Filled missing boxscore data using backward/mean fill strategy")

    rows_after_filter = len(data_clean)
    rows_cleaned = total_rows - rows_after_filter
    pct_cleaned = (rows_cleaned / total_rows * 100) if total_rows > 0 else 0
    logger.info(f"""
        Cleaned (dropped for train, backfill for predict) {rows_cleaned} rows
        with missing boxscore data ({pct_cleaned:.2f}% of {total_rows} total played games)
        """)

    return data_clean

def split_data_played_future(data: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    """
    Splits the dmt data by date into past (played or rescheduled)
    games and future games
    """
    today = datetime.datetime.today().strftime("%Y-%m-%d")
    played_games = data.filter(pl.col("game_date") < today)
    future_games = data.filter(pl.col("game_date") >= today)
    return  played_games, future_games


def get_played_games(connect_str: str = MD_CONNECT_STR, drop_null: bool = True) -> pl.DataFrame:
    """Get cleaned played games ready for training"""
    data = get_feature_data(connect_str)
    logger.info(f"Loaded {len(data)} total games")
    data = clean_feature_data(data, drop_null)
    played_games, _ = split_data_played_future(data)
    logger.info(f"Played Games Length: {len(played_games)} games")
    return played_games

def get_future_games(connect_str: str = MD_CONNECT_STR, drop_null: bool = False) -> pl.DataFrame:
    """Get cleaned future games ready for prediction"""
    data = get_feature_data(connect_str)
    logger.info(f"Loaded {len(data)} total games")
    data = clean_feature_data(data, drop_null)
    _, future_games = split_data_played_future(data)
    logger.info(f"Future Games Length: {len(future_games)} games")
    return future_games


def create_features(games: pl.DataFrame) -> pl.DataFrame:
    """
    Create feature columns (X) for model prediction.
    Takes any game data and constructs the differential features used by the model.
    """
    X = games.with_columns(
        home_3P_diff = pl.col("home_team_three_point_pct") - pl.col("away_team_three_point_pct"),
        home_FTA_diff = pl.col("home_team_free_throws_attempted") - pl.col("away_team_free_throws_attempted"),
        home_rest_diff = pl.col("home_team_days_rest") - pl.col("away_team_days_rest")
    ).select(['home_3P_diff', 'home_FTA_diff','home_rest_diff'])

    return X


def create_training_data(played_games: pl.DataFrame) -> tuple[np.ndarray, pl.DataFrame]:
    """
    Create training data from played games.
    Returns (y, X) where y is the target variable and X is the feature matrix.
    """
    y = played_games.with_columns(
        home_win = pl.when(pl.col("home_points") > pl.col("away_points"))
            .then(pl.lit(1))
            .otherwise(pl.lit(0))
    ).select('home_win').to_numpy().ravel()

    X = create_features(played_games)

    return y, X
