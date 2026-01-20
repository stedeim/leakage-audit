# LeakageAudit - Vendor Overbilling Detection Platform

A production-ready SaaS application that detects vendor overbilling and contract leakage for property owners and operators.

## 🚀 Features

### Core Capabilities
- **Multi-tenant SaaS** with role-based access control
- **Automated OCR Processing** for contracts and invoices
- **6 Intelligent Audit Rules** detecting overbilling
- **Evidence-Based Findings** with calculations
- **Dispute Packet PDF Generation** for vendors
- **CFO-Ready Dashboard** with verified savings KPIs
- **Approval Workflow** for financial validation

### Audit Detection Rules
1. Contract rate mismatch
2. Unauthorized price escalation
3. Duplicate invoice detection
4. Duplicate line item detection
5. Frequency/service compliance checks
6. Emergency charge misclassification

## 📋 Requirements

- Docker & Docker Compose
- 4GB+ RAM
- 10GB+ disk space

## 🏃 Quick Start

### 1. Setup
```bash
cd leakage-audit
cp .env.example .env
# Edit .env and set SECRET_KEY
```

### 2. Start Services
```bash
docker-compose up -d
```

This starts:
- PostgreSQL (port 5432)
- Redis (port 6379)
- Backend API (port 8000)
- Frontend (port 3000)

### 3. Initialize Organization
```bash
curl -X POST "http://localhost:8000/api/v1/auth/setup" \
  -H "Content-Type: application/json" \
  -d '{
    "org_name": "My Company",
    "org_slug": "my-company",
    "admin_email": "admin@example.com",
    "admin_password": "SecurePass123!",
    "admin_name": "Admin User"
  }'
```

### 4. Access Application
- Frontend: http://localhost:3000
- API Docs: http://localhost:8000/docs

## 🔧 Development

### Backend Only
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Run Tests
```bash
cd backend
pytest
```

## 📊 Usage Workflow

1. **Setup** - Add portfolios, properties, vendors
2. **Upload Contracts** - System extracts clauses and rates
3. **Upload Invoices** - Automatic OCR and audit processing
4. **Review Findings** - View evidence and calculations
5. **Approve Savings** - Verify legitimate findings
6. **Generate Reports** - Create dispute packets for vendors
7. **Monitor Dashboard** - Track ROI and compliance

## 🔐 Security

- JWT authentication with bcrypt
- Role-based access control (RBAC)
- Multi-tenant data isolation
- Audit logging for all actions
- Input validation with Pydantic
- SQL injection protection via ORM

## 📁 Project Structure

```
leakage-audit/
├── backend/
│   ├── app/
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── api/             # FastAPI routes
│   │   ├── services/        # Business logic
│   │   ├── audit_engine/    # Detection rules
│   │   ├── utils/           # Helpers
│   │   └── main.py          # App entry
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                 # Next.js frontend (template)
├── docker-compose.yml
├── .env.example
└── README.md
```

## 🎯 Key Components

### Backend (3,700+ lines)
- **FastAPI** REST API
- **SQLAlchemy** with PostgreSQL
- **Tesseract OCR** for document processing
- **ReportLab** for PDF generation
- **Comprehensive audit engine** with 6 rules

### Data Model
- Organizations (multi-tenant)
- Users with RBAC
- Portfolios & Properties
- Vendors & Contracts (with clauses and rates)
- Invoices (with line items)
- Findings (with evidence)
- Approvals & Audit Logs

## 📈 How Savings Work

### Calculation
- **One-time**: Immediate overcharges
- **Recurring**: Annualized ongoing issues
- **Verified**: Only approved findings count

### Billing
```
Monthly Fee = Base Fee + (Verified Annual Savings × Share %) / 12
Default Share: 20%
```

## 🚀 Deployment

### Production Checklist
1. Set strong `SECRET_KEY` in .env
2. Set `DEBUG=false`
3. Use managed PostgreSQL
4. Configure S3 for file storage
5. Set up load balancer
6. Enable monitoring (Sentry, Datadog)

### Scale Backend
```bash
docker-compose up -d --scale backend=3
```

## 📖 API Documentation

Interactive API docs at: http://localhost:8000/docs

### Key Endpoints
- `POST /api/v1/auth/login` - Login
- `POST /api/v1/invoices/upload` - Upload invoice
- `GET /api/v1/findings` - List findings
- `POST /api/v1/findings/{id}/approve` - Approve finding
- `POST /api/v1/findings/dispute-packet` - Generate PDF
- `GET /api/v1/dashboard` - Get KPIs

## 🐛 Troubleshooting

### Reset Database
```bash
docker-compose down -v
docker-compose up -d
```

### View Logs
```bash
docker-compose logs backend
docker-compose logs postgres
```

### OCR Issues
```bash
docker-compose exec backend tesseract --version
```

## 📦 Tech Stack

**Backend**: Python 3.11, FastAPI, PostgreSQL, Redis, SQLAlchemy, Tesseract, ReportLab
**Frontend**: Next.js 14, TypeScript, React, Tailwind CSS
**Infrastructure**: Docker, Docker Compose

## 🗺️ Roadmap

### v1.1
- Email forwarding for invoices
- QuickBooks/Yardi integration
- Mobile app
- Advanced reporting

### v1.2
- ML-powered clause extraction
- Automated vendor notifications
- Portfolio benchmarking

## 📄 License

Proprietary - All rights reserved

## 🙋 Support

- Issues: GitHub Issues
- Email: support@leakageaudit.com

---

**Version 1.0.0** - Production-ready MVP with full audit engine and dispute packet generation
