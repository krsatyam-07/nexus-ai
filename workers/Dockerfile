FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y gcc libpq-dev && rm -rf /var/lib/apt/lists/*
RUN pip install uv
COPY ../backend/pyproject.toml /app/backend/
RUN cd /app/backend && uv sync --no-dev
COPY ../backend /app/backend
COPY worker.py /app/
ENV PYTHONPATH=/app/backend
CMD ["python", "worker.py"]
