from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel

class GameBase(BaseModel):
    """Base Game model"""

    game_id: str
    game_date: date
    season: int
    home_team_id: str
    away_team_id: str

class Game(GameBase):
    """Game with basic info"""
    home_team_name: Optional[str]
    away_team_name: Optional[str]
    home_score: Optional[int]
    away_score: Optional[int]
    game_status: Optional[str]
    # venue: Optional[str]

class GameDetail(Game):
    """Detailed game information with box scores."""
    home_team_stats: Optional[dict]
    away_team_stats: Optional[dict]
    attendance: Optional[int]
