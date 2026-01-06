# Dagster Pipeline Orchestration

A data pipeline orchestration project built with Dagster for managing data ingestion, transformation, and machine learning workloads.

## Architecture

### Pipeline Orchestration
This project uses [Dagster](https://dagster.io/) as the orchestration framework, providing:
- Asset-based data pipeline definitions
- Dependency management across ingestion, transformation, and ML stages
- Partitioned assets for incremental processing
- Scheduled and sensor-based execution

### Data Ingestion
Data ingestion is handled by [dlt](https://dlthub.com/) (data load tool), which:
- Extracts data from REST APIs
- Handles incremental loading with state management
- Writes to DuckDB/MotherDuck storage

### Data Transformation
Transformations are managed through [dbt](https://www.getdbt.com/) integration:
- Incremental models for efficient data processing
- Tests and data quality checks
- Staging and mart layer organization

### Machine Learning Workloads
ML jobs execute in isolated Kubernetes pods via Dagster Pipes:
- Custom container images with ML dependencies
- Resource-managed execution (CPU/memory limits)
- Integration with S3 for model artifacts
- Access to transformed data from DuckDB

## Project Structure

```
dagster-proj/
├── src/dagster_proj/
│   ├── definitions.py          # Main Dagster definitions entry point
│   └── defs/
│       ├── assets/             # Asset definitions
│       │   ├── dlt.py          # Data ingestion assets
│       │   ├── dbt.py          # dbt transformation assets
│       │   └── ml.py           # ML workload assets
│       ├── resources.py        # Shared resources (APIs, databases)
│       ├── schedules.py        # Scheduled executions
│       └── sensors.py          # Event-driven triggers
├── deploy/                     # Kubernetes deployment configuration
└── tests/                      # Unit tests
```

## Development

### Local Development

Run the Dagster development server:

```bash
dagster dev
```

This starts the Dagster UI at http://localhost:3000 with hot-reloading enabled.

### Testing

Run the test suite:

```bash
pytest
```

## Deployment

### Building the Container Image

Build and push the Docker image from the `deploy/` directory:

```bash
cd deploy/
./build.sh
```

The build script creates a container image with all dependencies and pushes to the configured registry.

### Kubernetes Deployment

Deploy to Kubernetes using the official Dagster Helm chart:

```bash
helm upgrade -n dagster-prod --install dagster-prod dagster/dagster \
  -f deploy/values.yaml \
  -f deploy/values-prod.yaml
```

The deployment includes:
- External PostgreSQL database for run metadata
- Kubernetes run launcher for isolated job execution
- Secrets for database credentials and API tokens
- Separate configurations for production (`values-prod.yaml`) and QA (`values-qa.yaml`) environments

## Operational Considerations

### Partitioned Assets
Assets are partitioned by date to enable:
- Efficient backfills for historical date ranges
- Incremental processing of new data
- Parallel execution of independent partitions

### Incremental dbt Models
dbt staging models use incremental materialization to process only new records on subsequent runs. Use the `full_refresh` tag when materializing dbt assets to rebuild from scratch.

### Testing Strategy
The `dbt_dwh_tests` asset should be materialized separately after data loads complete to validate data quality across the warehouse.
