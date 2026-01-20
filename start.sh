#!/bin/bash

# LeakageAudit Quick Start Script
# This script helps you get started quickly

set -e

echo "================================================"
echo "  LeakageAudit - Quick Start"
echo "================================================"
echo ""

# Check Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "✅ Docker and Docker Compose are installed"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    
    # Generate a random SECRET_KEY
    SECRET_KEY=$(openssl rand -hex 32 2>/dev/null || echo "CHANGE_THIS_SECRET_KEY_IN_PRODUCTION")
    
    # Update SECRET_KEY in .env
    if command -v sed &> /dev/null; then
        sed -i.bak "s/change-this-to-a-random-secret-key-in-production/$SECRET_KEY/" .env
        rm -f .env.bak
        echo "✅ Generated random SECRET_KEY"
    else
        echo "⚠️  Please manually set SECRET_KEY in .env file"
    fi
else
    echo "✅ .env file already exists"
fi

echo ""
echo "🚀 Starting services..."
docker-compose up -d

echo ""
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check if services are running
if docker-compose ps | grep -q "Up"; then
    echo "✅ Services are running!"
else
    echo "❌ Some services failed to start. Check logs with: docker-compose logs"
    exit 1
fi

echo ""
echo "================================================"
echo "  Setup Complete!"
echo "================================================"
echo ""
echo "Services:"
echo "  - Frontend:  http://localhost:3000"
echo "  - Backend:   http://localhost:8000"
echo "  - API Docs:  http://localhost:8000/docs"
echo ""
echo "Next Steps:"
echo "1. Create your organization and admin user:"
echo ""
echo "   curl -X POST \"http://localhost:8000/api/v1/auth/setup\" \\"
echo "     -H \"Content-Type: application/json\" \\"
echo "     -d '{"
echo "       \"org_name\": \"My Company\","
echo "       \"org_slug\": \"my-company\","
echo "       \"admin_email\": \"admin@example.com\","
echo "       \"admin_password\": \"SecurePass123!\","
echo "       \"admin_name\": \"Admin User\""
echo "     }'"
echo ""
echo "2. Login at http://localhost:3000"
echo ""
echo "Useful Commands:"
echo "  - Stop:    docker-compose down"
echo "  - Logs:    docker-compose logs -f backend"
echo "  - Reset:   docker-compose down -v && docker-compose up -d"
echo ""
echo "📖 See README.md for full documentation"
echo ""
