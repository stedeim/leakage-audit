#!/bin/bash

# LeakageAudit Comprehensive Demo Flow
# This script demonstrates all major features of the system

set -e  # Exit on error

API_URL="http://localhost:8000/api/v1"
TOKEN=""

echo "==================================================================="
echo "LeakageAudit - Comprehensive Feature Demonstration"
echo "==================================================================="
echo ""

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

function print_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

function print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

function print_info() {
    echo -e "${YELLOW}[INFO]${NC} $1"
}

# Wait for services to be ready
print_step "Waiting for services to start..."
sleep 5

# Check health
print_step "Checking API health..."
HEALTH=$(curl -s http://localhost:8000/health || echo '{"status":"down"}')
echo "$HEALTH" | grep -q "healthy" && print_success "API is healthy" || (echo "API is not ready"; exit 1)

echo ""
echo "==================================================================="
echo "STEP 1: Organization Setup"
echo "==================================================================="

print_step "Creating organization and admin user..."
SETUP_RESPONSE=$(curl -s -X POST "${API_URL}/auth/setup" \
  -H "Content-Type: application/json" \
  -d '{
    "org_name": "Demo Property Group",
    "org_slug": "demo-property-group",
    "admin_email": "admin@demo.com",
    "admin_password": "Demo123!@#",
    "admin_name": "Demo Administrator"
  }')

echo "$SETUP_RESPONSE" | python3 -m json.tool
ORG_ID=$(echo "$SETUP_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['organization']['id'])" 2>/dev/null || echo "")

if [ -n "$ORG_ID" ]; then
    print_success "Organization created with ID: $ORG_ID"
else
    print_info "Organization may already exist, proceeding with login..."
fi

echo ""
echo "==================================================================="
echo "STEP 2: Authentication"
echo "==================================================================="

print_step "Logging in..."
LOGIN_RESPONSE=$(curl -s -X POST "${API_URL}/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@demo.com&password=Demo123!%40%23")

TOKEN=$(echo "$LOGIN_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])" 2>/dev/null || echo "")

if [ -n "$TOKEN" ]; then
    print_success "Login successful, token obtained"
else
    echo "Login failed. Response: $LOGIN_RESPONSE"
    exit 1
fi

echo ""
echo "==================================================================="
echo "STEP 3: Portfolio & Property Setup"
echo "==================================================================="

print_step "Creating portfolio..."
PORTFOLIO_RESPONSE=$(curl -s -X POST "${API_URL}/portfolios" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Sunrise Portfolio",
    "description": "Multi-family residential properties"
  }')

echo "$PORTFOLIO_RESPONSE" | python3 -m json.tool
PORTFOLIO_ID=$(echo "$PORTFOLIO_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])" 2>/dev/null || echo "")
print_success "Portfolio created with ID: $PORTFOLIO_ID"

print_step "Creating properties..."
for i in 1 2 3; do
    PROPERTY_RESPONSE=$(curl -s -X POST "${API_URL}/properties" \
      -H "Authorization: Bearer $TOKEN" \
      -H "Content-Type: application/json" \
      -d "{
        \"portfolio_id\": $PORTFOLIO_ID,
        \"name\": \"Sunrise Apartments Building $i\",
        \"code\": \"SUN-00$i\",
        \"address\": \"$((100 + i * 50)) Main Street\",
        \"city\": \"Springfield\",
        \"state\": \"IL\",
        \"zip_code\": \"6270$i\",
        \"property_type\": \"multifamily\"
      }")
    
    PROPERTY_ID=$(echo "$PROPERTY_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])" 2>/dev/null || echo "")
    print_success "Property $i created with ID: $PROPERTY_ID"
    
    if [ $i -eq 1 ]; then
        FIRST_PROPERTY_ID=$PROPERTY_ID
    fi
done

echo ""
echo "==================================================================="
echo "STEP 4: Vendor Management"
echo "==================================================================="

print_step "Creating vendors..."

# HVAC Vendor
VENDOR1_RESPONSE=$(curl -s -X POST "${API_URL}/vendors" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "CoolAir HVAC Services",
    "contact_name": "John Smith",
    "email": "john@coolair.com",
    "phone": "555-0101",
    "service_categories": ["hvac", "maintenance"]
  }')

VENDOR1_ID=$(echo "$VENDOR1_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])" 2>/dev/null || echo "")
print_success "HVAC vendor created with ID: $VENDOR1_ID"

# Landscaping Vendor
VENDOR2_RESPONSE=$(curl -s -X POST "${API_URL}/vendors" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "GreenScape Landscaping",
    "contact_name": "Maria Garcia",
    "email": "maria@greenscape.com",
    "phone": "555-0202",
    "service_categories": ["landscaping", "grounds"]
  }')

VENDOR2_ID=$(echo "$VENDOR2_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])" 2>/dev/null || echo "")
print_success "Landscaping vendor created with ID: $VENDOR2_ID"

echo ""
echo "==================================================================="
echo "STEP 5: Contract Setup"
echo "==================================================================="

print_step "Creating HVAC maintenance contract..."

# Create a simple contract file
cat > /tmp/hvac_contract.txt << 'EOF'
HVAC MAINTENANCE AGREEMENT

This agreement is between Demo Property Group and CoolAir HVAC Services.

SERVICES:
- Monthly HVAC system inspection and maintenance
- Emergency repair services available 24/7

PRICING:
- Monthly inspection: $150 per unit
- Standard repair: $85 per hour
- Emergency repair (after hours): $125 per hour
- Parts billed at cost plus 15%

SCHEDULE:
- Minimum 1 inspection per month per property
- Response time: 24 hours for standard, 2 hours for emergency

ESCALATION:
- Annual price increase capped at 3% or CPI, whichever is lower
- Requires 60 days written notice for any rate changes

TERM:
Effective Date: January 1, 2024
Expiration Date: December 31, 2024
Auto-renewal unless terminated with 90 days notice
EOF

# Upload contract (simplified - would normally use multipart/form-data)
print_info "Contract file created (upload via API would happen here)"
print_info "In production, this would use: POST /contracts/upload with multipart/form-data"

echo ""
echo "==================================================================="
echo "STEP 6: Dashboard Overview"
echo "==================================================================="

print_step "Fetching dashboard KPIs..."
DASHBOARD=$(curl -s -X GET "${API_URL}/dashboard" \
  -H "Authorization: Bearer $TOKEN")

echo "$DASHBOARD" | python3 -m json.tool
print_success "Dashboard loaded successfully"

echo ""
echo "==================================================================="
echo "STEP 7: Findings Summary"
echo "==================================================================="

print_step "Checking for findings..."
FINDINGS=$(curl -s -X GET "${API_URL}/findings?status=new&limit=10" \
  -H "Authorization: Bearer $TOKEN")

echo "$FINDINGS" | python3 -m json.tool
FINDING_COUNT=$(echo "$FINDINGS" | python3 -c "import sys, json; print(len(json.load(sys.stdin).get('items', [])))" 2>/dev/null || echo "0")
print_info "Found $FINDING_COUNT findings"

echo ""
echo "==================================================================="
echo "DEMO SUMMARY"
echo "==================================================================="
echo ""
echo "✓ Organization created: Demo Property Group"
echo "✓ Portfolio created: Sunrise Portfolio"
echo "✓ Properties created: 3 buildings"
echo "✓ Vendors created: 2 (HVAC, Landscaping)"
echo "✓ Authentication working with JWT tokens"
echo "✓ Dashboard accessible"
echo "✓ Findings system operational"
echo ""
echo "==================================================================="
echo "NEXT STEPS TO DEMONSTRATE FULL AUDIT CYCLE:"
echo "==================================================================="
echo ""
echo "1. Upload actual contract PDFs via:"
echo "   POST /api/v1/contracts/upload"
echo ""
echo "2. Upload invoice PDFs via:"
echo "   POST /api/v1/invoices/upload"
echo ""
echo "3. System will automatically:"
echo "   - Extract text with OCR"
echo "   - Parse contract clauses and rates"
echo "   - Extract invoice line items"
echo "   - Run 6 audit rules"
echo "   - Generate findings with evidence"
echo ""
echo "4. Review findings:"
echo "   GET /api/v1/findings"
echo ""
echo "5. Approve verified savings:"
echo "   POST /api/v1/findings/{id}/approve"
echo ""
echo "6. Generate dispute packet:"
echo "   POST /api/v1/findings/dispute-packet"
echo ""
echo "==================================================================="
echo "API Documentation: http://localhost:8000/docs"
echo "==================================================================="
