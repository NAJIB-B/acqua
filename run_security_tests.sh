#!/bin/bash

# Security Tests Runner for AUTH_SERVICE
# This script runs comprehensive security tests

set -e

echo "=========================================="
echo "AUTH_SERVICE Security Tests"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if pytest is installed
if ! command -v pytest &> /dev/null; then
    echo -e "${RED}❌ pytest is not installed${NC}"
    echo "Installing pytest and dependencies..."
    pip install pytest pytest-asyncio pytest-cov
fi

# Set environment variables for testing
export DEBUG=true
export DB_HOST=${DB_HOST:-localhost}
export DB_PORT=${DB_PORT:-5432}
export DB_NAME=${DB_NAME:-test_intaris}
export DB_USER=${DB_USER:-postgres}
export DB_PASSWORD=${DB_PASSWORD:-postgres}
export SECRET_KEY=${SECRET_KEY:-test-secret-key-for-testing-only}
export ENCRYPTION_KEY=${ENCRYPTION_KEY:-test-encryption-key-for-testing}
export ENCRYPTION_SALT=${ENCRYPTION_SALT:-test-salt-for-testing}

echo -e "${YELLOW}Running Security Tests...${NC}"
echo ""

# Run all security tests
echo "1️⃣  Running all security tests..."
pytest tests/test_security.py -v --tb=short

# Run tests by category
echo ""
echo "2️⃣  Running rate limiting tests..."
pytest tests/test_security.py::TestRateLimiting -v --tb=short

echo ""
echo "3️⃣  Running input validation tests..."
pytest tests/test_security.py::TestInputValidation -v --tb=short

echo ""
echo "4️⃣  Running encryption tests..."
pytest tests/test_security.py::TestEncryption -v --tb=short

echo ""
echo "5️⃣  Running session management tests..."
pytest tests/test_security.py::TestSessionManager -v --tb=short

echo ""
echo "6️⃣  Running error handling tests..."
pytest tests/test_security.py::TestErrorHandling -v --tb=short

echo ""
echo "7️⃣  Running security logging tests..."
pytest tests/test_security.py::TestSecurityLogging -v --tb=short

echo ""
echo "8️⃣  Running password validation tests..."
pytest tests/test_security.py::TestPasswordValidation -v --tb=short

# Run with coverage
echo ""
echo -e "${YELLOW}Running tests with coverage...${NC}"
pytest tests/test_security.py --cov=utils --cov=schemas --cov-report=html --cov-report=term

echo ""
echo -e "${GREEN}✅ All security tests completed!${NC}"
echo ""
echo "Coverage report generated in htmlcov/index.html"
echo ""

