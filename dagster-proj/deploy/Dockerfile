FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

# Install git (required by dagster-dbt) and uv
RUN apt-get update && \
    apt-get install -y --no-install-recommends git && \
    rm -rf /var/lib/apt/lists/*

RUN pip install --upgrade pip && pip install uv

# Copy dependency files and export locked versions
COPY dagster-proj/pyproject.toml dagster-proj/uv.lock /dagster-proj/
WORKDIR /dagster-proj
RUN uv export --frozen --no-hashes > requirements.txt

# Install dependencies system-wide from locked versions
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY dbt-proj /dbt-proj/
COPY dagster-proj /dagster-proj/

# generate manifest.json
WORKDIR /dbt-proj/dbt_dwh
RUN MOTHERDUCK_TOKEN=1 dbt parse

WORKDIR /dagster-proj/

EXPOSE 3030
