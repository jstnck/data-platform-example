FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Install dependencies only (cached layer)
COPY pyproject.toml uv.lock .
RUN uv export --frozen --no-hashes -o requirements.txt && \
    uv pip install --system -r requirements.txt


# Copy dependency files and export locked versions
COPY . .

CMD ["python", "models/game_winner/train.py"]
