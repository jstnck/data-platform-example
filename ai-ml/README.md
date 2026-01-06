# Machine Learning Workloads

Container-based machine learning workloads orchestrated through Dagster and tracked with MLflow.

## Architecture

This module contains ML model code that executes in isolated Kubernetes pods. Jobs are launched by Dagster using the Pipes protocol, enabling:

- Isolated execution environments with ML-specific dependencies
- Integration with upstream data pipelines through DuckDB/MotherDuck
- Experiment tracking and model versioning via MLflow
- Resource management at the pod level

### Technology Stack

- **Orchestration**: Dagster Pipes for job execution and metadata reporting
- **ML Framework**: scikit-learn for model training
- **Data Processing**: Polars for efficient DataFrame operations
- **Data Source**: DuckDB/MotherDuck for querying transformed data
- **Experiment Tracking**: MLflow for experiment logging, model registry, and artifact storage
- **Deployment**: Kubernetes for isolated job execution with configurable resources

### Project Structure

```
ai-ml/
├── models/
│   └── game_winner/       # Binary classification model
│       ├── data.py        # Data loading and feature engineering
│       ├── train.py       # Model training and registration
│       └── predict.py     # Batch inference and scoring
├── deploy/
│   └── ai-ml-config.yml   # Kubernetes ConfigMap for runtime configuration
├── tests/                 # Unit tests
└── Dockerfile             # Container image definition
```

## ML Workflow

### 1. Exploration
*In progress*

Data exploration and feature engineering analysis to identify predictive signals and inform model design.

### 2. Training
Model training jobs read transformed data from the data warehouse, perform train/test splits, and fit models. Training metrics and model artifacts are logged to MLflow, and models meeting performance criteria are registered to the model registry.

Implementation: `models/game_winner/train.py`

### 3. Evaluation
*Planned*

Dedicated evaluation pipeline for systematic model testing across multiple metrics and data segments before promotion to production.

### 4. Prediction
Batch inference jobs load registered models from MLflow and generate predictions for both historical and future observations. Predictions are written back to the data warehouse for downstream consumption.

Implementation: `models/game_winner/predict.py`

### 5. Monitoring
*Planned*

Production monitoring for model performance degradation, data drift, and prediction distribution shifts.

## Testing

Run the test suite:

```bash
uv run pytest
```

## Deployment

ML jobs are deployed as Kubernetes Jobs triggered by Dagster. Container images are built and pushed to the registry via GitHub Actions.

Runtime configuration is managed through the `ai-ml-config` ConfigMap in the `ml-workloads` namespace.
