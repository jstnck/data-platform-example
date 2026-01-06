import logging
import os

import mlflow
import numpy as np
import polars as pl
from dagster_pipes import open_dagster_pipes
from data import create_training_data, get_played_games
from mlflow import ActiveRun
from mlflow.models import infer_signature
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# MLflow tracking server - defaults to local dev server, override with env var
MLFLOW_TRACKING_URI: str = os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:8080")
mlflow.set_tracking_uri(uri=MLFLOW_TRACKING_URI)

# percentage of total dataset used for testing model
TEST_SIZE: float = float(os.getenv("TEST_SIZE", "0.2"))
EXPERIMENT_NAME: str = os.getenv("EXPERIMENT_NAME", "game-winner-logit")


def create_train_test_data(
        y_played: np.ndarray, X_played: pl.DataFrame, test_size: float=TEST_SIZE
    ) -> tuple[pl.DataFrame, pl.DataFrame, np.ndarray, np.ndarray]:

    X_train, X_test, y_train, y_test = train_test_split(
        X_played,
        y_played,
        test_size=test_size,
        random_state=42
        )

    return X_train, X_test, y_train, y_test

def eval_metrics(actual: np.ndarray, pred: np.ndarray) -> tuple[np.float64, np.float64, np.float64]:
    """Calculate model prediction metrics"""
    rmse = np.sqrt(mean_squared_error(actual, pred))
    mae = mean_absolute_error(actual, pred)
    r2 = r2_score(actual, pred)
    return rmse, mae, r2

def log_experiment_metadata(data: pl.DataFrame, model, run: ActiveRun) -> None:
    """Log dataset metadata and parameters"""
    # Data info
    mlflow.log_param("data_version", data["data_version"][0])
    mlflow.log_param("data_nrows", len(data))
    mlflow.log_param("test_size", TEST_SIZE)

    # Run info
    mlflow.log_param("run_timestamp", run.info.start_time)

    # Model info
    mlflow.log_param("coefficients", model.coef_.tolist())


def main():
    with open_dagster_pipes() as context:
        # Load and split data
        played_games = get_played_games()
        y_played, X_played = create_training_data(played_games)
        X_train, X_test, y_train, y_test = create_train_test_data(y_played, X_played)
        context.log.info(f"Train/test split: {len(X_train)} training samples, {len(X_test)} test samples")

        exp = mlflow.set_experiment(experiment_name=EXPERIMENT_NAME)
        with mlflow.start_run(experiment_id=exp.experiment_id) as run:

            # Create and train model
            context.log.info("Training LogisticRegression model")
            model = LogisticRegression()
            model.fit(X_train, y_train)
            context.log.info("Model training complete")

            # Make predictions
            y_pred = model.predict(X_test)

            # Evaluate predictions
            rmse, mae, r2 = eval_metrics(y_test, y_pred)
            context.log.info(f"Model metrics - RMSE: {rmse:.4f}, MAE: {mae:.4f}, R2: {r2:.4f}")

            # Model Signature
            signature = infer_signature(X_train.to_pandas(), y_pred)

            # log dataset, run info, params
            log_experiment_metadata(played_games, model, run)

            # log metrics
            mlflow.log_metric("rmse", rmse)
            mlflow.log_metric("r2", r2)
            mlflow.log_metric("mae", mae)

            # log model
            mlflow.sklearn.log_model(
                model,
                "game-winner-logit",
                signature=signature
            )
            context.log.info("Model logged to mlflow")

            #TODO: model evaluation criteria before registering

            mlflow.register_model(
                f"runs:/{run.info.run_id}/game-winner-logit",
                "game_winner_model"
            )
            context.log.info("Model registered to mlflow")
            context.log.info(f"Model training and registration complete under run ID {run.info.run_id}")
            context.report_asset_materialization(
                metadata={
                    "mlflow_run_id": run.info.run_id,
                    "mlflow_experiment_id": exp.experiment_id,
                    "rmse": rmse,
                    "mae": mae,
                    "r2": r2,
                    "num_training_samples": len(X_train),
                    "num_test_samples": len(X_test),
                }
            )


if __name__ == "__main__":
    main()
