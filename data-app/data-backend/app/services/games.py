"""Game-related database operations."""

from datetime import date
from typing import Optional

from app.database import DatabaseConnection



def get_games_by_date(db: DatabaseConnection, game_date: date) -> list[dict]:
    """
    Fetch games on a specific date.
    """
    
    query = """
        SELECT
            event_id as game_id,
            game_date,
            CAST(SPLIT_PART(season_year, '-', 1) AS INTEGER) as season,
            home_team_id,
            away_team_id,
            home_team_name,
            away_team_name,
            home_points as home_score,
            away_points as away_score,
            game_status
        FROM dmt.dmt_schedule
        WHERE game_date = $game_date
        ORDER BY event_id
        """

    with db.get_cursor() as cursor:
        result = cursor.execute(query, {"game_date": game_date}).fetchall()
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in result]
    
def get_game_by_id(db: DatabaseConnection, game_id: str) -> Optional[dict]:
    """
    Fetch game data by game id
    """
    query = """
        SELECT
            event_id as game_id,
            game_date,
            CAST(SPLIT_PART(season_year, '-', 1) AS INTEGER) as season,
            home_team_id,
            away_team_id,
            home_team_name,
            away_team_name,
            home_points as home_score,
            away_points as away_score,
            game_status,
            venue_name as venue
        FROM dmt.dmt_schedule
        WHERE event_id = $game_id

    """

    with db.get_cursor() as cursor:
        result = cursor.execute(query, {"game_id": game_id}).fetchone()
        if result:
            columns = [desc[0] for desc in cursor.description]
            return dict(zip(columns, result))
        