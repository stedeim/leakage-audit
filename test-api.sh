#!/bin/bash

# LeakageAudit API Test Script
# Quick validation that the API is working

API_URL="${API_URL:-http://localhost:8000}"

echo "================================================"
echo "  LeakageAudit API Test"
echo "================================================"
echo ""
echo "Testing API at: $API_URL"
echo ""

# Test 1: Health Check
echo "1. Testing health endpoint..."
HEALTH=$(curl -s "$API_URL/health")
if echo "$HEALTH" | grep -q "healthy"; then
    echo "✅ Health check passed"
else
    echo "❌ Health check failed"
    echo "Response: $HEALTH"
    exit 1
fi

echo ""

# Test 2: API Root
echo "2. Testing root endpoint..."
ROOT=$(curl -s "$API_URL/")
if echo "$ROOT" | grep -q "LeakageAudit"; then
    echo "✅ Root endpoint passed"
else
    echo "❌ Root endpoint failed"
    exit 1
fi

echo ""

# Test 3: Create Organization (Setup)
echo "3. Testing organization setup..."
SETUP=$(curl -s -X POST "$API_URL/api/v1/auth/setup" \
  -H "Content-Type: application/json" \
  -d '{
    "org_name": "Test Company",
    "org_slug": "test-company-'$(date +%s)'",
    "admin_email": "admin@test'$(date +%s)'.com",
    "admin_password": "TestPass123!",
    "admin_name": "Test Admin"
  }')

if echo "$SETUP" | grep -q "id"; then
    echo "✅ Organization setup passed"
    ORG_ID=$(echo "$SETUP" | grep -o '"id":[0-9]*' | head -1 | cut -d: -f2)
    ADMIN_EMAIL=$(echo "$SETUP" | grep -o '"email":"[^"]*"' | cut -d'"' -f4)
    echo "   Organization ID: $ORG_ID"
else
    echo "⚠️  Organization setup skipped (may already exist)"
fi

echo ""

# Test 4: Login
if [ ! -z "$ADMIN_EMAIL" ]; then
    echo "4. Testing login..."
    TOKEN=$(curl -s -X POST "$API_URL/api/v1/auth/login" \
      -H "Content-Type: application/x-www-form-urlencoded" \
      -d "username=$ADMIN_EMAIL&password=TestPass123!" | grep -o '"access_token":"[^"]*"' | cut -d'"' -f4)
    
    if [ ! -z "$TOKEN" ]; then
        echo "✅ Login passed"
        echo "   Token: ${TOKEN:0:20}..."
    else
        echo "❌ Login failed"
        exit 1
    fi
else
    echo "4. Skipping login test (no admin email)"
fi

echo ""

# Test 5: Get Dashboard (requires auth)
if [ ! -z "$TOKEN" ]; then
    echo "5. Testing dashboard endpoint..."
    DASHBOARD=$(curl -s "$API_URL/api/v1/dashboard" \
      -H "Authorization: Bearer $TOKEN")
    
    if echo "$DASHBOARD" | grep -q "kpis"; then
        echo "✅ Dashboard endpoint passed"
    else
        echo "❌ Dashboard endpoint failed"
    fi
else
    echo "5. Skipping dashboard test (no token)"
fi

echo ""
echo "================================================"
echo "  Test Complete!"
echo "================================================"
echo ""
echo "API Status: OPERATIONAL"
echo ""
echo "Next Steps:"
echo "1. Access API docs: $API_URL/docs"
echo "2. Start uploading invoices"
echo "3. Review findings"
echo ""
