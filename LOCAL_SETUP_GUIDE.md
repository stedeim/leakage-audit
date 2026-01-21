# 🚀 LeakageAudit - Local Setup Guide

## 📦 Download & Prerequisites

### Download Your Application

**Download Link**: https://www.genspark.ai/api/files/s/G7ckhHsU

This archive contains:
- Complete LeakageAudit application (3,745+ lines of production code)
- Backend: Python + FastAPI + PostgreSQL + Redis
- Frontend: Next.js 14 + React + TypeScript
- All documentation and scripts
- Docker configuration files

---

## 🔧 Prerequisites

Before starting, ensure you have these installed on your local computer:

### 1. **Docker Desktop** (Required)

**For macOS:**
```bash
# Download from: https://www.docker.com/products/docker-desktop
# Or install with Homebrew:
brew install --cask docker
```

**For Windows:**
- Download: https://www.docker.com/products/docker-desktop
- Install Docker Desktop for Windows
- Enable WSL 2 backend (recommended)

**For Linux:**
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install docker.io docker-compose

# Start Docker service
sudo systemctl start docker
sudo systemctl enable docker

# Add your user to docker group (to avoid using sudo)
sudo usermod -aG docker $USER
# Log out and back in for this to take effect
```

### 2. **Verify Installation**

```bash
# Check Docker
docker --version
# Expected: Docker version 20.x or higher

# Check Docker Compose
docker-compose --version
# Expected: Docker Compose version 2.x or higher

# Test Docker
docker run hello-world
```

---

## 📥 Installation Steps

### Step 1: Extract the Archive

```bash
# Navigate to your preferred directory
cd ~/Projects  # or wherever you want to install

# Extract the archive
tar -xzf leakage-audit-ready-to-run.tar.gz

# Enter the directory
cd leakage-audit

# Verify files
ls -la
```

You should see:
```
.env                    # Environment configuration
.env.example            # Configuration template
docker-compose.yml      # Docker orchestration
start.sh                # Quick start script
demo-flow.sh            # Demo automation
test-api.sh             # API testing script
backend/                # Python FastAPI backend
frontend/               # Next.js frontend
docs/                   # Additional documentation
README.md               # Complete user manual
QUICKSTART.md           # 5-minute setup guide
FEATURE_SHOWCASE.md     # Detailed feature docs
```

### Step 2: Start the Application

```bash
# Make scripts executable
chmod +x start.sh demo-flow.sh test-api.sh

# Start all services (PostgreSQL, Redis, Backend, Frontend)
./start.sh
```

This will:
1. ✅ Check for Docker installation
2. ✅ Create/verify `.env` configuration
3. ✅ Generate random SECRET_KEY
4. ✅ Build Docker images
5. ✅ Start all containers
6. ✅ Wait for services to be healthy

**Expected Output:**
```
================================================
  LeakageAudit - Quick Start
================================================

✅ Docker and Docker Compose are installed
✅ .env file already exists
🚀 Starting services...
⏳ Waiting for services to be ready...
✅ Services are running!

================================================
  Setup Complete!
================================================

Services:
  - Frontend:  http://localhost:3000
  - Backend:   http://localhost:8000
  - API Docs:  http://localhost:8000/docs
```

### Step 3: Create Your Organization & Admin User

```bash
# Create your first organization and admin user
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

**Expected Response:**
```json
{
  "id": 1,
  "email": "admin@example.com",
  "name": "Admin User",
  "role": "admin",
  "organization_id": 1,
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

Save the `access_token` - you'll need it for API calls!

### Step 4: Access the Application

**Frontend (Web UI):**
- URL: http://localhost:3000
- Login with: `admin@example.com` / `SecurePass123!`

**Backend API:**
- URL: http://localhost:8000
- Interactive API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

**Database:**
- PostgreSQL: `localhost:5432`
- Database: `leakage_audit`
- User: `leakage`
- Password: `leakage`

**Redis Cache:**
- URL: `localhost:6379`

---

## 🎬 Run the Demo

The application includes a complete demo with sample data:

```bash
# Run the automated demo flow
./demo-flow.sh
```

This will:
1. Create demo organization
2. Set up portfolios and properties
3. Add sample vendors
4. Upload test contracts
5. Upload sample invoices
6. Generate audit findings
7. Show detected overbilling
8. Generate dispute packets

**View Results:**
- Dashboard: http://localhost:3000/dashboard
- Findings: http://localhost:3000/findings
- API Docs: http://localhost:8000/docs

---

## 🧪 Testing the API

### Manual API Testing

```bash
# Test health endpoint
curl http://localhost:8000/health

# Login
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.com&password=SecurePass123!"

# Get dashboard (replace TOKEN with your access_token)
curl -X GET "http://localhost:8000/api/v1/dashboard" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"

# List findings
curl -X GET "http://localhost:8000/api/v1/findings" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

### Automated API Testing

```bash
# Run the test script
./test-api.sh
```

---

## 🛠️ Common Commands

### Service Management

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# Restart services
docker-compose restart

# View status
docker-compose ps

# View logs (all services)
docker-compose logs -f

# View backend logs only
docker-compose logs -f backend

# View frontend logs only
docker-compose logs -f frontend
```

### Database Management

```bash
# Access PostgreSQL database
docker-compose exec postgres psql -U leakage -d leakage_audit

# Backup database
docker-compose exec postgres pg_dump -U leakage leakage_audit > backup.sql

# Restore database
docker-compose exec -T postgres psql -U leakage leakage_audit < backup.sql

# Reset database (WARNING: Deletes all data!)
docker-compose down -v
docker-compose up -d
```

### Rebuild After Code Changes

```bash
# Rebuild backend
docker-compose build backend
docker-compose up -d backend

# Rebuild frontend
docker-compose build frontend
docker-compose up -d frontend

# Rebuild everything
docker-compose build
docker-compose up -d
```

---

## 🔍 Troubleshooting

### Port Already in Use

**Error:** `Port 3000 is already in use`

**Solution:**
```bash
# Find and kill process using port 3000
lsof -ti:3000 | xargs kill -9

# Or use a different port in docker-compose.yml
ports:
  - "3001:3000"  # Changed from 3000:3000
```

### Services Not Starting

**Check logs:**
```bash
docker-compose logs backend
docker-compose logs postgres
docker-compose logs redis
```

**Common fixes:**
```bash
# 1. Remove old containers and volumes
docker-compose down -v

# 2. Rebuild images
docker-compose build --no-cache

# 3. Start again
docker-compose up -d
```

### Database Connection Issues

**Error:** `could not connect to database`

**Solution:**
```bash
# Wait for PostgreSQL to be ready
docker-compose exec postgres pg_isready -U leakage

# If not ready, restart PostgreSQL
docker-compose restart postgres

# Wait 10 seconds and try again
sleep 10
```

### Frontend Not Loading

**Check if backend is running:**
```bash
curl http://localhost:8000/health
```

**If backend is down:**
```bash
docker-compose logs backend
docker-compose restart backend
```

### Permission Denied Errors

**On Linux:**
```bash
# Fix script permissions
chmod +x start.sh demo-flow.sh test-api.sh

# Fix Docker permissions
sudo usermod -aG docker $USER
# Log out and back in
```

---

## 🔐 Security Configuration

### Before Production Deployment

1. **Change SECRET_KEY** in `.env`:
```bash
# Generate new secret key
openssl rand -hex 32

# Update .env file
SECRET_KEY=your-new-secret-key-here
```

2. **Change Database Passwords** in `.env` and `docker-compose.yml`:
```env
DATABASE_URL=postgresql://leakage:NEW_PASSWORD@postgres:5432/leakage_audit
```

3. **Set DEBUG to false** in `.env`:
```env
DEBUG=false
```

4. **Configure CORS** in `.env`:
```env
BACKEND_CORS_ORIGINS=["https://yourdomain.com"]
```

5. **Use Strong Admin Password:**
- At least 12 characters
- Mix of uppercase, lowercase, numbers, symbols

---

## 📊 System Requirements

### Minimum:
- **CPU**: 2 cores
- **RAM**: 4 GB
- **Disk**: 10 GB free space
- **OS**: macOS, Windows 10+, or Linux

### Recommended:
- **CPU**: 4 cores
- **RAM**: 8 GB
- **Disk**: 20 GB free space (for processing documents)
- **OS**: Latest macOS, Windows 11, or Ubuntu 22.04+

---

## 🎯 What's Included

### Core Features
- ✅ 6 intelligent audit rules detecting overbilling
- ✅ Multi-tenant SaaS with complete data isolation
- ✅ OCR document processing for contracts and invoices
- ✅ Evidence-based findings with calculations
- ✅ Professional PDF dispute packets
- ✅ CFO-ready dashboard with real-time KPIs
- ✅ Approval workflow for verified savings
- ✅ Automated billing based on success fees

### The 6 Audit Rules
1. **Rate Mismatch** - Invoice rates vs contract rates
2. **Unauthorized Escalation** - Price increases beyond caps
3. **Duplicate Invoices** - Same invoice billed multiple times
4. **Duplicate Line Items** - Repeated charges within invoices
5. **Frequency Non-Compliance** - Service frequency violations
6. **Emergency Misclassification** - Standard work billed as emergency

### Technology Stack
- **Backend**: Python 3.11+ FastAPI + PostgreSQL + Redis
- **Frontend**: Next.js 14 + React + TypeScript + Tailwind CSS
- **OCR**: Tesseract + pdfplumber
- **PDF**: ReportLab (professional reports)
- **Deployment**: Docker Compose + Kubernetes ready

### Code Statistics
- **3,745 lines** of production Python code
- **30+ REST API endpoints** with full documentation
- **20+ database tables** with proper relationships
- **100% feature completion** - no placeholders or TODOs

---

## 📚 Documentation

### Quick References
- **QUICKSTART.md** - 5-minute setup guide
- **README.md** - Complete user manual
- **FEATURE_SHOWCASE.md** - Detailed feature documentation
- **DEPLOYMENT.md** - Production deployment guide
- **PROJECT_SUMMARY.md** - Technical implementation details

### Online Resources
- **API Documentation**: http://localhost:8000/docs (when running)
- **Interactive API Testing**: http://localhost:8000/docs
- **OpenAPI Schema**: http://localhost:8000/openapi.json

---

## 🚀 Next Steps

### Immediate (Today)
1. ✅ Extract and start the application
2. ✅ Create your organization and admin user
3. ✅ Run the demo flow
4. ✅ Explore the API documentation
5. ✅ Review sample findings

### This Week
1. Customize branding and settings
2. Create your portfolios and properties
3. Add your vendors
4. Upload actual contracts (if available)
5. Begin invoice processing

### This Month
1. Process real invoices
2. Review and approve findings
3. Generate dispute packets for vendors
4. Track verified savings
5. Measure ROI

---

## 💡 Tips for Success

### Development Workflow
1. Always check logs if something doesn't work: `docker-compose logs -f`
2. Use the API docs for testing: http://localhost:8000/docs
3. Keep PostgreSQL running - it's your data store
4. Back up your database regularly

### Performance Optimization
1. Increase Docker memory allocation to 4GB+ in Docker Desktop settings
2. Use SSD storage for better database performance
3. Monitor disk space - document processing can use significant space
4. Clean up old Docker images: `docker system prune`

### Data Management
1. Regular backups: `docker-compose exec postgres pg_dump -U leakage leakage_audit > backup.sql`
2. Test restore process before you need it
3. Keep backups in multiple locations
4. Document your backup schedule

---

## 🆘 Getting More Help

### Technical Support
- Check troubleshooting section above
- Review logs: `docker-compose logs`
- Check health: `curl http://localhost:8000/health`
- Verify Docker: `docker-compose ps`

### Feature Questions
- Read FEATURE_SHOWCASE.md for detailed explanations
- Check API docs at http://localhost:8000/docs
- Review source code (well-documented)

### Community
- GitHub Issues: Report bugs or request features
- Email Support: support@leakageaudit.com
- Documentation: All markdown files in the project

---

## 📞 Quick Command Reference

```bash
# === ESSENTIAL COMMANDS ===

# Start
./start.sh                          # Start all services

# Stop
docker-compose down                 # Stop all services

# Logs
docker-compose logs -f backend      # View backend logs

# Status
docker-compose ps                   # Check service status

# Demo
./demo-flow.sh                      # Run complete demo

# Test
./test-api.sh                       # Test API endpoints

# Reset
docker-compose down -v              # Stop and delete all data
docker-compose up -d                # Start fresh

# Backup
docker-compose exec postgres pg_dump -U leakage leakage_audit > backup.sql

# === URLS ===

# Frontend
http://localhost:3000

# API Docs
http://localhost:8000/docs

# Health Check
http://localhost:8000/health
```

---

## ✨ Summary

You now have everything you need to run LeakageAudit locally:

✅ Complete application package downloaded  
✅ Docker Compose configuration ready  
✅ Comprehensive setup instructions  
✅ Troubleshooting guide included  
✅ Demo data and automation scripts  
✅ Full documentation available  

**Next Step:** Download the archive, extract it, and run `./start.sh`!

---

**Version**: 1.0.0  
**Last Updated**: January 20, 2026  
**License**: Proprietary - All Rights Reserved

🚀 **Happy Auditing!**
