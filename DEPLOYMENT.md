# NexusAI — Deployment Guide

Step-by-step deployment guide covering all four phases:  
**Local Dev → EC2 + Docker → CI/CD → k3s Kubernetes**

> All commands are bash unless noted. Run AWS CLI commands from your local machine unless inside an EC2 session.

---

## Prerequisites

### Local Machine Requirements

```bash
# Verify these are installed before starting
aws --version          # AWS CLI v2
terraform --version    # >= 1.6
docker --version       # Docker Desktop or Docker Engine
kubectl version        # >= 1.28
helm version           # >= 3.13
git --version
node --version         # >= 20
python --version       # >= 3.12
uv --version           # pip install uv
```

### AWS Account Setup

```bash
# Configure AWS CLI with your credentials
aws configure
# AWS Access Key ID: <your-key>
# AWS Secret Access Key: <your-secret>
# Default region: us-east-1
# Default output format: json

# Verify identity
aws sts get-caller-identity

# Enable Amazon Bedrock model access (do this in AWS Console)
# Console → Bedrock → Model Access → Request access to:
#   - Anthropic Claude Haiku 4.5
#   - Anthropic 
#   - Amazon Titan Embeddings V2
```

---

## Phase 0 — Repository Setup

```bash
# Create GitHub repo (do this on github.com first), then:
git clone https://github.com/<your-username>/nexus-ai.git
cd nexus-ai

# Create folder structure
mkdir -p backend/app/{api,agents,auth,core,db,models,schemas,services,rag,mcp,workflows}
mkdir -p backend/tests/{unit,integration}
mkdir -p frontend/src/{components,pages,hooks,services,types}
mkdir -p workers mcp-server
mkdir -p evaluations/{datasets,runners,reports}
mkdir -p infrastructure/terraform/{environments/{dev,prod},modules/{vpc,security-groups,ec2,iam,s3,ecr,cognito,step-functions,monitoring}}
mkdir -p infrastructure/kubernetes/{base,helm/nexus-ai,argocd}
mkdir -p .github/workflows docs/{architecture,api,decisions,runbooks}

# Touch placeholder files so git tracks empty dirs
find . -type d -empty -not -path "./.git/*" -exec touch {}/.gitkeep \;

# Create .gitignore
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.pyc
.venv/
.env
*.egg-info/

# Node
node_modules/
dist/
out/

# Terraform
.terraform/
*.tfstate
*.tfstate.backup
.terraform.lock.hcl

# Docker
*.log

# IDE
.vscode/
.idea/

# Secrets — never commit these
*.pem
*.key
secrets/
EOF

# Initial commit
git add .
git commit -m "chore: initial repository scaffold"
git push origin main
```

---

## Phase 1 � AWS Foundation (Terraform)

All AWS resources are created by Terraform � no manual CLI steps. Modules wrap the
official `terraform-aws-modules` registry modules and enforce the
`NexusAI-<env>-<service>-<name>` naming convention + `Application = NexusAI` tag.

### Step 1.1 � One-Time Prereqs (Console/CLI)

Only these cannot be done inside Terraform:

```bash
export AWS_REGION=us-east-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# 1. Terraform state bucket (backend can't create its own bucket)
aws s3api create-bucket --bucket nexusai-tfstate --region $AWS_REGION
aws s3api put-bucket-versioning --bucket nexusai-tfstate \
  --versioning-configuration Status=Enabled

# 2. EC2 key pair (import or create; Terraform needs the name to exist)
aws ec2 create-key-pair --key-name NexusAI-dev-ec2-KeyPair \
  --query 'KeyMaterial' --output text > ~/.ssh/NexusAI-dev-ec2-KeyPair.pem
chmod 400 ~/.ssh/NexusAI-dev-ec2-KeyPair.pem

# 3. GitHub OIDC provider (one per account; the iam-role module trusts it)
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1

# 4. Bedrock model access � Console only:
#    Bedrock -> Model access -> enable Claude Haiku 4.5, ,
#    Titan Embeddings V2
```

### Step 1.2 � Fill `dev.auto.tfvars`

```bash
cd infrastructure/terraform/environments/dev
```

Edit `dev.auto.tfvars` � every value Terraform needs:

```hcl
aws_region     = "us-east-1"
environment    = "dev"
account_id     = "<your-account-id>"
s3_bucket      = "nexusai-documents-<account-id>"   # lowercase, globally unique
ami_id         = "<al2023-ami-id>"                  # see lookup command below
key_name       = "NexusAI-dev-ec2-KeyPair"
admin_cidr     = "<your-public-ip>/32"              # curl -s https://checkip.amazonaws.com
github_repo    = "<your-username>/nexus-ai"
alert_email    = "your@email.com"
budget_limit_usd = 20
```

```bash
# Find the latest Amazon Linux 2023 AMI for your region:
aws ec2 describe-images --owners amazon \
  --filters "Name=name,Values=al2023-ami-*-x86_64" "Name=state,Values=available" \
  --query 'sort_by(Images,&CreationDate)[-1].ImageId' --output text
```

### Step 1.3 � Apply

```bash
terraform init
terraform plan     # review: ~30 resources, all NexusAI-dev-* named
terraform apply
```

This creates, in dependency order:

| Module | Resources |
|---|---|
| vpc | VPC `NexusAI-dev-vpc-Main`, subnets, IGW, route tables |
| security-group | `NexusAI-dev-sg-App`, `NexusAI-dev-sg-K3s` |
| s3-bucket | `nexusai-documents-<acct>` (versioned, encrypted, blocked public) |
| sqs-queue | `NexusAI-dev-sqs-IngestionJobs` |
| ecr-repository | `nexusai-backend-api`, `nexusai-frontend-web`, `nexusai-worker-sqs`, `nexusai-mcp-server` |
| secrets-manager | `NexusAI-dev-secrets-DBPassword` (random 32-char) |
| iam-role | `NexusAI-dev-iam-EC2Role` + policy + `NexusAI-dev-iam-EC2InstanceProfile` + `NexusAI-dev-iam-GitHubActionsRole` |
| cognito-user-pool | `NexusAI-dev-cognito-UserPool` + `NexusAI-dev-cognito-WebClient` + domain `nexusai-<acct>` |
| ec2-instance | `NexusAI-dev-ec2-AppServer` (t3.medium, EIP, Docker preinstalled via user_data) |
| budgets-cloudwatch | `NexusAI-dev-budget-MonthlyCost` ($20 + email at 80%), `NexusAI-dev-sns-InfraAlerts`, `NexusAI-dev-cw-EC2HighCPU` |
| step-functions | `NexusAI-dev-sfn-DocumentIngestion` |

### Step 1.4 � Collect Outputs for `.env`

```bash
terraform output
```

Every value your `.env` needs is printed:

| Output | `.env` variable |
|---|---|
| `sqs_queue_url` | `SQS_QUEUE_URL` |
| `s3_bucket_name` | `S3_BUCKET` |
| `cognito_user_pool_id` | `COGNITO_USER_POOL_ID` |
| `cognito_client_id` | `COGNITO_CLIENT_ID` |
| `ecr_registry_url` | `ECR_REGISTRY` (GitHub secret) |
| `ec2_public_ip` | `EC2_HOST` (GitHub secret) |
| `github_actions_role_arn` | `AWS_ROLE_ARN` (GitHub secret) |

```bash
# DB password (kept out of outputs � pull from Secrets Manager when needed):
aws secretsmanager get-secret-value \
  --secret-id NexusAI-dev-secrets-DBPassword \
  --query SecretString --output text
```
## Phase 2 — Local Development (Docker Compose)

### Step 2.1 — Environment File

```bash
# Copy and fill in your values
cat > .env << EOF
# AWS
AWS_REGION=us-east-1
AWS_PROFILE=default

# Bedrock
BEDROCK_CHAT_MODEL=global.anthropic.claude-haiku-4-5-20251001-v1:0
BEDROCK_EMBEDDING_MODEL=amazon.titan-embed-text-v2:0

# Database
DATABASE_URL=postgresql+psycopg://nexus:nexus@localhost:5432/nexus

# S3
S3_BUCKET=${BUCKET_NAME}

# SQS
SQS_QUEUE_URL=${SQS_URL}

# Cognito
COGNITO_USER_POOL_ID=${USER_POOL_ID}
COGNITO_CLIENT_ID=${CLIENT_ID}
COGNITO_REGION=us-east-1

# Langfuse (self-hosted or cloud)
LANGFUSE_PUBLIC_KEY=pk-...
LANGFUSE_SECRET_KEY=sk-...
LANGFUSE_HOST=http://localhost:3001

# App
APP_ENV=development
LOG_LEVEL=INFO
EOF
```

### Step 2.2 — Docker Compose (Local)

The checked-in `docker-compose.yml` already includes everything below — no edits needed.
Key details worth noting:

- `./postgres/init.sql` is mounted into the db container — it runs `CREATE EXTENSION IF NOT EXISTS vector` on first boot, which enables pgvector automatically.
- `~/.aws` is mounted read-only into `backend` and `worker` containers so boto3 picks up your local AWS credentials/profile. Remove these mounts on EC2 (IAM instance profile is used instead).
- The backend `.venv` is protected with a volume mount so the `./backend:/app` bind mount doesn't hide installed dependencies during `--reload` development.
- The `worker` service builds with `context: .` (repo root) because its Dockerfile copies both `backend/` and `workers/worker.py`.
- The `mcp` service uses `stdin_open` + `tty` since it communicates over stdio transport.

```yaml
# docker-compose.yml (reference — matches the checked-in file)
services:

  db:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: nexus
      POSTGRES_PASSWORD: nexus
      POSTGRES_DB: nexus
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
      - ./postgres/init.sql:/docker-entrypoint-initdb.d/init.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U nexus"]
      interval: 5s
      timeout: 5s
      retries: 10

  backend:
    build: ./backend
    env_file: .env
    environment:
      DATABASE_URL: postgresql+psycopg://nexus:nexus@db:5432/nexus
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
      - /app/.venv
      - ~/.aws:/root/.aws:ro
    depends_on:
      db:
        condition: service_healthy
    command: uv run --project /app python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  worker:
    build:
      context: .
      dockerfile: workers/Dockerfile
    volumes:
      - ~/.aws:/root/.aws:ro
    env_file: .env
    environment:
      DATABASE_URL: postgresql+psycopg://nexus:nexus@db:5432/nexus
    depends_on:
      db:
        condition: service_healthy
    restart: unless-stopped

  mcp:
    build: ./mcp-server
    stdin_open: true
    tty: true
    env_file: .env
    environment:
      DATABASE_URL: postgresql+psycopg://nexus:nexus@db:5432/nexus
    ports:
      - "8001:8001"
    depends_on:
      db:
        condition: service_healthy

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    env_file: .env
    depends_on:
      - backend

volumes:
  pgdata:
  backend_venv:
```

### Step 2.3 — Run Locally

```bash
# Build and start all services
docker compose up --build

# In a separate terminal — run DB migrations
docker compose exec backend alembic upgrade head

# Verify health
curl http://localhost:8000/health
# Expected: {"status": "ok", "version": "1.0.0"}

# View FastAPI Swagger UI
open http://localhost:8000/docs

# View React frontend
open http://localhost:3000
```

---

## Phase 3 — EC2 Docker Compose Deployment

### Step 3.1 � EC2 Already Exists (Terraform Created It)

The `ec2_instance` module in Phase 1 already provisioned `NexusAI-dev-ec2-AppServer`:

- Amazon Linux 2023 AMI, t3.medium, 30 GB gp3 encrypted root volume
- Elastic IP, detailed monitoring
- `NexusAI-dev-iam-EC2InstanceProfile` attached (Bedrock, S3, SQS, Secrets, ECR, Logs)
- Docker + Docker Compose **preinstalled via `user_data`**
- SSH restricted to your `admin_cidr`, HTTP/HTTPS open to the world

```bash
# Get the public IP (printed by terraform apply, or fetch again):
cd infrastructure/terraform/environments/dev
EC2_IP=$(terraform output -raw ec2_public_ip)
echo "EC2 IP: $EC2_IP"
```

### Step 3.2 � SSH In and Install Caddy

```bash
ssh -i ~/.ssh/NexusAI-dev-ec2-KeyPair.pem ec2-user@$EC2_IP

# Verify Docker is ready (installed by user_data):
docker --version
docker compose version

# Install Caddy (reverse proxy with auto HTTPS) � the only
# package not covered by user_data:
sudo dnf install -y yum-utils
sudo dnf config-manager --add-repo https://copr.fedorainfracloud.org/coprs/g/caddy/caddy/repo/epel-9/group_caddy-caddy-epel-9.repo
sudo dnf install -y caddy
```
### Step 3.3 — Deploy Application

```bash
# SSH back in
ssh -i ~/.ssh/NexusAI-dev-ec2-KeyPair.pem ec2-user@$EC2_IP

# Clone repo
git clone https://github.com/<your-username>/nexus-ai.git
cd nexus-ai

# Create .env (pull DB password from Secrets Manager)
DB_PASS=$(aws secretsmanager get-secret-value \
  --secret-id NexusAI-dev-secrets-DBPassword \
  --query SecretString --output text)

cat > .env << EOF
AWS_REGION=us-east-1
DATABASE_URL=postgresql+psycopg://nexus:${DB_PASS}@db:5432/nexus
S3_BUCKET=nexusai-documents-${ACCOUNT_ID}
SQS_QUEUE_URL=${SQS_URL}
COGNITO_USER_POOL_ID=${USER_POOL_ID}
COGNITO_CLIENT_ID=${CLIENT_ID}
BEDROCK_CHAT_MODEL=global.anthropic.claude-haiku-4-5-20251001-v1:0
BEDROCK_EMBEDDING_MODEL=amazon.titan-embed-text-v2:0
APP_ENV=production
LOG_LEVEL=INFO
EOF

# Pull images from ECR (or build locally for first deploy)
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin ${ECR_REGISTRY}

docker compose pull   # or docker compose up --build

# Run migrations
docker compose exec backend alembic upgrade head

# Start all services
docker compose up -d

# Check all containers are running
docker compose ps

# Configure Caddy for HTTPS (replace yourdomain.com or use IP for testing)
sudo tee /etc/caddy/Caddyfile << 'EOF'
yourdomain.com {
    reverse_proxy localhost:8000 {
        header_up Host {host}
    }
}
EOF
# For IP-only testing (no HTTPS):
# :80 { reverse_proxy localhost:8000 }

sudo systemctl restart caddy
sudo systemctl status caddy

# Verify
curl http://localhost:8000/health
```

---

## Phase 4 — GitHub Actions CI/CD

### Step 4.1 � GitHub OIDC + Role (Already Done)

Both prerequisites are already in place � no manual steps needed:

- **OIDC provider** was created in Phase 1 Step 1.1 (one per AWS account)
- **`NexusAI-dev-iam-GitHubActionsRole`** was created by the `iam-role` Terraform
  module, with a trust policy scoped to `repo:<your-username>/nexus-ai:*` and
  `NexusAI-dev-iam-GitHubActionsPolicy` granting ECR push/pull

```bash
# Just grab the ARN for the GitHub secret below:
cd infrastructure/terraform/environments/dev
terraform output -raw github_actions_role_arn
```

### Step 4.2 — GitHub Secrets (Set in GitHub UI)

Go to your repo → Settings → Secrets and Variables → Actions → New repository secret:

| Secret Name | Value |
|---|---|
| `AWS_ROLE_ARN` | `arn:aws:iam::<ACCOUNT_ID>:role/NexusAI-dev-iam-GitHubActionsRole` |
| `AWS_REGION` | `us-east-1` |
| `ECR_REGISTRY` | `<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com` |
| `EC2_HOST` | Your EC2 public IP |
| `EC2_SSH_KEY` | Contents of `NexusAI-dev-ec2-KeyPair.pem` |

### Step 4.3 — GitHub Actions Workflows

```yaml
# .github/workflows/pr.yml
name: PR Checks

on:
  pull_request:
    branches: [main]

jobs:
  lint-and-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install uv
        run: pip install uv

      - name: Install backend dependencies
        run: uv sync
        working-directory: backend

      - name: Ruff lint
        run: uv run ruff check .
        working-directory: backend

      - name: mypy type check
        run: uv run mypy app/
        working-directory: backend

      - name: pytest
        run: uv run pytest tests/ -v
        working-directory: backend

      - name: Set up Node
        uses: actions/setup-node@v4
        with:
          node-version: "20"

      - name: Frontend install + test
        run: |
          npm ci
          npm run test
        working-directory: frontend
```

```yaml
# .github/workflows/deploy.yml
name: Build and Deploy

on:
  push:
    branches: [main]

permissions:
  id-token: write   # Required for OIDC
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install uv && uv sync
        working-directory: backend
      - run: uv run pytest tests/ -v
        working-directory: backend

  build-push:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Configure AWS credentials (OIDC)
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: ${{ secrets.AWS_ROLE_ARN }}
          aws-region: ${{ secrets.AWS_REGION }}

      - name: Login to ECR
        uses: aws-actions/amazon-ecr-login@v2

      - name: Build and push backend
        run: |
          IMAGE=${{ secrets.ECR_REGISTRY }}/nexusai-backend-api:${{ github.sha }}
          docker build -t $IMAGE ./backend
          docker push $IMAGE

      - name: Build and push frontend
        run: |
          IMAGE=${{ secrets.ECR_REGISTRY }}/nexusai-frontend-web:${{ github.sha }}
          docker build -t $IMAGE ./frontend
          docker push $IMAGE

      - name: Build and push worker
        run: |
          IMAGE=${{ secrets.ECR_REGISTRY }}/nexusai-worker-sqs:${{ github.sha }}
          docker build -t $IMAGE ./workers
          docker push $IMAGE

      - name: Scan images with Trivy
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: ${{ secrets.ECR_REGISTRY }}/nexusai-backend-api:${{ github.sha }}
          format: table
          exit-code: 1
          severity: CRITICAL

  deploy-ec2:
    needs: build-push
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to EC2 via SSH
        uses: appleboy/ssh-action@v1
        with:
          host: ${{ secrets.EC2_HOST }}
          username: ec2-user
          key: ${{ secrets.EC2_SSH_KEY }}
          script: |
            cd ~/nexus-ai
            git pull origin main
            aws ecr get-login-password --region us-east-1 | \
              docker login --username AWS --password-stdin ${{ secrets.ECR_REGISTRY }}
            IMAGE_TAG=${{ github.sha }} docker compose pull
            IMAGE_TAG=${{ github.sha }} docker compose up -d
            docker compose exec -T backend alembic upgrade head

      - name: Smoke test
        run: |
          sleep 10
          curl --fail http://${{ secrets.EC2_HOST }}/health
```

---

## Phase 5 — k3s Kubernetes on EC2

### Step 5.1 — Launch 3 EC2 Instances for k3s

```bash
# Launch control plane node
CONTROL_ID=$(aws ec2 run-instances \
  --image-id $AMI_ID \
  --instance-type t3.medium \
  --key-name NexusAI-dev-ec2-KeyPair \
  --security-group-ids $SG_ID \
  --iam-instance-profile Name=NexusAI-dev-iam-EC2InstanceProfile \
  --block-device-mappings '[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":30,"VolumeType":"gp3","Encrypted":true}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=NexusAI-dev-ec2-K3sControl}]' \
  --query Instances[0].InstanceId --output text)

# Launch worker node 1
WORKER1_ID=$(aws ec2 run-instances \
  --image-id $AMI_ID \
  --instance-type t3.medium \
  --key-name NexusAI-dev-ec2-KeyPair \
  --security-group-ids $SG_ID \
  --iam-instance-profile Name=NexusAI-dev-iam-EC2InstanceProfile \
  --block-device-mappings '[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":20,"VolumeType":"gp3","Encrypted":true}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=NexusAI-dev-ec2-K3sWorker1}]' \
  --query Instances[0].InstanceId --output text)

# Launch worker node 2
WORKER2_ID=$(aws ec2 run-instances \
  --image-id $AMI_ID \
  --instance-type t3.medium \
  --key-name NexusAI-dev-ec2-KeyPair \
  --security-group-ids $SG_ID \
  --iam-instance-profile Name=NexusAI-dev-iam-EC2InstanceProfile \
  --block-device-mappings '[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":20,"VolumeType":"gp3","Encrypted":true}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=NexusAI-dev-ec2-K3sWorker2}]' \
  --query Instances[0].InstanceId --output text)

# Wait for all to be running
aws ec2 wait instance-running \
  --instance-ids $CONTROL_ID $WORKER1_ID $WORKER2_ID

# Get IPs
CONTROL_IP=$(aws ec2 describe-instances --instance-ids $CONTROL_ID \
  --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
WORKER1_IP=$(aws ec2 describe-instances --instance-ids $WORKER1_ID \
  --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
WORKER2_IP=$(aws ec2 describe-instances --instance-ids $WORKER2_ID \
  --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)

echo "Control Plane IP: $CONTROL_IP"
echo "Worker 1 IP:      $WORKER1_IP"
echo "Worker 2 IP:      $WORKER2_IP"
```

> **Important:** Add a Security Group inbound rule to allow **TCP 6443** (k3s API) between the nodes (use the SG ID as source, not 0.0.0.0/0).

```bash
# Allow k3s API server between nodes in the same SG
aws ec2 authorize-security-group-ingress \
  --group-id $SG_ID \
  --protocol tcp --port 6443 \
  --source-group $SG_ID

# Allow all traffic between nodes (for flannel CNI)
aws ec2 authorize-security-group-ingress \
  --group-id $SG_ID \
  --protocol -1 \
  --source-group $SG_ID
```

### Step 5.2 — Install k3s on Control Plane

```bash
# SSH into control plane
ssh -i ~/.ssh/NexusAI-dev-ec2-KeyPair.pem ec2-user@$CONTROL_IP

# Install k3s server (control plane)
# --tls-san adds the public IP to the TLS cert so kubectl works remotely
curl -sfL https://get.k3s.io | \
  INSTALL_K3S_EXEC="server --tls-san $(curl -s http://169.254.169.254/latest/meta-data/public-ipv4)" \
  sh -

# Wait for k3s to be ready
sudo k3s kubectl get nodes

# Get the node join token
sudo cat /var/lib/rancher/k3s/server/node-token
# Save this token — you need it for workers

# Get kubeconfig for remote access
sudo cat /etc/rancher/k3s/k3s.yaml
# Copy this to your local ~/.kube/config
# Replace "127.0.0.1" with your CONTROL_IP in the server field

exit
```

### Step 5.3 — Join Worker Nodes

```bash
# Replace <NODE_TOKEN> with token from Step 5.2
# Replace <CONTROL_PRIVATE_IP> with the private IP of the control node

# SSH into Worker 1
ssh -i ~/.ssh/NexusAI-dev-ec2-KeyPair.pem ec2-user@$WORKER1_IP

curl -sfL https://get.k3s.io | \
  K3S_URL=https://<CONTROL_PRIVATE_IP>:6443 \
  K3S_TOKEN=<NODE_TOKEN> \
  sh -
exit

# SSH into Worker 2
ssh -i ~/.ssh/NexusAI-dev-ec2-KeyPair.pem ec2-user@$WORKER2_IP

curl -sfL https://get.k3s.io | \
  K3S_URL=https://<CONTROL_PRIVATE_IP>:6443 \
  K3S_TOKEN=<NODE_TOKEN> \
  sh -
exit
```

### Step 5.4 — Configure kubectl Locally

```bash
# Copy kubeconfig from control plane
scp -i ~/.ssh/NexusAI-dev-ec2-KeyPair.pem \
  ec2-user@$CONTROL_IP:/etc/rancher/k3s/k3s.yaml \
  ~/.kube/nexus-ai-config

# Replace 127.0.0.1 with the control plane's public IP
sed -i "s/127.0.0.1/$CONTROL_IP/" ~/.kube/nexus-ai-config

export KUBECONFIG=~/.kube/nexus-ai-config

# Verify all 3 nodes are Ready
kubectl get nodes
# NAME            STATUS   ROLES                  AGE
# k3s-control     Ready    control-plane,master   5m
# k3s-worker-1    Ready    <none>                 2m
# k3s-worker-2    Ready    <none>                 2m
```

### Step 5.5 — Install Nginx Ingress Controller

```bash
# Install via Helm
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm repo update

helm upgrade --install ingress-nginx ingress-nginx/ingress-nginx \
  --namespace ingress-nginx \
  --create-namespace \
  --set controller.service.type=NodePort \
  --set controller.service.nodePorts.http=30080 \
  --set controller.service.nodePorts.https=30443

kubectl -n ingress-nginx get pods
# Wait until pod is Running
```

### Step 5.6 — Create Namespace and Secrets

```bash
kubectl create namespace nexusai

# Pull DB password from Secrets Manager and create K8s secret
DB_PASS=$(aws secretsmanager get-secret-value \
  --secret-id NexusAI-dev-secrets-DBPassword \
  --query SecretString --output text)

kubectl create secret generic nexusai-secret-credentials \
  --namespace nexusai \
  --from-literal=db-password=$DB_PASS \
  --from-literal=aws-region=us-east-1 \
  --from-literal=s3-bucket=$BUCKET_NAME \
  --from-literal=cognito-user-pool-id=$USER_POOL_ID \
  --from-literal=cognito-client-id=$CLIENT_ID

# ECR image pull secret
aws ecr get-login-password --region us-east-1 | \
kubectl create secret docker-registry ecr-credentials \
  --namespace nexusai \
  --docker-server=$ECR_REGISTRY \
  --docker-username=AWS \
  --docker-password=$(aws ecr get-login-password --region us-east-1)
```

### Step 5.7 — Deploy with Helm

```bash
# Install the NexusAI Helm chart
helm upgrade --install nexusai-platform ./infrastructure/kubernetes/helm/nexus-ai \
  --namespace nexusai \
  --set image.registry=$ECR_REGISTRY \
  --set image.tag=$IMAGE_TAG \
  --set ingress.host=yourdomain.com \
  --set replicaCount.backend=2 \
  --set replicaCount.frontend=2

# Watch rollout
kubectl -n nexusai rollout status deployment/nexusai-backend-api
kubectl -n nexusai rollout status deployment/nexusai-frontend-web

# Check all pods
kubectl -n nexusai get pods
kubectl -n nexusai get ingress

# Run DB migrations via kubectl exec
kubectl -n nexusai exec -it deployment/nexusai-backend-api -- \
  alembic upgrade head
```

### Step 5.8 — Horizontal Pod Autoscaler

```bash
# Install metrics-server (required for HPA)
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml

# Create HPA for backend
kubectl autoscale deployment nexusai-backend-api \
  --namespace nexusai \
  --cpu-percent=70 \
  --min=2 \
  --max=5

kubectl -n nexusai get hpa
```

### Step 5.9 — Install Argo CD (GitOps)

```bash
kubectl create namespace argocd

kubectl apply -n argocd \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

# Wait for pods
kubectl -n argocd wait --for=condition=Ready pods --all --timeout=120s

# Get initial admin password
kubectl -n argocd get secret argocd-initial-admin-secret \
  -o jsonpath="{.data.password}" | base64 -d

# Port-forward to access Argo CD UI
kubectl port-forward svc/argocd-server -n argocd 8080:443

# Open: https://localhost:8080  (admin / password above)
```

```yaml
# infrastructure/kubernetes/argocd/nexus-ai-app.yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: nexusai-platform
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/<your-username>/nexus-ai.git
    targetRevision: main
    path: infrastructure/kubernetes/helm/nexus-ai
  destination:
    server: https://kubernetes.default.svc
    namespace: nexusai
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
```

```bash
kubectl apply -f infrastructure/kubernetes/argocd/nexus-ai-app.yaml

# Argo CD will now auto-sync whenever you push to main
```

---

## Phase 6 — Observability

### Prometheus + Grafana

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

helm upgrade --install kube-prometheus-stack \
  prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --set grafana.adminPassword=admin123

# Access Grafana
kubectl port-forward -n monitoring svc/kube-prometheus-stack-grafana 3001:80
# Open: http://localhost:3001  (admin / admin123)
```

### Langfuse (Self-Hosted)

```bash
# Run Langfuse alongside the app on the control plane (or separate EC2)
docker run -d \
  --name langfuse \
  -p 3002:3000 \
  -e DATABASE_URL="postgresql://nexus:nexus@<db-host>:5432/langfuse" \
  -e NEXTAUTH_SECRET=$(openssl rand -hex 32) \
  -e SALT=$(openssl rand -hex 16) \
  ghcr.io/langfuse/langfuse:latest

# Access: http://<EC2_IP>:3002
# Create account, get public/secret keys, add to .env
```

---

## Phase 7 — Teardown (End of Project)

### Step 7.1 — Push Final Code

```bash
cd nexus-ai

# Export OpenAPI spec before teardown
curl http://localhost:8000/openapi.json > docs/api/openapi.json

# Final commit
git add .
git commit -m "feat: NexusAI complete — final push before resource teardown"
git push origin main
```

### Step 7.2 — Delete Kubernetes Resources

```bash
# Drain worker nodes gracefully
# Use actual node names from `kubectl get nodes` (EC2 private DNS hostnames)
kubectl drain <worker-node-1-name> --ignore-daemonsets --delete-emptydir-data
kubectl drain <worker-node-2-name> --ignore-daemonsets --delete-emptydir-data

# Delete namespace (removes all app resources)
kubectl delete namespace nexusai
kubectl delete namespace argocd
kubectl delete namespace monitoring
kubectl delete namespace ingress-nginx
```

### Step 7.3 — Terraform Destroy (Everything It Created)

```bash
cd infrastructure/terraform/environments/dev

terraform destroy
```

One command deletes all ~30 Terraform-managed resources in the correct order:
VPC, security groups, EC2, IAM, Cognito, SQS, ECR, Secrets, Budget, SNS, alarm,
Step Functions, and the S3 documents bucket (force_destroy empties it first).

### Step 7.4 — Delete What Terraform Did NOT Create

```bash
# 1. k3s EC2 instances (launched manually in Phase 5)
aws ec2 terminate-instances \
  --instance-ids $CONTROL_ID $WORKER1_ID $WORKER2_ID
aws ec2 wait instance-terminated \
  --instance-ids $CONTROL_ID $WORKER1_ID $WORKER2_ID

# 2. EC2 key pair (created manually in Phase 1)
aws ec2 delete-key-pair --key-name NexusAI-dev-ec2-KeyPair
rm ~/.ssh/NexusAI-dev-ec2-KeyPair.pem

# 3. Terraform state bucket (created manually in Phase 1)
aws s3 rm s3://nexusai-tfstate --recursive
aws s3api delete-bucket --bucket nexusai-tfstate

# 4. GitHub OIDC provider (created manually in Phase 1)
aws iam delete-open-id-connect-provider \
  --open-id-connect-provider-arn "arn:aws:iam::${ACCOUNT_ID}:oidc-provider/token.actions.githubusercontent.com"

echo "All AWS resources deleted"
```

### Step 7.5 — Verify Zero Remaining Cost

```bash
# Check for any running EC2 instances
aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=NexusAI-*-ec2-*" \
            "Name=instance-state-name,Values=running,pending,stopped" \
  --query 'Reservations[].Instances[].{ID:InstanceId,State:State.Name,Name:Tags[?Key==`Name`].Value|[0]}' \
  --output table

# Check S3 buckets
aws s3 ls | grep nexusai

# Check ECR repos
aws ecr describe-repositories --query 'repositories[?contains(repositoryName,`nexus`)]'

echo "Cleanup verification complete"
```

---

## Quick Reference

### Useful Commands

```bash
# Check all pods in nexusai namespace
kubectl -n nexusai get pods -o wide

# Stream backend logs
kubectl -n nexusai logs -f deployment/nexusai-backend-api

# Exec into backend container
kubectl -n nexusai exec -it deployment/nexusai-backend-api -- bash

# Check resource usage
kubectl -n nexusai top pods

# Restart a deployment
kubectl -n nexusai rollout restart deployment/nexusai-backend-api

# Check events (for debugging)
kubectl -n nexusai get events --sort-by=.lastTimestamp

# Docker Compose (EC2 phase)
docker compose logs -f backend
docker compose exec backend bash
docker compose ps
docker compose restart backend
```

### Environment Variables Reference

| Variable | Description |
|---|---|
| `AWS_REGION` | AWS region (e.g. us-east-1) |
| `DATABASE_URL` | PostgreSQL connection string |
| `S3_BUCKET` | S3 bucket name for documents/artifacts |
| `SQS_QUEUE_URL` | SQS queue URL for worker jobs |
| `COGNITO_USER_POOL_ID` | Cognito User Pool ID |
| `COGNITO_CLIENT_ID` | Cognito App Client ID |
| `BEDROCK_CHAT_MODEL` | Bedrock model ID for chat |
| `BEDROCK_EMBEDDING_MODEL` | Bedrock model ID for embeddings |
| `LANGFUSE_PUBLIC_KEY` | Langfuse project public key |
| `LANGFUSE_SECRET_KEY` | Langfuse project secret key |
| `APP_ENV` | `development` or `production` |
| `LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING` |
