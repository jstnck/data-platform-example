# Data Backend

FastAPI application for serving data from DuckDB/MotherDuck.

## Stack

- FastAPI
- DuckDB/MotherDuck
- Uvicorn

## Structure

```
data-backend/
├── app/
│   ├── api/          # API route handlers
│   ├── models/       # Pydantic models
│   ├── services/     # Business logic
│   ├── config.py     # Configuration management
│   ├── database.py   # Database connection
│   └── main.py       # Application entry point
└── tests/
```

## Development

Run the development server:

```bash
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API documentation available at http://localhost:8000/docs
