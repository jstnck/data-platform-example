"""Database connection management."""

import logging
import duckdb
from contextlib import contextmanager
from typing import Generator
from fastapi import HTTPException


from app.config import get_settings

logger = logging.getLogger("nba_api")


class DatabaseConnection:
    """
    Manages DuckDB/MotherDuck connections
    """

    def __init__(self):
        """Initializes database connection manager"""
        self.settings = get_settings()
        self._connection = None
    
    def get_connection(self) -> duckdb.DuckDBPyConnection:
        """
        Get or create database connection
        Returns:
            DuckDB connection instance
        """
        if self._connection is None:
            self._connection = duckdb.connect(
                database=self.settings.motherduck_connection_string,
                read_only=True
            )
        return self._connection

    @contextmanager
    def get_cursor(self) -> Generator[duckdb.DuckDBPyConnection, None, None]:
        """
        Context manager for database operations.

        Yields:
            DuckDB connection for executing queries

        Example:
            >>> with db.get_cursor() as cursor:
            ...     result = cursor.execute("SELECT * FROM dmt.dmt_schedule").fetchall()
        """
        conn = self.get_connection()
        try:
            yield conn
        except duckdb.Error as e:
            logger.error(f"Database error: {e}")
            raise HTTPException(status_code=500, detail="Database operation failed")

    def close(self):
        """Close the database connection"""
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def test_connection(self) -> bool:
        """Test the database connection"""
        try:
            with self.get_cursor() as cursor:
                result = cursor.execute("SELECT 1 as test").fetchone()
                return result[0] == 1
        except Exception as e:
            logger.error(f"Connection tet failed: {e}")
            return False
        
# Global database instance
db = DatabaseConnection()

def get_db() -> DatabaseConnection:
    """
    Dependency for FastAPI endpoints.

    Returns:
        Database connection instance
    """
    return db
