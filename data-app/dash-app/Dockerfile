FROM python:3.12-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy dependency files and application code
COPY pyproject.toml uv.lock ./
COPY app ./app

# Install dependencies to system python
RUN uv pip install --system --no-cache .

# Expose port
EXPOSE 8050

# Run Dash app
CMD ["python", "-m", "app.app"]
