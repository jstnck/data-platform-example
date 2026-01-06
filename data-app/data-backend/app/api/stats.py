"""Stats API endpoint"""

from datetime import date, datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import DatabaseConnection, get_db
from app.models.game import Game
from app.services import games

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/games", response_model=list[Game])
async def get_games_list(
    date_param: str = Query("today", alias="date", description="Filter by date: 'today' or 'YYYY-MM-DD'"),
    db: DatabaseConnection = Depends(get_db),
):
    """
    Get games by date.

    - **date**: 'today' (default) or date in YYYY-MM-DD format
    """
    

    try:
        # Parse date parameter
        if date_param.lower() == "today":
            game_date = date.today()
        else:
            try:
                game_date = datetime.strptime(date_param, "%Y-%m-%d").date()
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail="Invalid date format. Use 'today' or 'YYYY-MM-DD'"
                )
        print(f"Querying for date: {game_date}")
        # Get games for that date
        games_list = games.get_games_by_date(db, game_date)
        print(f"Found {len(games_list)} games")
        return games_list

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")



@router.get("/games/{game_id}", response_model=Game)
async def get_game(
    game_id: str, 
    db: DatabaseConnection = Depends(get_db)
):
    """
    Get a single game by game id.
    """
    try:
        game = games.get_game_by_id(db, game_id)
        if not game:
            raise HTTPException(status_code=404, detail=f"Game {game_id} not found")
        return game
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
