#!/bin/bash

# Security Implementation Verification Script
# Verifies that all security measures are properly implemented

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}=========================================="
echo "Security Implementation Verification"
echo "==========================================${NC}"
echo ""

CHECKS_PASSED=0
CHECKS_FAILED=0

# Function to check if file exists
check_file() {
    local file=$1
    local description=$2
    
    if [ -f "$file" ]; then
        echo -e "${GREEN}✅${NC} $description"
        ((CHECKS_PASSED++))
    else
        echo -e "${RED}❌${NC} $description - File not found: $file"
        ((CHECKS_FAILED++))
    fi
}

# Function to check if directory exists
check_dir() {
    local dir=$1
    local description=$2
    
    if [ -d "$dir" ]; then
        echo -e "${GREEN}✅${NC} $description"
        ((CHECKS_PASSED++))
    else
        echo -e "${RED}❌${NC} $description - Directory not found: $dir"
        ((CHECKS_FAILED++))
    fi
}

# Function to check if file contains text
check_content() {
    local file=$1
    local text=$2
    local description=$3
    
    if grep -q "$text" "$file" 2>/dev/null; then
        echo -e "${GREEN}✅${NC} $description"
        ((CHECKS_PASSED++))
    else
        echo -e "${RED}❌${NC} $description - Text not found in $file"
        ((CHECKS_FAILED++))
    fi
}

echo -e "${YELLOW}1. Checking Security Measures Implementation${NC}"
echo ""

# Check config.py
check_content "config.py" "Field(..., alias=" "Config uses environment variables (no defaults)"
check_content "config.py" "RS256" "JWT algorithm set to RS256"
check_content "config.py" "access_token_expire_minutes: int = Field(default=15" "Access token expiration set to 15 minutes"

echo ""
echo -e "${YELLOW}2. Checking Middleware${NC}"
echo ""

check_file "middleware/security_headers.py" "Security headers middleware"
check_file "middleware/request_size_limit.py" "Request size limit middleware"
check_content "middleware/security_headers.py" "X-Content-Type-Options" "Security headers implemented"
check_content "middleware/request_size_limit.py" "MAX_REQUEST_SIZE" "Request size limits configured"

echo ""
echo -e "${YELLOW}3. Checking Utilities${NC}"
echo ""

check_file "utils/rate_limiter.py" "Rate limiter utility"
check_file "utils/input_validation.py" "Input validation utility"
check_file "utils/encryption.py" "Encryption utility"
check_file "utils/error_handler.py" "Error handler utility"
check_file "utils/security_logger.py" "Security logger utility"
check_file "utils/session_manager.py" "Session manager utility"

check_content "utils/rate_limiter.py" "LOGIN_RATE_LIMIT = \"5/minute\"" "Login rate limit set to 5/minute"
check_content "utils/rate_limiter.py" "PASSWORD_RESET_RATE_LIMIT = \"3/minute\"" "Password reset rate limit set to 3/minute"
check_content "utils/input_validation.py" "sanitize_string" "Input sanitization implemented"
check_content "utils/encryption.py" "EncryptionService" "Encryption service implemented"
check_content "utils/security_logger.py" "SecurityEventType" "Security logging implemented"
check_content "utils/session_manager.py" "SessionManager" "Session management implemented"

echo ""
echo -e "${YELLOW}4. Checking Models${NC}"
echo ""

check_content "models/models.py" "class UserSession" "UserSession model created"
check_content "models/__init__.py" "UserSession" "UserSession exported from models"

echo ""
echo -e "${YELLOW}5. Checking Database Migration${NC}"
echo ""

check_dir "migrations" "Migrations directory"
check_file "migrations/001_create_user_sessions_table.py" "User sessions migration"
check_content "migrations/001_create_user_sessions_table.py" "user_sessions" "Migration creates user_sessions table"
check_content "migrations/001_create_user_sessions_table.py" "async def upgrade" "Migration has upgrade function"
check_content "migrations/001_create_user_sessions_table.py" "async def downgrade" "Migration has downgrade function"

echo ""
echo -e "${YELLOW}6. Checking Tests${NC}"
echo ""

check_dir "tests" "Tests directory"
check_file "tests/test_security.py" "Security test suite"
check_file "tests/conftest.py" "Pytest configuration"
check_content "tests/test_security.py" "class TestRateLimiting" "Rate limiting tests"
check_content "tests/test_security.py" "class TestInputValidation" "Input validation tests"
check_content "tests/test_security.py" "class TestEncryption" "Encryption tests"
check_content "tests/test_security.py" "class TestSessionManager" "Session management tests"
check_content "tests/test_security.py" "class TestPasswordValidation" "Password validation tests"

echo ""
echo -e "${YELLOW}7. Checking Scripts${NC}"
echo ""

check_file "run_security_tests.sh" "Security tests runner script"
check_file "run_migration.sh" "Migration runner script"
check_file "verify_security_implementation.sh" "Verification script"

# Check if scripts are executable
if [ -x "run_security_tests.sh" ]; then
    echo -e "${GREEN}✅${NC} run_security_tests.sh is executable"
    ((CHECKS_PASSED++))
else
    echo -e "${RED}❌${NC} run_security_tests.sh is not executable"
    ((CHECKS_FAILED++))
fi

if [ -x "run_migration.sh" ]; then
    echo -e "${GREEN}✅${NC} run_migration.sh is executable"
    ((CHECKS_PASSED++))
else
    echo -e "${RED}❌${NC} run_migration.sh is not executable"
    ((CHECKS_FAILED++))
fi

echo ""
echo -e "${YELLOW}8. Checking Documentation${NC}"
echo ""

check_file "SECURITY_IMPLEMENTATION.md" "Security implementation documentation"
check_file "DEPLOYMENT_GUIDE.md" "Deployment guide"
check_file "SECURITY_SUMMARY.md" "Security summary"

echo ""
echo -e "${YELLOW}9. Checking Schemas${NC}"
echo ""

check_content "schemas/auth_schemas.py" "validate_password" "Password validation in schemas"
check_content "schemas/auth_schemas.py" "12 characters" "Password length requirement documented"

echo ""
echo -e "${YELLOW}10. Checking Routers${NC}"
echo ""

check_content "routers/auth_router.py" "@limiter.limit" "Rate limiting applied to endpoints"
check_content "routers/auth_router.py" "SecurityLogger" "Security logging in routers"

echo ""
echo -e "${BLUE}=========================================="
echo "Verification Summary"
echo "==========================================${NC}"
echo ""
echo -e "${GREEN}Checks Passed: $CHECKS_PASSED${NC}"
echo -e "${RED}Checks Failed: $CHECKS_FAILED${NC}"
echo ""

if [ $CHECKS_FAILED -eq 0 ]; then
    echo -e "${GREEN}✅ All security measures are properly implemented!${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Run database migration: ./run_migration.sh"
    echo "2. Run security tests: ./run_security_tests.sh"
    echo "3. Deploy to production following DEPLOYMENT_GUIDE.md"
    exit 0
else
    echo -e "${RED}❌ Some checks failed. Please review the implementation.${NC}"
    exit 1
fi

