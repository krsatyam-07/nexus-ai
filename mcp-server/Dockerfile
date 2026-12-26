FROM python:3.12-slim
WORKDIR /app
RUN pip install mcp httpx
COPY server.py .
EXPOSE 8001
CMD ["python", "server.py"]
