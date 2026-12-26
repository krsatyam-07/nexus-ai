# NexusAI

Enterprise Multi-Agent Knowledge, Automation & Evaluation Platform

Built with FastAPI · LangGraph · Amazon Bedrock · pgvector · React · k3s Kubernetes · GitHub Actions

---

## Quick Start (Local)

```bash
# 1. Clone
git clone https://github.com/<your-username>/nexus-ai.git
cd nexus-ai

# 2. Configure environment
cp .env.example .env
# Fill in AWS credentials and Cognito/S3/SQS values

# 3. Start all services
docker compose up --build

# 4. Run DB migrations
docker compose exec backend alembic upgrade head

# 5. Open the app
open http://localhost:3000        # React frontend
open http://localhost:8000/docs   # FastAPI Swagger UI
```

## Architecture

See [NexusAI.md](./NexusAI.md) for full architecture and stack details.

## Deployment

See [DEPLOYMENT.md](./DEPLOYMENT.md) for step-by-step deployment guide:
- Phase 1: AWS Foundation (IAM, S3, ECR, Cognito, SQS)
- Phase 2: Local Docker Compose
- Phase 3: EC2 + Docker + Caddy
- Phase 4: GitHub Actions CI/CD
- Phase 5: k3s Kubernetes (3-node cluster)
- Phase 6: Observability (Prometheus, Grafana, Langfuse)
- Phase 7: Teardown & Cleanup

## Project Structure

```
nexus-ai/
├── backend/          FastAPI application
├── frontend/         React + TypeScript + Vite
├── workers/          SQS consumer workers
├── mcp-server/       MCP server
├── evaluations/      DeepEval test suites
├── infrastructure/   Terraform + Helm + K8s manifests
└── .github/          GitHub Actions workflows
```

## Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, LangGraph, LangChain |
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui |
| AI | Amazon Bedrock (Claude 3 Haiku/Sonnet, Titan Embeddings) |
| Database | PostgreSQL 16 + pgvector |
| Auth | Amazon Cognito (OAuth 2.0 + PKCE) |
| DevOps | Docker, GitHub Actions, Terraform, k3s, Helm, Argo CD |
| Observability | Langfuse, Prometheus, Grafana, OpenTelemetry, CloudWatch |
