import os

import dagster as dg
from dagster_k8s import PipesK8sClient


# Shared K8s configuration for ML jobs
ML_IMAGE = f"jstnck/sports-analytics:ai-ml-{os.getenv('AI_ML_IMAGE_TAG', 'latest')}"
ML_NAMESPACE = "ml-workloads"

ML_POD_SPEC = {
    "restartPolicy": "Never",
    "imagePullSecrets": [{"name": "dockerhub-creds"}],
    "containers": [
        {
            "imagePullPolicy": "Always",
            "env": [
                {
                    "name": "AWS_ACCESS_KEY_ID",
                    "valueFrom": {
                        "secretKeyRef": {
                            "name": "s3-credentials",
                            "key": "access-key"
                        }
                    }
                },
                {
                    "name": "AWS_SECRET_ACCESS_KEY",
                    "valueFrom": {
                        "secretKeyRef": {
                            "name": "s3-credentials",
                            "key": "secret-key"
                        }
                    }
                }
            ],
            "envFrom": [
                {"configMapRef": {"name": "ai-ml-config"}},
                {"secretRef": {"name": "motherduck-token"}},
            ],
            "resources": {
                "requests": {"cpu": "250m", "memory": "512Mi"},
                "limits": {"cpu": "1000m", "memory": "1Gi"},
            },
        }
    ],
}

ML_JOB_EXTRAS = {
    "spec": {
        "ttlSecondsAfterFinished": 86400,  # Clean up after 24 hours
        "backoffLimit": 0,  # Don't retry on failure
    }
}


@dg.asset(
    description="Train win prediction logistic regression model using MLflow",
    compute_kind="kubernetes",
    group_name="ml_models",
    key_prefix="ml_models",
    deps=[
        dg.AssetKey(["dwh", "fct_team_boxscores"]),
        dg.AssetKey(["dmt", "dmt_schedule"]),
    ],
)
def ml_train_game_winner(
    context: dg.AssetExecutionContext,
    pipes_k8s_client: PipesK8sClient,
) -> dg.MaterializeResult:
    """
    Launches ML training job in Kubernetes using dagster_pipes.
    The ai-ml container runs independently and reports progress back to Dagster.
    """
    return pipes_k8s_client.run(
        context=context,
        image=ML_IMAGE,
        command=["python", "models/game_winner/train.py"],
        namespace=ML_NAMESPACE,
        base_pod_spec=ML_POD_SPEC,
        extras=ML_JOB_EXTRAS,
    ).get_materialize_result()


@dg.asset(
    description="Generate win predictions for all games using trained model",
    compute_kind="kubernetes",
    group_name="ml_models",
    key_prefix="ml_models",
    deps=[
        dg.AssetKey(["ml_train_game_winner"]),
        dg.AssetKey(["dmt", "dmt_team_per_game_stats"]),
        dg.AssetKey(["dmt", "dmt_opponent_per_game_stats"]),
        dg.AssetKey(["dwh", "fct_team_boxscores"]),
        dg.AssetKey(["dmt", "dmt_schedule"]),
    ],
)
def ml_predict_game_winner(
    context: dg.AssetExecutionContext,
    pipes_k8s_client: PipesK8sClient,
) -> dg.MaterializeResult:
    """
    Generates win predictions for all games (historical + future).
    Writes predictions to MotherDuck raw.ml_win_predictions table.
    """
    return pipes_k8s_client.run(
        context=context,
        image=ML_IMAGE,
        command=["python", "models/game_winner/predict.py"],
        namespace=ML_NAMESPACE,
        base_pod_spec=ML_POD_SPEC,
        extras=ML_JOB_EXTRAS,
    ).get_materialize_result()


@dg.definitions
def ml_assets() -> dg.Definitions:
    return dg.Definitions(
        assets=[ml_train_game_winner, ml_predict_game_winner],
    )
