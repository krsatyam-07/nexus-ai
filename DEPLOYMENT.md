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
#   - Anthropic Claude 3 Haiku
#   - Anthropic Claude 3.5 Sonnet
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

## Phase 1 — AWS Foundation (Console + CLI)

### Step 1.1 — AWS Budgets (Do First)

```bash
# Create a $20 budget alert so you don't overspend
aws budgets create-budget \
  --account-id $(aws sts get-caller-identity --query Account --output text) \
  --budget '{
    "BudgetName": "nexus-ai-budget",
    "BudgetLimit": {"Amount": "20", "Unit": "USD"},
    "TimeUnit": "MONTHLY",
    "BudgetType": "COST"
  }' \
  --notifications-with-subscribers '[{
    "Notification": {
      "NotificationType": "ACTUAL",
      "ComparisonOperator": "GREATER_THAN",
      "Threshold": 80
    },
    "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "your@email.com"}]
  }]'
```

### Step 1.2 — S3 Bucket

```bash
export AWS_REGION=us-east-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export BUCKET_NAME="nexus-ai-${ACCOUNT_ID}"

aws s3api create-bucket \
  --bucket $BUCKET_NAME \
  --region $AWS_REGION

# Block all public access
aws s3api put-public-access-block \
  --bucket $BUCKET_NAME \
  --public-access-block-configuration \
    "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"

# Enable versioning
aws s3api put-bucket-versioning \
  --bucket $BUCKET_NAME \
  --versioning-configuration Status=Enabled

echo "Bucket: s3://$BUCKET_NAME"
```

### Step 1.3 — ECR Repository

```bash
# Create ECR repos for each service
for repo in nexus-backend nexus-frontend nexus-worker nexus-mcp; do
  aws ecr create-repository \
    --repository-name $repo \
    --image-scanning-configuration scanOnPush=true \
    --region $AWS_REGION
  echo "Created: $repo"
done

# Save ECR registry URL
export ECR_REGISTRY="${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
echo "ECR Registry: $ECR_REGISTRY"
```

### Step 1.4 — IAM Roles

```bash
# --- EC2 Instance Profile ---
# Trust policy for EC2
cat > /tmp/ec2-trust.json << 'EOF'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "ec2.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
EOF

aws iam create-role \
  --role-name nexus-ai-ec2-role \
  --assume-role-policy-document file:///tmp/ec2-trust.json

# Permissions policy (least-privilege)
cat > /tmp/ec2-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
      "Resource": "arn:aws:bedrock:${AWS_REGION}::foundation-model/*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:ListBucket"],
      "Resource": [
        "arn:aws:s3:::${BUCKET_NAME}",
        "arn:aws:s3:::${BUCKET_NAME}/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": ["secretsmanager:GetSecretValue"],
      "Resource": "arn:aws:secretsmanager:${AWS_REGION}:${ACCOUNT_ID}:secret:nexus-ai/*"
    },
    {
      "Effect": "Allow",
      "Action": ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"],
      "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:nexus-ai-jobs"
    },
    {
      "Effect": "Allow",
      "Action": ["states:StartExecution", "states:DescribeExecution"],
      "Resource": "arn:aws:states:${AWS_REGION}:${ACCOUNT_ID}:stateMachine:nexus-ai-*"
    },
    {
      "Effect": "Allow",
      "Action": ["ecr:GetAuthorizationToken", "ecr:BatchGetImage",
                 "ecr:GetDownloadUrlForLayer"],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "*"
    }
  ]
}
EOF

aws iam put-role-policy \
  --role-name nexus-ai-ec2-role \
  --policy-name nexus-ai-ec2-policy \
  --policy-document file:///tmp/ec2-policy.json

aws iam create-instance-profile \
  --instance-profile-name nexus-ai-ec2-profile

aws iam add-role-to-instance-profile \
  --instance-profile-name nexus-ai-ec2-profile \
  --role-name nexus-ai-ec2-role

echo "IAM instance profile ready: nexus-ai-ec2-profile"
```

### Step 1.5 — Secrets Manager

```bash
# Generate a random DB password
DB_PASSWORD=$(python3 -c "import secrets; print(secrets.token_urlsafe(24))")

# Store in Secrets Manager
aws secretsmanager create-secret \
  --name nexus-ai/db-password \
  --secret-string "$DB_PASSWORD" \
  --region $AWS_REGION

echo "DB password stored in Secrets Manager"
echo "Reference: nexus-ai/db-password"
```

### Step 1.6 — SQS Queue

```bash
aws sqs create-queue \
  --queue-name nexus-ai-jobs \
  --attributes '{
    "VisibilityTimeout": "300",
    "MessageRetentionPeriod": "86400"
  }' \
  --region $AWS_REGION

export SQS_URL=$(aws sqs get-queue-url \
  --queue-name nexus-ai-jobs \
  --query QueueUrl --output text)

echo "SQS Queue: $SQS_URL"
```

### Step 1.7 — Amazon Cognito

```bash
# Create User Pool
USER_POOL_ID=$(aws cognito-idp create-user-pool \
  --pool-name nexus-ai-users \
  --auto-verified-attributes email \
  --username-attributes email \
  --policies '{
    "PasswordPolicy": {
      "MinimumLength": 8,
      "RequireUppercase": true,
      "RequireLowercase": true,
      "RequireNumbers": true,
      "RequireSymbols": false
    }
  }' \
  --query UserPool.Id --output text)

echo "User Pool ID: $USER_POOL_ID"

# Create App Client (for React SPA — no client secret, use PKCE)
CLIENT_ID=$(aws cognito-idp create-user-pool-client \
  --user-pool-id $USER_POOL_ID \
  --client-name nexus-ai-web \
  --no-generate-secret \
  --allowed-o-auth-flows code \
  --allowed-o-auth-scopes openid email profile \
  --allowed-o-auth-flows-user-pool-client \
  --callback-urls '["http://localhost:3000/callback","https://yourdomain.com/callback"]' \
  --logout-urls '["http://localhost:3000","https://yourdomain.com"]' \
  --supported-identity-providers COGNITO \
  --query UserPoolClient.ClientId --output text)

echo "App Client ID: $CLIENT_ID"

# Create Cognito Domain
aws cognito-idp create-user-pool-domain \
  --user-pool-id $USER_POOL_ID \
  --domain "nexus-ai-${ACCOUNT_ID}"

echo "Cognito Domain: nexus-ai-${ACCOUNT_ID}.auth.${AWS_REGION}.amazoncognito.com"
```

---

## Phase 2 — Local Development (Docker Compose)

### Step 2.1 — Environment File

```bash
# Copy and fill in your values
cat > .env << EOF
# AWS
AWS_REGION=us-east-1
AWS_PROFILE=default

# Bedrock
BEDROCK_CHAT_MODEL=anthropic.claude-3-haiku-20240307-v1:0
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

```yaml
# docker-compose.yml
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
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U nexus"]
      interval: 5s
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
    depends_on:
      db:
        condition: service_healthy
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  worker:
    build: ./workers
    env_file: .env
    environment:
      DATABASE_URL: postgresql+psycopg://nexus:nexus@db:5432/nexus
    depends_on:
      db:
        condition: service_healthy

  mcp:
    build: ./mcp-server
    env_file: .env
    ports:
      - "8001:8001"

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      VITE_API_URL: http://localhost:8000
      VITE_COGNITO_USER_POOL_ID: ${COGNITO_USER_POOL_ID}
      VITE_COGNITO_CLIENT_ID: ${COGNITO_CLIENT_ID}
    depends_on:
      - backend

volumes:
  pgdata:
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

### Step 3.1 — Launch EC2 Instance

```bash
# Create Key Pair (save the .pem file)
aws ec2 create-key-pair \
  --key-name nexus-ai-key \
  --query KeyMaterial --output text > ~/.ssh/nexus-ai-key.pem
chmod 400 ~/.ssh/nexus-ai-key.pem

# Create Security Group
VPC_ID=$(aws ec2 describe-vpcs \
  --filters Name=isDefault,Values=true \
  --query Vpcs[0].VpcId --output text)

SG_ID=$(aws ec2 create-security-group \
  --group-name nexus-ai-sg \
  --description "NexusAI EC2 Security Group" \
  --vpc-id $VPC_ID \
  --query GroupId --output text)

# Allow HTTP, HTTPS from internet
aws ec2 authorize-security-group-ingress \
  --group-id $SG_ID \
  --protocol tcp --port 80 --cidr 0.0.0.0/0

aws ec2 authorize-security-group-ingress \
  --group-id $SG_ID \
  --protocol tcp --port 443 --cidr 0.0.0.0/0

# Allow SSH from your IP only
MY_IP=$(curl -s https://checkip.amazonaws.com)
aws ec2 authorize-security-group-ingress \
  --group-id $SG_ID \
  --protocol tcp --port 22 --cidr ${MY_IP}/32

echo "Security Group: $SG_ID"

# Launch EC2 (Amazon Linux 2023, t3.medium)
AMI_ID=$(aws ec2 describe-images \
  --owners amazon \
  --filters "Name=name,Values=al2023-ami-*-x86_64" \
            "Name=state,Values=available" \
  --query 'sort_by(Images, &CreationDate)[-1].ImageId' \
  --output text)

INSTANCE_ID=$(aws ec2 run-instances \
  --image-id $AMI_ID \
  --instance-type t3.medium \
  --key-name nexus-ai-key \
  --security-group-ids $SG_ID \
  --iam-instance-profile Name=nexus-ai-ec2-profile \
  --block-device-mappings '[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":30,"VolumeType":"gp3","Encrypted":true}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=nexus-ai-dev}]' \
  --query Instances[0].InstanceId --output text)

echo "Instance ID: $INSTANCE_ID"

# Wait for it to be running
aws ec2 wait instance-running --instance-ids $INSTANCE_ID

# Get public IP
EC2_IP=$(aws ec2 describe-instances \
  --instance-ids $INSTANCE_ID \
  --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)

echo "EC2 Public IP: $EC2_IP"
```

### Step 3.2 — Install Docker on EC2

```bash
# SSH into the instance
ssh -i ~/.ssh/nexus-ai-key.pem ec2-user@$EC2_IP

# --- Run the following ON the EC2 instance ---

# Update and install Docker
sudo dnf update -y
sudo dnf install -y docker git
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -aG docker $USER

# Install Docker Compose plugin
sudo mkdir -p /usr/local/lib/docker/cli-plugins
sudo curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

# Install Caddy (reverse proxy with auto HTTPS)
sudo dnf install -y yum-utils
sudo dnf config-manager --add-repo https://copr.fedorainfracloud.org/coprs/g/caddy/caddy/repo/epel-9/group_caddy-caddy-epel-9.repo
sudo dnf install -y caddy

# Log out and back in for docker group
exit
```

### Step 3.3 — Deploy Application

```bash
# SSH back in
ssh -i ~/.ssh/nexus-ai-key.pem ec2-user@$EC2_IP

# Clone repo
git clone https://github.com/<your-username>/nexus-ai.git
cd nexus-ai

# Create .env (pull DB password from Secrets Manager)
DB_PASS=$(aws secretsmanager get-secret-value \
  --secret-id nexus-ai/db-password \
  --query SecretString --output text)

cat > .env << EOF
AWS_REGION=us-east-1
DATABASE_URL=postgresql+psycopg://nexus:${DB_PASS}@db:5432/nexus
S3_BUCKET=nexus-ai-${ACCOUNT_ID}
SQS_QUEUE_URL=${SQS_URL}
COGNITO_USER_POOL_ID=${USER_POOL_ID}
COGNITO_CLIENT_ID=${CLIENT_ID}
BEDROCK_CHAT_MODEL=anthropic.claude-3-haiku-20240307-v1:0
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

### Step 4.1 — GitHub OIDC for AWS

```bash
# Create OIDC provider for GitHub Actions in your AWS account
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1

# Create IAM role for GitHub Actions
cat > /tmp/github-trust.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {
      "Federated": "arn:aws:iam::${ACCOUNT_ID}:oidc-provider/token.actions.githubusercontent.com"
    },
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
      },
      "StringLike": {
        "token.actions.githubusercontent.com:sub": "repo:<your-username>/nexus-ai:*"
      }
    }
  }]
}
EOF

aws iam create-role \
  --role-name nexus-ai-github-actions \
  --assume-role-policy-document file:///tmp/github-trust.json

# Attach permissions for ECR push + EC2 deploy
cat > /tmp/github-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["ecr:GetAuthorizationToken"],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ecr:BatchCheckLayerAvailability",
        "ecr:PutImage",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
        "ecr:BatchGetImage",
        "ecr:GetDownloadUrlForLayer"
      ],
      "Resource": "arn:aws:ecr:${AWS_REGION}:${ACCOUNT_ID}:repository/nexus-*"
    }
  ]
}
EOF

aws iam put-role-policy \
  --role-name nexus-ai-github-actions \
  --policy-name nexus-ai-github-policy \
  --policy-document file:///tmp/github-policy.json

echo "GitHub Actions Role ARN: arn:aws:iam::${ACCOUNT_ID}:role/nexus-ai-github-actions"
```

### Step 4.2 — GitHub Secrets (Set in GitHub UI)

Go to your repo → Settings → Secrets and Variables → Actions → New repository secret:

| Secret Name | Value |
|---|---|
| `AWS_ROLE_ARN` | `arn:aws:iam::<ACCOUNT_ID>:role/nexus-ai-github-actions` |
| `AWS_REGION` | `us-east-1` |
| `ECR_REGISTRY` | `<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com` |
| `EC2_HOST` | Your EC2 public IP |
| `EC2_SSH_KEY` | Contents of `nexus-ai-key.pem` |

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
          IMAGE=${{ secrets.ECR_REGISTRY }}/nexus-backend:${{ github.sha }}
          docker build -t $IMAGE ./backend
          docker push $IMAGE

      - name: Build and push frontend
        run: |
          IMAGE=${{ secrets.ECR_REGISTRY }}/nexus-frontend:${{ github.sha }}
          docker build -t $IMAGE ./frontend
          docker push $IMAGE

      - name: Build and push worker
        run: |
          IMAGE=${{ secrets.ECR_REGISTRY }}/nexus-worker:${{ github.sha }}
          docker build -t $IMAGE ./workers
          docker push $IMAGE

      - name: Scan images with Trivy
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: ${{ secrets.ECR_REGISTRY }}/nexus-backend:${{ github.sha }}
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
  --key-name nexus-ai-key \
  --security-group-ids $SG_ID \
  --iam-instance-profile Name=nexus-ai-ec2-profile \
  --block-device-mappings '[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":30,"VolumeType":"gp3","Encrypted":true}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=k3s-control}]' \
  --query Instances[0].InstanceId --output text)

# Launch worker node 1
WORKER1_ID=$(aws ec2 run-instances \
  --image-id $AMI_ID \
  --instance-type t3.medium \
  --key-name nexus-ai-key \
  --security-group-ids $SG_ID \
  --iam-instance-profile Name=nexus-ai-ec2-profile \
  --block-device-mappings '[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":20,"VolumeType":"gp3","Encrypted":true}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=k3s-worker-1}]' \
  --query Instances[0].InstanceId --output text)

# Launch worker node 2
WORKER2_ID=$(aws ec2 run-instances \
  --image-id $AMI_ID \
  --instance-type t3.medium \
  --key-name nexus-ai-key \
  --security-group-ids $SG_ID \
  --iam-instance-profile Name=nexus-ai-ec2-profile \
  --block-device-mappings '[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":20,"VolumeType":"gp3","Encrypted":true}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=k3s-worker-2}]' \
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
ssh -i ~/.ssh/nexus-ai-key.pem ec2-user@$CONTROL_IP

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
ssh -i ~/.ssh/nexus-ai-key.pem ec2-user@$WORKER1_IP

curl -sfL https://get.k3s.io | \
  K3S_URL=https://<CONTROL_PRIVATE_IP>:6443 \
  K3S_TOKEN=<NODE_TOKEN> \
  sh -
exit

# SSH into Worker 2
ssh -i ~/.ssh/nexus-ai-key.pem ec2-user@$WORKER2_IP

curl -sfL https://get.k3s.io | \
  K3S_URL=https://<CONTROL_PRIVATE_IP>:6443 \
  K3S_TOKEN=<NODE_TOKEN> \
  sh -
exit
```

### Step 5.4 — Configure kubectl Locally

```bash
# Copy kubeconfig from control plane
scp -i ~/.ssh/nexus-ai-key.pem \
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
kubectl create namespace nexus-ai

# Pull DB password from Secrets Manager and create K8s secret
DB_PASS=$(aws secretsmanager get-secret-value \
  --secret-id nexus-ai/db-password \
  --query SecretString --output text)

kubectl create secret generic nexus-secrets \
  --namespace nexus-ai \
  --from-literal=db-password=$DB_PASS \
  --from-literal=aws-region=us-east-1 \
  --from-literal=s3-bucket=$BUCKET_NAME \
  --from-literal=cognito-user-pool-id=$USER_POOL_ID \
  --from-literal=cognito-client-id=$CLIENT_ID

# ECR image pull secret
aws ecr get-login-password --region us-east-1 | \
kubectl create secret docker-registry ecr-credentials \
  --namespace nexus-ai \
  --docker-server=$ECR_REGISTRY \
  --docker-username=AWS \
  --docker-password=$(aws ecr get-login-password --region us-east-1)
```

### Step 5.7 — Deploy with Helm

```bash
# Install the NexusAI Helm chart
helm upgrade --install nexus-ai ./infrastructure/kubernetes/helm/nexus-ai \
  --namespace nexus-ai \
  --set image.registry=$ECR_REGISTRY \
  --set image.tag=$IMAGE_TAG \
  --set ingress.host=yourdomain.com \
  --set replicaCount.backend=2 \
  --set replicaCount.frontend=2

# Watch rollout
kubectl -n nexus-ai rollout status deployment/nexus-backend
kubectl -n nexus-ai rollout status deployment/nexus-frontend

# Check all pods
kubectl -n nexus-ai get pods
kubectl -n nexus-ai get ingress

# Run DB migrations via kubectl exec
kubectl -n nexus-ai exec -it deployment/nexus-backend -- \
  alembic upgrade head
```

### Step 5.8 — Horizontal Pod Autoscaler

```bash
# Install metrics-server (required for HPA)
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml

# Create HPA for backend
kubectl autoscale deployment nexus-backend \
  --namespace nexus-ai \
  --cpu-percent=70 \
  --min=2 \
  --max=5

kubectl -n nexus-ai get hpa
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
  name: nexus-ai
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/<your-username>/nexus-ai.git
    targetRevision: main
    path: infrastructure/kubernetes/helm/nexus-ai
  destination:
    server: https://kubernetes.default.svc
    namespace: nexus-ai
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
kubectl drain k3s-worker-1 --ignore-daemonsets --delete-emptydir-data
kubectl drain k3s-worker-2 --ignore-daemonsets --delete-emptydir-data

# Delete namespace (removes all app resources)
kubectl delete namespace nexus-ai
kubectl delete namespace argocd
kubectl delete namespace monitoring
kubectl delete namespace ingress-nginx
```

### Step 7.3 — Terminate EC2 Instances

```bash
# Terminate all k3s nodes + dev EC2
aws ec2 terminate-instances \
  --instance-ids $CONTROL_ID $WORKER1_ID $WORKER2_ID $INSTANCE_ID

aws ec2 wait instance-terminated \
  --instance-ids $CONTROL_ID $WORKER1_ID $WORKER2_ID $INSTANCE_ID

echo "All EC2 instances terminated"
```

### Step 7.4 — Delete Remaining AWS Resources

```bash
# Delete ECR images
for repo in nexus-backend nexus-frontend nexus-worker nexus-mcp; do
  aws ecr delete-repository \
    --repository-name $repo \
    --force \
    --region $AWS_REGION
done

# Empty and delete S3 bucket
aws s3 rm s3://$BUCKET_NAME --recursive
aws s3api delete-bucket --bucket $BUCKET_NAME --region $AWS_REGION

# Delete SQS queue
aws sqs delete-queue --queue-url $SQS_URL

# Delete Secrets Manager secrets
aws secretsmanager delete-secret \
  --secret-id nexus-ai/db-password \
  --force-delete-without-recovery

# Delete Cognito
aws cognito-idp delete-user-pool-client \
  --user-pool-id $USER_POOL_ID \
  --client-id $CLIENT_ID
aws cognito-idp delete-user-pool-domain \
  --user-pool-id $USER_POOL_ID \
  --domain "nexus-ai-${ACCOUNT_ID}"
aws cognito-idp delete-user-pool --user-pool-id $USER_POOL_ID

# Delete IAM resources
aws iam remove-role-from-instance-profile \
  --instance-profile-name nexus-ai-ec2-profile \
  --role-name nexus-ai-ec2-role
aws iam delete-instance-profile \
  --instance-profile-name nexus-ai-ec2-profile
aws iam delete-role-policy \
  --role-name nexus-ai-ec2-role \
  --policy-name nexus-ai-ec2-policy
aws iam delete-role --role-name nexus-ai-ec2-role
aws iam delete-role-policy \
  --role-name nexus-ai-github-actions \
  --policy-name nexus-ai-github-policy
aws iam delete-role --role-name nexus-ai-github-actions

# Delete Security Group
aws ec2 delete-security-group --group-id $SG_ID

# Delete Key Pair
aws ec2 delete-key-pair --key-name nexus-ai-key
rm ~/.ssh/nexus-ai-key.pem

# Delete Budget
aws budgets delete-budget \
  --account-id $ACCOUNT_ID \
  --budget-name nexus-ai-budget

echo "All AWS resources deleted"
```

### Step 7.5 — Verify Zero Remaining Cost

```bash
# Check for any running EC2 instances
aws ec2 describe-instances \
  --filters "Name=tag:Name,Values=nexus-ai*,k3s-*" \
            "Name=instance-state-name,Values=running,pending,stopped" \
  --query 'Reservations[].Instances[].{ID:InstanceId,State:State.Name,Name:Tags[?Key==`Name`].Value|[0]}' \
  --output table

# Check S3 buckets
aws s3 ls | grep nexus-ai

# Check ECR repos
aws ecr describe-repositories --query 'repositories[?contains(repositoryName,`nexus`)]'

echo "Cleanup verification complete"
```

---

## Quick Reference

### Useful Commands

```bash
# Check all pods in nexus-ai namespace
kubectl -n nexus-ai get pods -o wide

# Stream backend logs
kubectl -n nexus-ai logs -f deployment/nexus-backend

# Exec into backend container
kubectl -n nexus-ai exec -it deployment/nexus-backend -- bash

# Check resource usage
kubectl -n nexus-ai top pods

# Restart a deployment
kubectl -n nexus-ai rollout restart deployment/nexus-backend

# Check events (for debugging)
kubectl -n nexus-ai get events --sort-by=.lastTimestamp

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
