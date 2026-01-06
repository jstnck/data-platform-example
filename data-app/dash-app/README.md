# Dash App

Dash web application for data visualization.

## Stack

- Dash (Plotly)
- DuckDB/MotherDuck
- Polars

## Structure

```
dash-app/
├── app/
│   ├── pages/    # Page components
│   └── app.py    # Application entry point
└── deploy/
```

## Development

Run the development server:

```bash
uv run python app/app.py
```

Application available at http://localhost:8050
