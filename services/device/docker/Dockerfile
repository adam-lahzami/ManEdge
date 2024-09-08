FROM python:3.13-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    POETRY_VERSION=1.8.3 \
    POETRY_VIRTUALENVS_CREATE=false

# Install dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl && \
    pip install --no-cache-dir poetry==$POETRY_VERSION && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Copy dependency files first
COPY ../pyproject.toml poetry.lock ./

RUN poetry install --no-root --no-interaction --no-ansi

COPY .. .

EXPOSE 8000

CMD ["poetry", "run", "device", "--env", "docker", "start", "--host", "0.0.0.0", "--port", "8000"]
