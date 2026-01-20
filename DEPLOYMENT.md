# LeakageAudit - Deployment & Operations Guide

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Local Development](#local-development)
3. [Production Deployment](#production-deployment)
4. [Database Management](#database-management)
5. [Monitoring & Logging](#monitoring--logging)
6. [Backup & Recovery](#backup--recovery)
7. [Security Best Practices](#security-best-practices)
8. [Troubleshooting](#troubleshooting)

## Architecture Overview

### Components
```
┌─────────────┐      ┌──────────────┐      ┌──────────────┐
│   Nginx     │──────▶│   Frontend   │──────▶│   Backend    │
│ (Optional)  │      │   (Next.js)  │      │   (FastAPI)  │
└─────────────┘      └──────────────┘      └──────────────┘
                                                     │
                              ┌──────────────────────┼──────────────┐
                              │                      │              │
                        ┌─────▼──────┐        ┌─────▼──────┐  ┌───▼────┐
                        │ PostgreSQL │        │   Redis    │  │  S3/   │
                        │            │        │  (Cache)   │  │ Storage│
                        └────────────┘        └────────────┘  └────────┘
```

### Technology Stack
- **Frontend**: Next.js 14, React, TypeScript, Tailwind CSS
- **Backend**: Python 3.11, FastAPI, SQLAlchemy
- **Database**: PostgreSQL 15
- **Cache**: Redis 7
- **OCR**: Tesseract
- **Storage**: S3-compatible (AWS S3, MinIO, etc.)

## Local Development

### Prerequisites
```bash
# Required
- Docker 20.10+
- Docker Compose 2.0+

# Optional (for non-Docker development)
- Python 3.11+
- Node.js 18+
- PostgreSQL 15
- Redis 7
```

### Quick Start
```bash
# Clone repository
git clone <repository-url>
cd leakage-audit

# Setup environment
cp .env.example .env

# Generate secret key
python -c "import secrets; print(secrets.token_hex(32))"
# Copy output to SECRET_KEY in .env

# Start services
./start.sh
# OR
docker-compose up -d

# Check status
docker-compose ps
docker-compose logs -f backend
```

### Non-Docker Development

#### Backend
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install system dependencies (Ubuntu/Debian)
sudo apt-get install tesseract-ocr poppler-utils

# Start PostgreSQL and Redis locally or via Docker
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=leakage postgres:15
docker run -d -p 6379:6379 redis:7-alpine

# Run migrations (if using Alembic)
alembic upgrade head

# Start server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend
```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build
npm start
```

## Production Deployment

### Environment Variables

**Critical Security Settings:**
```bash
# MUST CHANGE in production
SECRET_KEY=<generate-with-python-secrets>
DEBUG=false

# Database - Use managed service
DATABASE_URL=postgresql://user:pass@prod-db.example.com:5432/leakage_audit

# Redis - Use managed service
REDIS_URL=redis://prod-redis.example.com:6379/0

# CORS - Set your production domains
BACKEND_CORS_ORIGINS=["https://app.yourcompany.com"]

# File Storage - Use S3
AWS_ACCESS_KEY_ID=<your-key>
AWS_SECRET_ACCESS_KEY=<your-secret>
AWS_S3_BUCKET=leakage-audit-uploads
AWS_REGION=us-east-1
```

### AWS Deployment

#### 1. Database Setup (RDS)
```bash
# Create PostgreSQL RDS instance
aws rds create-db-instance \
  --db-instance-identifier leakage-audit-db \
  --db-instance-class db.t3.medium \
  --engine postgres \
  --engine-version 15.4 \
  --master-username leakage_admin \
  --master-user-password <secure-password> \
  --allocated-storage 100 \
  --storage-encrypted \
  --backup-retention-period 7 \
  --vpc-security-group-ids sg-xxxxxx

# Create database
psql -h <rds-endpoint> -U leakage_admin -d postgres
CREATE DATABASE leakage_audit;
```

#### 2. Redis Setup (ElastiCache)
```bash
aws elasticache create-cache-cluster \
  --cache-cluster-id leakage-audit-redis \
  --cache-node-type cache.t3.medium \
  --engine redis \
  --num-cache-nodes 1 \
  --security-group-ids sg-xxxxxx
```

#### 3. S3 Bucket
```bash
# Create bucket
aws s3 mb s3://leakage-audit-uploads

# Set lifecycle policy
aws s3api put-bucket-lifecycle-configuration \
  --bucket leakage-audit-uploads \
  --lifecycle-configuration file://s3-lifecycle.json

# s3-lifecycle.json
{
  "Rules": [{
    "Id": "DeleteOldInvoices",
    "Status": "Enabled",
    "Prefix": "invoices/",
    "Expiration": {"Days": 2555}
  }]
}
```

#### 4. ECS Deployment
```bash
# Build and push Docker images
docker build -t leakage-audit-backend:latest ./backend
docker tag leakage-audit-backend:latest \
  <account-id>.dkr.ecr.us-east-1.amazonaws.com/leakage-audit-backend:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/leakage-audit-backend:latest

# Create ECS task definition
aws ecs register-task-definition --cli-input-json file://ecs-task-def.json

# Create ECS service
aws ecs create-service \
  --cluster leakage-audit-cluster \
  --service-name backend \
  --task-definition leakage-audit-backend:1 \
  --desired-count 2 \
  --load-balancers targetGroupArn=<tg-arn>,containerName=backend,containerPort=8000
```

### Kubernetes Deployment

#### 1. ConfigMap for Environment
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: leakage-audit-config
data:
  DATABASE_URL: "postgresql://user:pass@postgres-service:5432/leakage_audit"
  REDIS_URL: "redis://redis-service:6379/0"
  DEBUG: "false"
```

#### 2. Secret for Sensitive Data
```yaml
apiVersion: v1
kind: Secret
metadata:
  name: leakage-audit-secrets
type: Opaque
stringData:
  SECRET_KEY: "<your-secret-key>"
  AWS_ACCESS_KEY_ID: "<your-key>"
  AWS_SECRET_ACCESS_KEY: "<your-secret>"
```

#### 3. Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: leakage-audit-backend
spec:
  replicas: 3
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
    spec:
      containers:
      - name: backend
        image: leakage-audit-backend:latest
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: leakage-audit-config
        - secretRef:
            name: leakage-audit-secrets
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
```

## Database Management

### Migrations (Alembic)

```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1

# Show current revision
alembic current
```

### Backup

```bash
# Full backup
pg_dump -h <host> -U <user> leakage_audit > backup_$(date +%Y%m%d).sql

# Restore
psql -h <host> -U <user> leakage_audit < backup_20240119.sql

# Automated daily backups (cron)
0 2 * * * pg_dump leakage_audit | gzip > /backups/db_$(date +\%Y\%m\%d).sql.gz
```

## Monitoring & Logging

### Application Monitoring

#### Sentry Integration
```python
# backend/app/main.py
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

sentry_sdk.init(
    dsn="<your-sentry-dsn>",
    integrations=[FastApiIntegration()],
    traces_sample_rate=0.1,
)
```

#### Datadog APM
```bash
# Install ddtrace
pip install ddtrace

# Run with tracing
ddtrace-run uvicorn app.main:app
```

### Logging

```python
# Structured logging configuration
import logging
import json

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_data = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
        }
        return json.dumps(log_data)

handler = logging.StreamHandler()
handler.setFormatter(JSONFormatter())
logging.root.addHandler(handler)
```

### Metrics

```bash
# Prometheus metrics endpoint
GET /metrics

# Key metrics:
- http_requests_total
- http_request_duration_seconds
- findings_created_total
- invoices_processed_total
- ocr_processing_duration_seconds
```

## Backup & Recovery

### Database Backups

**Automated (AWS RDS):**
- Automatic daily backups (retention: 7-35 days)
- Point-in-time recovery
- Cross-region replication

**Manual Backups:**
```bash
# Create snapshot
aws rds create-db-snapshot \
  --db-instance-identifier leakage-audit-db \
  --db-snapshot-identifier manual-backup-$(date +%Y%m%d)

# Restore from snapshot
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier leakage-audit-db-restored \
  --db-snapshot-identifier manual-backup-20240119
```

### File Storage Backups

**S3 Versioning:**
```bash
# Enable versioning
aws s3api put-bucket-versioning \
  --bucket leakage-audit-uploads \
  --versioning-configuration Status=Enabled

# Cross-region replication
aws s3api put-bucket-replication \
  --bucket leakage-audit-uploads \
  --replication-configuration file://replication.json
```

## Security Best Practices

### 1. Network Security
- Use VPC with private subnets
- Security groups with least privilege
- WAF for public endpoints
- TLS 1.3 for all connections

### 2. Authentication & Authorization
- Strong password policies (min 12 chars)
- JWT tokens with short expiration (24h)
- Refresh tokens for extended sessions
- MFA for admin accounts (future)

### 3. Data Protection
- Encryption at rest (AES-256)
- Encryption in transit (TLS 1.3)
- PII data handling compliance
- Regular security audits

### 4. Application Security
- Input validation on all endpoints
- SQL injection protection (ORM)
- XSS prevention
- CSRF protection
- Rate limiting
- DDoS protection (CloudFlare/WAF)

### 5. Secrets Management
```bash
# Use AWS Secrets Manager
aws secretsmanager create-secret \
  --name leakage-audit/prod/db \
  --secret-string '{"username":"admin","password":"<secure>"}'

# Or HashiCorp Vault
vault kv put secret/leakage-audit/db password=<secure>
```

## Troubleshooting

### Common Issues

#### 1. Database Connection Errors
```bash
# Check connectivity
telnet db-host 5432

# Check credentials
psql -h db-host -U username -d leakage_audit

# Check max connections
SELECT max_connections FROM pg_settings;
SELECT count(*) FROM pg_stat_activity;
```

#### 2. OCR Failures
```bash
# Verify Tesseract
tesseract --version

# Check file permissions
ls -la /tmp/leakage-audit/uploads

# Test OCR manually
tesseract invoice.pdf output
```

#### 3. Memory Issues
```bash
# Check memory usage
docker stats

# Increase memory limit
docker-compose.yml:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G
```

#### 4. Performance Issues
```bash
# Check slow queries
SELECT query, mean_exec_time 
FROM pg_stat_statements 
ORDER BY mean_exec_time DESC 
LIMIT 10;

# Add indexes
CREATE INDEX idx_invoice_date ON invoices(invoice_date);
CREATE INDEX idx_finding_status ON findings(status);
```

### Health Checks

```bash
# API health
curl http://localhost:8000/health

# Database health
docker-compose exec postgres pg_isready

# Redis health
docker-compose exec redis redis-cli ping

# Full system check
docker-compose ps
docker-compose logs --tail=50
```

### Log Analysis

```bash
# View logs
docker-compose logs -f backend

# Search for errors
docker-compose logs backend | grep ERROR

# Export logs
docker-compose logs backend > backend-logs.txt
```

## Maintenance

### Routine Tasks

**Daily:**
- Monitor error rates
- Check disk space
- Review slow queries

**Weekly:**
- Review findings accuracy
- Check OCR quality
- Analyze user activity

**Monthly:**
- Update dependencies
- Review security logs
- Performance optimization
- Cost analysis

### Updates

```bash
# Backend updates
cd backend
pip list --outdated
pip install -U <package>

# Frontend updates
cd frontend
npm outdated
npm update
```

## Support Contacts

- **Technical Issues**: tech@leakageaudit.com
- **Security Issues**: security@leakageaudit.com
- **On-Call**: +1-555-0123 (PagerDuty)

---

**Last Updated**: January 2024
**Version**: 1.0.0
