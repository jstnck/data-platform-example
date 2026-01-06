# Analytics/ML Data Platform Example

This repo contains code for building and deploying a data platform for small to medium sized analytics, (traditional) machine learning, AI, or business intelligence projects. It can host multiple projects, or single data/ai products on the platform. 

The technology stack for the data platform is:

1. [Dagster](https://www.dagster.io) for data pipeline orchestration
2. A centralized cloud data warehouse (in this case, [Motherduck](https://www.motherduck.com))
3. [dbt](https://www.getdbt.com/) to build data models and transformations
4. [MLFlow](https://mlflow.org/) and [FastAPI](https://fastapi.tiangolo.com/) for ML Ops and model serving
5. [Dash](https://dash.plotly.com/) for data and AI apps

The project is currently running an example project for Sports Analytics, ingesting NBA data via an external API. The current data models support structured and semi structured text data. Future improvements will include support for unstructured data (images, video, documents, etc).

## Infrastructure
This technology stack is designed to run in a containerized environment. There are kubernetes deployment files for each technology. There is a separate (private) repo containing k8s infrastructure where this data platform in is deployed.

## CI/CD

There are Github Actions files that run unit tests, linting, type checking, and automated deployment to the cluster. 

## Documentation

Each folder in the repo contains its own technology-specific README. 

## Local Development

Taken together, this platform runs on any Kubernetes environment, with the Datawarehouse being a managed service by [Motherduck](https://www.motherduck.com).

Individual components can be run locally in a dev environment, for example by cloning the repo, navigating to the specific folder and running 'dagster dev' or 'dbt build ...' with the correct environment variables set.
