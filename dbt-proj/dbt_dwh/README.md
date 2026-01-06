# Sports Analytics dbt Project

## Project Structure

This dbt project follows a 4-layer architecture:

### 1. Raw (`sources.yml`)
- Source tables in MotherDuck database
- Data loaded from external systems (ESPN API, ML models, etc.)
- Located in `raw` schema

### 2. Staging (`models/stg/`)
- Light transformations on raw data
- Type casting, column renaming, basic cleaning
- One staging model per source table
- Materialized as tables

### 3. DWH (`models/dwh/`)
- Core dimensional models (facts and dimensions)
- `dim_*` - Dimension tables (teams, players, rosters)
- `fct_*` - Fact tables (games, stats, schedules)
- Business logic and joins
- Materialized as tables

### 4. DMT (`models/dmt/`)
- Data mart layer for analytics and reporting
- Pre-aggregated views optimized for consumption
- Feature engineering for ML
- Materialized as views in `dmt` schema

## Environment

**Database:** MotherDuck (DuckDB cloud)
- `dev` - Development environment
- `qa` - QA environment
- `prod` - Production environment

For local development, set the `MOTHERDUCK_TOKEN` environment variable.

## Running dbt

```bash
# Run all models
uv run dbt run

# Run specific model
uv run dbt run -s model_name

# Run tests
uv run dbt test
```

## Linting

SQLFluff is configured to enforce SQL style conventions:
- Use `::` operator for type casting (not `cast()`)
- Follow dbt best practices
- Maintain consistent formatting

```bash
# Lint models
uv run sqlfluff lint models/

# Fix linting issues
uv run sqlfluff fix models/
```
