import os
import sys
from pathlib import Path

import polars as pl
import pytest

os.environ.setdefault('MOTHERDUCK_TOKEN', 'test_token')

sys.path.append(str(Path(__file__).parent.parent / "models" / "game_winner"))
from predict import create_future_games_predictor_features


@pytest.fixture
def sample_future_games():
    """Sample future games data for testing"""
    return pl.DataFrame({
        "game_id": [101, 102],
        "game_date": ["2024-12-25", "2024-12-26"],
        "home_team_name": ["Lakers", "Celtics"],
        "away_team_name": ["Warriors", "Heat"],
        "home_team_days_rest": [2, 1],
        "away_team_days_rest": [1, 2]
    })


@pytest.fixture
def sample_team_per_game():
    """Sample team per game stats"""
    return pl.DataFrame({
        "team_name": ["Lakers", "Celtics", "Warriors", "Heat"],
        "three_point_percentage": [0.36, 0.38, 0.40, 0.35],
        "free_throws_attempted_per_game": [22.5, 20.0, 18.5, 21.0]
    })


@pytest.fixture
def sample_opp_per_game():
    """Sample opponent per game stats"""
    return pl.DataFrame({
        "team_name": ["Lakers", "Celtics", "Warriors", "Heat"],
        "three_point_percentage": [0.35, 0.36, 0.37, 0.38],
        "free_throws_attempted_per_game": [21.0, 19.5, 20.0, 22.0]
    })


def test_create_future_games_predictor_features(
    sample_future_games,
    sample_team_per_game,
    sample_opp_per_game
):
    """Test that create_future_games_predictor_features returns correct feature columns"""
    X_future = create_future_games_predictor_features(
        sample_future_games,
        sample_team_per_game,
        sample_opp_per_game
    )

    # Check that we have the expected columns
    assert X_future.columns == ['home_3P_diff', 'home_FTA_diff', 'home_rest_diff']

    # Check that we have the correct number of rows
    assert len(X_future) == 2

    # Check that all values are numeric
    assert X_future['home_3P_diff'].dtype == pl.Float64
    assert X_future['home_FTA_diff'].dtype == pl.Float64


def test_create_future_games_predictor_features_calculations(
    sample_future_games,
    sample_team_per_game,
    sample_opp_per_game
):
    """Test that feature calculations are correct"""
    X_future = create_future_games_predictor_features(
        sample_future_games,
        sample_team_per_game,
        sample_opp_per_game
    )

    # For first game (Lakers vs Warriors):
    # home_3P_pred = (Lakers 3P% + Warriors opp 3P%) / 2 = (0.36 + 0.37) / 2 = 0.365
    # away_3P_pred = (Warriors 3P% + Lakers opp 3P%) / 2 = (0.40 + 0.35) / 2 = 0.375
    # home_3P_diff = 0.365 - 0.375 = -0.01
    expected_3P_diff = pytest.approx(-0.01, abs=0.001)
    assert X_future[0, 'home_3P_diff'] == expected_3P_diff

    # home_rest_diff = 2 - 1 = 1
    assert X_future[0, 'home_rest_diff'] == 1

    # For second game (Celtics vs Heat):
    # home_rest_diff = 1 - 2 = -1
    assert X_future[1, 'home_rest_diff'] == -1
