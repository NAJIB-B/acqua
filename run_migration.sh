#!/bin/bash

# Database Migration Runner for AUTH_SERVICE
# This script runs database migrations

set -e

echo "=========================================="
echo "AUTH_SERVICE Database Migration"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check if required environment variables are set
if [ -z "$DB_HOST" ] || [ -z "$DB_PORT" ] || [ -z "$DB_NAME" ] || [ -z "$DB_USER" ] || [ -z "$DB_PASSWORD" ]; then
    echo -e "${RED}❌ Error: Required environment variables not set${NC}"
    echo ""
    echo "Required environment variables:"
    echo "  - DB_HOST"
    echo "  - DB_PORT"
    echo "  - DB_NAME"
    echo "  - DB_USER"
    echo "  - DB_PASSWORD"
    echo ""
    echo "Example:"
    echo "  export DB_HOST=localhost"
    echo "  export DB_PORT=5432"
    echo "  export DB_NAME=intaris"
    echo "  export DB_USER=postgres"
    echo "  export DB_PASSWORD=your_password"
    exit 1
fi

echo -e "${BLUE}Database Configuration:${NC}"
echo "  Host: $DB_HOST"
echo "  Port: $DB_PORT"
echo "  Database: $DB_NAME"
echo "  User: $DB_USER"
echo ""

# Determine migration direction
MIGRATION_DIR="migrations"
MIGRATION_FILE="001_create_user_sessions_table.py"

if [ "$1" == "downgrade" ]; then
    echo -e "${YELLOW}Running downgrade migration...${NC}"
    python3 "$MIGRATION_DIR/$MIGRATION_FILE" downgrade
    echo -e "${GREEN}✅ Downgrade migration completed!${NC}"
else
    echo -e "${YELLOW}Running upgrade migration...${NC}"
    python3 "$MIGRATION_DIR/$MIGRATION_FILE" upgrade
    echo -e "${GREEN}✅ Upgrade migration completed!${NC}"
fi

echo ""
echo "Migration completed successfully!"
echo ""

