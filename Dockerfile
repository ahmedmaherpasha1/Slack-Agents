FROM python:3.12-slim

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Python deps
COPY pyproject.toml ./
RUN pip install --no-cache-dir '.[redis]'

# Application code
COPY marketing_manager/ ./marketing_manager/
COPY tests/ ./tests/

# Output volume mount point
VOLUME /app/marketing_manager/output

EXPOSE 8000

# Default: run ADK web UI
CMD ["adk", "web", "--host", "0.0.0.0", "--port", "8000"]
