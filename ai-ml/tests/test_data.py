import os
import sys
from pathlib import Path

import numpy as np
import polars as pl
import pytest

os.environ.setdefault('MOTHERDUCK_TOKEN', 'test_token')

sys.path.append(str(Path(__file__).parent.parent / "models" / "game_winner"))
from data import create_features, create_training_data


@pytest.fixture
def sample_games():
    """Sample game data for testing"""
    return pl.DataFrame({
        "game_id": [1, 2, 3],
        "game_date": ["2024-01-01", "2024-01-02", "2024-01-03"],
        "home_team_name": ["Team A", "Team B", "Team C"],
        "away_team_name": ["Team X", "Team Y", "Team Z"],
        "home_points": [110, 95, 105],
        "away_points": [105, 100, 102],
        "home_team_three_point_pct": [0.35, 0.40, 0.38],
        "away_team_three_point_pct": [0.30, 0.38, 0.36],
        "home_team_free_throws_attempted": [20, 15, 18],
        "away_team_free_throws_attempted": [18, 20, 16],
        "home_team_days_rest": [2, 1, 3],
        "away_team_days_rest": [1, 2, 2]
    })


def test_create_features(sample_games):
    """Test that create_features returns correct feature columns"""
    X = create_features(sample_games)

    # Check that we have the expected columns
    assert X.columns == ['home_3P_diff', 'home_FTA_diff', 'home_rest_diff']

    # Check that we have the correct number of rows
    assert len(X) == 3

    # Check that calculations are correct for first row
    assert X[0, 'home_3P_diff'] == pytest.approx(0.05)  # 0.35 - 0.30
    assert X[0, 'home_FTA_diff'] == pytest.approx(2.0)   # 20 - 18
    assert X[0, 'home_rest_diff'] == pytest.approx(1.0)  # 2 - 1


def test_create_training_data(sample_games):
    """Test that create_training_data returns y and X with correct shapes"""
    y, X = create_training_data(sample_games)

    # Check shapes
    assert len(y) == 3
    assert len(X) == 3
    assert X.columns == ['home_3P_diff', 'home_FTA_diff', 'home_rest_diff']

    # Check y is numpy array
    assert isinstance(y, np.ndarray)

    # Check y values are binary (0 or 1)
    assert all(val in [0, 1] for val in y)

    # Check first game: home_points=110 > away_points=105, so home_win=1
    assert y[0] == 1

    # Check second game: home_points=95 < away_points=100, so home_win=0
    assert y[1] == 0
