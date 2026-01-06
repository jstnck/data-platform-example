import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl

os.environ.setdefault('MOTHERDUCK_TOKEN', 'test_token')

sys.path.append(str(Path(__file__).parent.parent / "models" / "game_winner"))
from data import create_training_data, split_data_played_future
from train import create_train_test_data, eval_metrics


def test_eval_metrics_perfect_predictions():
    actual = np.array([0, 1, 0, 1, 1])
    pred = np.array([0, 1, 0, 1, 1])
    rmse, mae, r2 = eval_metrics(actual, pred)

    assert rmse == 0.0
    assert mae == 0.0
    assert r2 == 1.0


def test_split_data_played_future():
    today = datetime.today()
    yesterday = (today - timedelta(days=1)).strftime("%Y-%m-%d")
    tomorrow = (today + timedelta(days=1)).strftime("%Y-%m-%d")

    data = pl.DataFrame({
        "game_date": [yesterday, tomorrow],
        "game_id": [1, 2]
    })

    played_games, future_games = split_data_played_future(data)

    assert len(played_games) == 1
    assert len(future_games) == 1


def test_create_training_data():
    played_games = pl.DataFrame({
        "home_points": [100, 95, 110, 88],
        "away_points": [95, 100, 105, 92],
        "home_team_three_point_pct": [0.35, 0.40, 0.38, 0.32],
        "away_team_three_point_pct": [0.30, 0.38, 0.35, 0.36],
        "home_team_free_throws_attempted": [20, 18, 22, 15],
        "away_team_free_throws_attempted": [18, 20, 19, 18],
        "home_team_days_rest": [2, 1, 3, 2],
        "away_team_days_rest": [1, 2, 2, 1]
    })

    y_played, X_played = create_training_data(played_games)

    assert len(y_played) == 4
    assert y_played[0] == 1  # home won (100 > 95)
    assert y_played[1] == 0  # home lost (95 < 100)
    assert y_played[2] == 1  # home won (110 > 105)
    assert y_played[3] == 0  # home lost (88 < 92)

    assert X_played.shape == (4, 3)
    assert X_played.columns == ["home_3P_diff", "home_FTA_diff", "home_rest_diff"]


def test_create_train_test_data():
    y_played = np.array([1, 0, 1, 0])
    X_played = pl.DataFrame({
        "home_3P_diff": [0.05, 0.02, 0.03, -0.04],
        "home_FTA_diff": [2, -2, 3, -3],
        "home_rest_diff": [1, -1, 1, 1]
    })

    X_train, X_test, y_train, y_test = create_train_test_data(y_played, X_played, test_size=0.25)

    assert len(X_train) == 3
    assert len(X_test) == 1
    assert len(y_train) == 3
    assert len(y_test) == 1
