# 🎯 LeakageAudit - Quick Reference Card

## 📥 Download

**Download URL**: https://www.genspark.ai/api/files/s/G7ckhHsU

## ⚡ Quick Start (3 Commands)

```bash
# 1. Extract
tar -xzf leakage-audit-ready-to-run.tar.gz
cd leakage-audit

# 2. Start
./start.sh

# 3. Setup Admin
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

## 🌐 URLs

| Service | URL |
|---------|-----|
| **Frontend** | http://localhost:3000 |
| **API Docs** | http://localhost:8000/docs |
| **Backend** | http://localhost:8000 |
| **Health** | http://localhost:8000/health |

## 🔑 Default Credentials

After running setup:
- **Email**: `admin@example.com`
- **Password**: `SecurePass123!`

## 📝 Essential Commands

```bash
# Start
./start.sh
docker-compose up -d

# Stop
docker-compose down

# Logs
docker-compose logs -f backend

# Demo
./demo-flow.sh

# Test
./test-api.sh

# Status
docker-compose ps

# Reset Everything
docker-compose down -v && docker-compose up -d

# Backup Database
docker-compose exec postgres pg_dump -U leakage leakage_audit > backup.sql
```

## 🧪 API Testing

```bash
# Login
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -d "username=admin@example.com&password=SecurePass123!"

# Get Dashboard (replace YOUR_TOKEN)
curl -X GET "http://localhost:8000/api/v1/dashboard" \
  -H "Authorization: Bearer YOUR_TOKEN"

# List Findings
curl -X GET "http://localhost:8000/api/v1/findings" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 🔧 Troubleshooting

| Problem | Solution |
|---------|----------|
| Port in use | `lsof -ti:3000 \| xargs kill -9` |
| Service not starting | `docker-compose logs backend` |
| Database error | `docker-compose restart postgres` |
| Need clean start | `docker-compose down -v && docker-compose up -d` |

## 🎯 The 6 Audit Rules

1. ✅ **Rate Mismatch** - Invoice vs contract rates
2. ✅ **Unauthorized Escalation** - Price increases
3. ✅ **Duplicate Invoices** - Same invoice twice
4. ✅ **Duplicate Line Items** - Repeated charges
5. ✅ **Frequency Violations** - Service frequency
6. ✅ **Emergency Misclassification** - Billing abuse

## 📊 Tech Stack

- **Backend**: Python + FastAPI + PostgreSQL + Redis
- **Frontend**: Next.js 14 + React + TypeScript
- **OCR**: Tesseract + pdfplumber
- **PDF**: ReportLab

## 📚 Documentation Files

| File | Description |
|------|-------------|
| **LOCAL_SETUP_GUIDE.md** | Complete setup instructions |
| **QUICKSTART.md** | 5-minute quick start |
| **FEATURE_SHOWCASE.md** | All features explained |
| **README.md** | Complete user manual |
| **DEPLOYMENT.md** | Production deployment |

## 💾 System Requirements

**Minimum:**
- 2 CPU cores
- 4 GB RAM
- 10 GB disk
- Docker 20.x+

**Recommended:**
- 4 CPU cores
- 8 GB RAM
- 20 GB disk
- Docker 24.x+

## 🚨 Before Production

1. Change `SECRET_KEY` in `.env`
2. Set `DEBUG=false`
3. Update database passwords
4. Configure CORS origins
5. Use strong admin password

## 🎬 Demo Flow

```bash
# Run automated demo with sample data
./demo-flow.sh

# This creates:
# - Demo organization
# - Sample portfolios & properties
# - Test vendors
# - Example contracts
# - Sample invoices
# - Audit findings
```

## 📞 Support

- **Technical**: Check logs first
- **Features**: Read FEATURE_SHOWCASE.md
- **API**: http://localhost:8000/docs
- **Email**: support@leakageaudit.com

## ✅ Success Checklist

- [ ] Docker installed and running
- [ ] Archive extracted
- [ ] `./start.sh` executed successfully
- [ ] Health check returns "healthy"
- [ ] Admin user created
- [ ] Can login to frontend
- [ ] Demo flow completes
- [ ] API docs accessible

---

**Version**: 1.0.0  
**Status**: Production-Ready  
**Download**: https://www.genspark.ai/api/files/s/G7ckhHsU

🚀 **Ready to save money by detecting vendor overbilling!**
