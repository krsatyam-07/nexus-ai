FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install uv
COPY backend/pyproject.toml ./backend/
COPY backend/app ./backend/app
RUN cd backend && uv sync --no-dev
COPY workers/worker.py .
ENV PYTHONPATH=/app/backend
CMD ["uv", "run", "--project", "/app/backend", "python", "worker.py"]