# NexusAI

**Enterprise Multi-Agent Knowledge, Automation & Evaluation Platform**

> Built in 3–4 days as a hands-on portfolio project.  
> All AWS resources are terminated after completion. Code is pushed to GitHub as a public portfolio artifact.

---

## What is NexusAI?

NexusAI is a production-oriented, publicly accessible AI platform that lets users:

- Chat with foundation models (Amazon Bedrock / Claude) through a React interface
- Upload documents (PDF, DOCX, TXT) and create searchable knowledge bases
- Ask grounded questions using Retrieval-Augmented Generation (RAG)
- Trigger multi-agent document analysis workflows
- Connect agents to controlled tools via Model Context Protocol (MCP)
- Evaluate AI response quality automatically with DeepEval
- Monitor agent execution, token usage, latency, and estimated cost

### Primary Use Case

A user uploads architecture documents and asks:

> *"Analyze these documents, identify security risks, recommend improvements, and generate a report with evidence."*

NexusAI routes the request through five specialized agents:

```
Planner → Research → Analysis → Verification → Report
```

Each agent retrieves document evidence from pgvector and passes structured output to the next. The final deliverable is a citation-backed report stored in S3 and rendered in the React UI.

---

## Technology Stack

### Core Stack

| Category | Technology |
|---|---|
| Cloud | Amazon Web Services |
| Language | Python 3.12 |
| Backend | FastAPI |
| Frontend | React + TypeScript + Vite |
| Foundation Models | Amazon Bedrock — Claude Haiku 4.5 |
| Embeddings | Amazon Bedrock Titan Embeddings V2 |
| Agent Orchestration | LangGraph |
| RAG Framework | LangChain + Custom Python |
| Vector Database | PostgreSQL + pgvector |
| Application Database | PostgreSQL |
| MCP | Official MCP Python SDK |
| AI Evaluation | DeepEval + pytest |
| AI Observability | Langfuse |
| Authentication | Amazon Cognito (OAuth 2.0 + PKCE) |
| Workflow Orchestration | AWS Step Functions + SQS |
| Infrastructure as Code | Terraform |
| CI/CD | GitHub Actions |
| Monitoring | CloudWatch + Prometheus + Grafana + OpenTelemetry |

### Supporting Tools

| Component | Technology |
|---|---|
| ORM | SQLAlchemy 2.x |
| Migrations | Alembic |
| API Validation | Pydantic v2 |
| AWS SDK | Boto3 |
| Dependency Management | uv |
| Linting | Ruff |
| Type Checking | mypy |
| Container Registry | Amazon ECR |
| Secrets | AWS Secrets Manager |
| Reverse Proxy (EC2) | Caddy (auto HTTPS via Let's Encrypt) |
| Reverse Proxy (K8s) | Nginx Ingress Controller |
| Kubernetes Packaging | Helm |
| GitOps | Argo CD |
| Document Parsing | PyMuPDF, python-docx |
| Frontend State | TanStack Query |
| Frontend UI | Tailwind CSS + shadcn/ui |
| Frontend Testing | Vitest + Playwright |
| Image Scanning | Trivy |

---

## System Architecture

```
                            INTERNET
                                |
                                v
                         React Frontend
                      TypeScript + Vite + shadcn/ui
                                |
                                v
                         Amazon Cognito
                       (OAuth 2.0 + PKCE)
                                |
                                v
                   Application Load Balancer (ALB)
                                |
                                v
                     Caddy (EC2) / Nginx Ingress (k3s)
                                |
                                v
                            FastAPI
                                |
           +--------------------+--------------------+
           |                    |                    |
           v                    v                    v
     Project APIs           RAG APIs           Agent APIs
     /projects              /rag/query          /agents/run
     /users                 /documents          /workflows
           |                    |                    |
           |                    v                    v
           |               RAG Engine           LangGraph
           |            (LangChain +           (Stateful Graph)
           |             pgvector)                   |
           |                    |        +-----------+-----------+
           |                    |        |     |     |     |     |
           |                    |        v     v     v     v     v
           |                    |     Planner Rsrch Anlys Verfy  Rprt
           |                    |        |     |     |     |     |
           |                    |        +-----------+-----------+
           |                    |                    |
           |                    |                    v
           |                    |              MCP Client
           |                    |                    |
           |                    |              MCP Server
           |                    |      (search_kb / list_docs / get_doc)
           |                    |
           +--------------------+--------------------+
                                |
               +----------------+----------------+
               |                |                |
               v                v                v
           PostgreSQL            S3          Amazon Bedrock
           + pgvector      (docs/reports)   Claude + Titan
               |
               v
        AWS Step Functions
          + SQS Queue
               |
               v
         nexusai-worker-sqs
      (ingestion / eval jobs)
               |
               v
       Evaluation Framework
         (DeepEval + pytest)
               |
               v
            Langfuse
      (LLM traces + AI metrics)
               |
               v
     Prometheus + Grafana
    (infra + app dashboards)
```

### Key Architecture Decisions

| Decision | Choice | Reason |
|---|---|---|
| Kubernetes | k3s multi-node: 1 control plane + 2 workers on EC2 | Low cost (~$5/day), no $70/month EKS fee, great for learning |
| Database | PostgreSQL in Docker → RDS pgvector upgrade path | Start simple, upgrade for production reliability |
| Worker trigger | SQS queue (Step Functions → SQS → worker polls) | Decouples orchestration from container lifecycle |
| Reverse proxy (EC2) | Caddy | Zero-config auto HTTPS with Let's Encrypt |
| Reverse proxy (K8s) | Nginx Ingress | Standard, Helm-installable K8s ingress |
| MCP authorization | Server-side JWT context only | LLM never dictates which project_id to operate on |
| Bedrock model | Claude Haiku 4.5 | Current supported Haiku model for development |
| CI/CD AWS auth | GitHub OIDC | No long-lived AWS keys stored in GitHub Secrets |
| EC2 AWS auth | IAM Instance Profile | No credentials on disk |

---

## Application Modules

### Module 1 — Identity & Project Management
- Cognito user registration, login, logout
- Project creation, deletion, membership
- Role-based access: Admin / Owner / Member / Viewer
- Audit event logging

### Module 2 — GenAI Chat
- Bedrock model invocation (Claude)
- Conversation history
- Server-Sent Events (SSE) streaming
- Token usage + latency tracking

### Module 3 — RAG Knowledge Base
- Upload PDF / DOCX / TXT → S3
- Text extraction (PyMuPDF, python-docx)
- Fixed-size chunking with overlap
- Titan Embeddings → pgvector storage
- Semantic vector search + metadata filtering + source citations

### Module 4 — Multi-Agent Workflow
- LangGraph orchestrates 5 specialized agents
- Planner → Research → Analysis → Verification → Report
- Shared typed state passed between agents
- MCP tools for authorized knowledge base access
- Results stored in S3; downloadable from UI

### Module 5 — AI Evaluation
- DeepEval: retrieval recall, faithfulness, answer correctness
- pytest: deterministic unit + integration tests
- Evaluation datasets in `evaluations/datasets/`
- CI quality gate: fail build if eval score drops

### Module 6 — Observability
- Langfuse: LLM traces, token counts, latency per agent
- Prometheus: request count, error rate, duration
- Grafana: dashboards for API + AI + infra
- OpenTelemetry: distributed tracing across services
- CloudWatch: EC2/k3s logs + cost alarms

---

## Repository Structure

```
nexus-ai/
│
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI routers (projects, chat, rag, agents)
│   │   ├── agents/           # LangGraph agent nodes + graph definitions
│   │   ├── auth/             # Cognito JWT validation middleware
│   │   ├── core/             # Config (pydantic-settings), logging, middleware
│   │   ├── db/               # SQLAlchemy engine, session, base
│   │   ├── models/           # ORM table models
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # Bedrock, S3, Cognito, SQS clients
│   │   ├── rag/              # Ingest pipeline + retrieval + reranking
│   │   ├── mcp/              # MCP server + client integration
│   │   ├── workflows/        # Step Functions state machine definitions
│   │   └── main.py           # FastAPI app entry point
│   ├── tests/
│   │   ├── unit/
│   │   └── integration/
│   ├── Dockerfile
│   └── pyproject.toml
│
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI components (shadcn/ui)
│   │   ├── pages/            # Route-level page components
│   │   ├── hooks/            # Custom React hooks
│   │   ├── services/         # Axios API client + TanStack Query hooks
│   │   ├── types/            # TypeScript interfaces
│   │   └── App.tsx
│   ├── Dockerfile
│   └── package.json
│
├── workers/                  # SQS consumer workers (ingestion, eval)
├── mcp-server/               # Standalone MCP server process
│
├── evaluations/
│   ├── datasets/
│   │   ├── rag_questions.jsonl
│   │   ├── agent_tool_calls.jsonl
│   │   └── security_cases.jsonl
│   ├── runners/
│   └── reports/
│
├── infrastructure/
│   ├── terraform/
│   │   ├── environments/
│   │   │   ├── dev/          # Dev tfvars + backend config
│   │   │   └── prod/
│   │   └── modules/
│   │       ├── vpc/
│   │       ├── security-groups/
│   │       ├── ec2/
│   │       ├── iam/
│   │       ├── s3/
│   │       ├── ecr/
│   │       ├── cognito/
│   │       ├── step-functions/
│   │       └── monitoring/
│   ├── docker/
│   │   └── docker-compose.yml
│   └── kubernetes/
│       ├── base/             # Raw K8s manifests
│       ├── helm/             # Helm chart: charts/nexus-ai/
│       └── argocd/           # Argo CD Application manifests
│
├── .github/
│   └── workflows/
│       ├── pr.yml            # Lint + test on every PR
│       └── deploy.yml        # Build → ECR → deploy on merge to main
│
├── docs/
│   ├── architecture/
│   ├── api/                  # Exported OpenAPI JSON
│   ├── decisions/            # Architecture Decision Records (ADRs)
│   └── runbooks/
│
├── docker-compose.yml        # Local dev: all services
├── NexusAI.md                # This file — project overview
├── DEPLOYMENT.md             # Step-by-step deployment guide
├── README.md
└── .gitignore
```

---

## Resource Naming Convention

- **AWS resources:** `NexusAI-<env>-<service>-<name>` (e.g. `NexusAI-dev-ec2-AppServer`, `NexusAI-dev-iam-EC2Role`, `NexusAI-dev-sqs-IngestionJobs`, `NexusAI-dev-cognito-UserPool`, `NexusAI-dev-secrets-DBPassword`)
- **Lowercase-required services** (S3, ECR, Cognito domain): `nexusai-<name>` (e.g. `nexusai-documents-<acct>`, `nexusai-backend-api`, `nexusai-tfstate`)
- **Kubernetes objects:** `nexusai-<service>-<name>` (e.g. `nexusai-backend-api`, `nexusai-db-postgres`, `nexusai-secret-credentials`, `nexusai-ingress-nginx`, namespace `nexusai`)
- **Terraform module labels:** `nexusai-module-<service>-<name>` (e.g. `nexusai-module-s3-documentstore`)

---

## AWS Services Used

| Service | Purpose | Cost (3–4 days) |
|---|---|---|
| EC2 t3.medium x1 | Docker Compose dev server | ~$1 |
| EC2 t3.medium x3 | k3s cluster (control + 2 workers) | ~$3–4 |
| Amazon Bedrock | Claude LLM + Titan Embeddings | ~$1–3 (pay-per-token) |
| S3 | Documents, reports, artifacts | < $0.50 |
| ECR | Docker image registry | < $0.50 |
| Amazon Cognito | User authentication | Free tier |
| Step Functions | Workflow orchestration | Pay-per-transition, < $1 |
| SQS | Worker job queue | Free tier |
| Secrets Manager | DB password, API keys | < $0.50 |
| CloudWatch | Logs, metrics, alarms | Free tier + < $1 |
| VPC + ALB | Networking + load balancing | ~$0.50 |
| IAM | Roles, OIDC provider | Free |
| AWS Budgets | Cost alerts | Free |
| **Total** | | **~$10–15** |

> Use **Claude Haiku 4.5** for development and demos.

---

## Security Model

| Area | Implementation |
|---|---|
| Frontend auth | Cognito OAuth 2.0 Authorization Code + PKCE |
| API auth | FastAPI validates Cognito JWT on every request |
| MCP auth | project_id sourced from server-side JWT, never LLM output |
| CI/CD AWS auth | GitHub OIDC — no stored long-lived AWS keys |
| EC2 AWS auth | IAM Instance Profile — no credentials on disk |
| K8s AWS auth | IAM roles bound to k3s ServiceAccount |
| Secrets | AWS Secrets Manager — never hardcoded |
| Database | Private subnet, no public port |
| File uploads | S3 presigned URLs, 50 MB limit, extension whitelist |
| Agent limits | Max steps, max tool calls, per-agent timeout |
| Bedrock limits | FastAPI rate limit middleware + AWS Budgets alarm |
| Prompt injection | Input validation + structured output validation |

---

## 3–4 Day Execution Plan

| Day | Focus | Deliverables |
|---|---|---|
| **Day 1** | Foundation + FastAPI + RAG | Repo, AWS IAM/Bedrock/S3/Cognito setup, FastAPI with chat + RAG endpoints, pgvector seeded, React chat UI, Docker Compose local |
| **Day 2** | Agents + EC2 Deploy + CI/CD | LangGraph 5-agent workflow, MCP server, EC2 Docker Compose deploy, GitHub Actions pipeline, ECR images |
| **Day 3** | k3s Kubernetes | 3-node k3s cluster, Helm chart, Nginx Ingress, ALB, Argo CD, Step Functions + SQS worker |
| **Day 4** | Eval + Observability + Teardown | DeepEval suite, Langfuse traces, Grafana dashboard, final demo, `terraform destroy`, git push |

---

## Definition of Done

A phase is complete when:

- [ ] Feature works end-to-end
- [ ] `pytest` and `vitest` pass
- [ ] FastAPI `/docs` reflects current API
- [ ] No secrets hardcoded anywhere
- [ ] Logs and metrics are visible
- [ ] Code committed to Git

For AI features, additionally:

- [ ] Evaluation dataset exists in `evaluations/datasets/`
- [ ] Baseline evaluation results recorded
- [ ] Failure cases tested

---

## Final Portfolio Artifacts (Post-Teardown)

After all AWS resources are destroyed, the GitHub repo contains:

| Artifact | Location |
|---|---|
| Full application source | `backend/`, `frontend/`, `workers/`, `mcp-server/` |
| Terraform modules | `infrastructure/terraform/` |
| Helm charts | `infrastructure/kubernetes/helm/` |
| Argo CD manifests | `infrastructure/kubernetes/argocd/` |
| GitHub Actions workflows | `.github/workflows/` |
| Evaluation datasets + results | `evaluations/` |
| Architecture docs + ADRs | `docs/` |
| Exported OpenAPI spec | `docs/api/openapi.json` |
| Project overview | `NexusAI.md` |
| Deployment guide | `DEPLOYMENT.md` |
| README + demo screenshots | `README.md` |
