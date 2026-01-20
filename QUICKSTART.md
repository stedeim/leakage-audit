# LeakageAudit - 5-Minute Quick Start Guide

Get LeakageAudit up and running in 5 minutes!

## Prerequisites
- Docker Desktop installed and running
- 4GB+ RAM available
- 10GB+ disk space

## Step 1: Start the Application (1 minute)

```bash
cd leakage-audit

# Copy environment file
cp .env.example .env

# Start all services with one command
./start.sh
```

This starts:
- ✅ PostgreSQL database
- ✅ Redis cache
- ✅ Backend API server
- ✅ Frontend web interface

Wait about 30 seconds for all services to be healthy.

## Step 2: Create Your Organization (1 minute)

Run the demo script to set up your organization:

```bash
./demo-flow.sh
```

Or create manually:

```bash
curl -X POST "http://localhost:8000/api/v1/auth/setup" \
  -H "Content-Type: application/json" \
  -d '{
    "org_name": "My Company",
    "org_slug": "my-company",
    "admin_email": "admin@mycompany.com",
    "admin_password": "SecurePassword123!",
    "admin_name": "Admin User"
  }'
```

## Step 3: Access the Application (30 seconds)

Open your browser:

**Frontend Interface**
```
http://localhost:3000
```

**API Documentation**
```
http://localhost:8000/docs
```

Login with:
- Email: admin@mycompany.com
- Password: SecurePassword123!

## Step 4: Test the API (1 minute)

Run the automated API test:

```bash
./test-api.sh
```

This validates:
- ✅ Authentication
- ✅ Organization setup
- ✅ Entity creation
- ✅ Audit engine
- ✅ Dashboard

## Step 5: Understand the Workflow (2 minutes)

### Complete Audit Cycle

```
1. Setup
   → Create portfolios and properties
   → Add vendors
   → Upload contracts (PDF/DOCX)

2. Process Invoices
   → Upload invoice PDFs/images
   → System extracts data with OCR
   → Matches invoices to contracts
   → Runs 6 audit rules automatically

3. Review Findings
   → View detected issues in dashboard
   → See evidence: contract clause + invoice line + math
   → Approve or reject each finding

4. Generate Dispute Packets
   → Select findings for a vendor
   → System creates professional PDF packet
   → Download and send to vendor

5. Track Savings
   → Approved findings = Verified Savings
   → Dashboard shows annual impact
   → Monthly billing based on verified amounts
```

## Key API Endpoints

### Authentication
```bash
# Login
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@mycompany.com&password=SecurePassword123!"
```

### Upload Contract
```bash
curl -X POST "http://localhost:8000/api/v1/contracts/upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@contract.pdf" \
  -F "vendor_id=1" \
  -F "property_id=1" \
  -F "effective_date=2024-01-01"
```

### Upload Invoice
```bash
curl -X POST "http://localhost:8000/api/v1/invoices/upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@invoice.pdf" \
  -F "vendor_id=1" \
  -F "property_id=1"
```

### Get Findings
```bash
curl -X GET "http://localhost:8000/api/v1/findings?status=new" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Approve Finding
```bash
curl -X POST "http://localhost:8000/api/v1/findings/1/approve" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "comment": "Verified against contract",
    "recurring": false
  }'
```

### Get Dashboard
```bash
curl -X GET "http://localhost:8000/api/v1/dashboard" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Generate Dispute Packet
```bash
curl -X POST "http://localhost:8000/api/v1/findings/dispute-packet" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "finding_ids": [1, 2, 3]
  }'
```

## Sample Data (For Testing)

Create test entities via API:

```bash
# 1. Login and save token
TOKEN=$(curl -s -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@mycompany.com&password=SecurePassword123!" \
  | jq -r '.access_token')

# 2. Create portfolio
PORTFOLIO_ID=$(curl -s -X POST "http://localhost:8000/api/v1/portfolios" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name": "Downtown Portfolio", "description": "City properties"}' \
  | jq -r '.id')

# 3. Create property
PROPERTY_ID=$(curl -s -X POST "http://localhost:8000/api/v1/properties" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"portfolio_id\": $PORTFOLIO_ID,
    \"name\": \"Main Street Apartments\",
    \"code\": \"MSA-001\",
    \"address\": \"123 Main St\",
    \"city\": \"Springfield\",
    \"state\": \"IL\",
    \"zip_code\": \"62701\",
    \"property_type\": \"multifamily\"
  }" | jq -r '.id')

# 4. Create vendor
VENDOR_ID=$(curl -s -X POST "http://localhost:8000/api/v1/vendors" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "ACME HVAC Services",
    "contact_name": "John Doe",
    "email": "john@acmehvac.com",
    "phone": "555-1234",
    "service_categories": ["hvac", "maintenance"]
  }' | jq -r '.id')

echo "Created:"
echo "  Portfolio ID: $PORTFOLIO_ID"
echo "  Property ID: $PROPERTY_ID"
echo "  Vendor ID: $VENDOR_ID"
```

## The 6 Audit Rules Explained

LeakageAudit automatically runs these checks on every invoice:

### 1. Rate Mismatch
Compares invoice rates vs contract rates
- **Finds**: Overcharges, undercharges
- **Evidence**: Contract rate table + invoice line

### 2. Unauthorized Escalation
Tracks price increases over time
- **Finds**: Increases beyond contract caps
- **Evidence**: Historical rates + escalation clause

### 3. Duplicate Invoice
Detects same invoice billed twice
- **Finds**: Exact and fuzzy duplicates
- **Evidence**: Both invoices with similarity score

### 4. Duplicate Line Items
Finds duplicate charges within one invoice
- **Finds**: Repeated services on same invoice
- **Evidence**: Line-by-line comparison

### 5. Frequency Compliance
Verifies service frequency matches contract
- **Finds**: Under-service, over-charging
- **Evidence**: Contract terms + claimed frequency

### 6. Emergency Misclassification
Validates emergency vs standard rates
- **Finds**: Standard work billed at emergency rates
- **Evidence**: Work order timestamps + contract definitions

## Troubleshooting

### Services won't start
```bash
# Check Docker is running
docker ps

# Reset everything
docker-compose down -v
docker-compose up -d

# Check logs
docker-compose logs backend
```

### Can't login
```bash
# Verify organization was created
curl http://localhost:8000/api/v1/auth/setup

# Check if already exists (409 error is normal)
```

### OCR not working
```bash
# Verify Tesseract is installed in container
docker-compose exec backend tesseract --version

# Should show: tesseract 5.x.x
```

### Database connection error
```bash
# Wait for database to be ready
docker-compose ps

# Backend should wait automatically, but you can restart:
docker-compose restart backend
```

## Stop the Application

```bash
# Stop all services
docker-compose down

# Stop and remove all data (fresh start)
docker-compose down -v
```

## Next Steps

1. **Read the docs**: Check FEATURE_SHOWCASE.md for detailed capabilities
2. **Production deployment**: See DEPLOYMENT.md for cloud deployment
3. **API integration**: Use /docs endpoint for complete API reference
4. **Customize**: Edit backend/app/config.py for your settings

## Resources

- 📖 Full Documentation: [README.md](README.md)
- 🎯 Feature Details: [FEATURE_SHOWCASE.md](FEATURE_SHOWCASE.md)
- 🚀 Production Deployment: [DEPLOYMENT.md](DEPLOYMENT.md)
- 🔧 API Reference: http://localhost:8000/docs
- 📊 Project Summary: [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)

## Support

- 🐛 Issues: Create GitHub issue
- 💬 Questions: support@leakageaudit.com
- 📧 Email: contact@leakageaudit.com

---

**You're now ready to start auditing vendor invoices!** 🎉

The system is fully operational and ready to detect overbilling.
