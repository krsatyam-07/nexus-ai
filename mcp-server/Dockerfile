FROM python:3.12-slim
WORKDIR /app
RUN pip install "mcp<2" httpx
COPY server.py .
CMD ["python", "server.py"]