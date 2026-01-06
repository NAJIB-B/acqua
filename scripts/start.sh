#!/bin/bash
# Auth Service Service Start Script Template
# This template generates start.sh for individual services
# Values are injected during deployment from application.properties using token-utility

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 Starting Auth Service...${NC}"

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate > /dev/null 2>&1
else
    echo -e "${RED}❌ Error: Virtual environment not found. Run ./scripts/build.sh first.${NC}"
    exit 1
fi

# Validate main.py exists
if [ ! -f "main.py" ]; then
    echo -e "${RED}❌ Error: main.py not found.${NC}"
    exit 1
fi

# Configure rolling daily log file
# Logs go to the deployment logs directory (../logs relative to service deployment directory)
LOG_DATE=$(date +%Y-%m-%d)
# Determine log directory: if we're in deploy/<env>/<service>, use ../logs; otherwise use local logs
if [[ "$(pwd)" =~ /deploy/[^/]+/ ]]; then
    # We're in a deployment directory
    LOG_DIR="../logs"
else
    # We're in the build area, use local logs directory
    LOG_DIR="logs"
fi
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/auth_service-${LOG_DATE}.log"

# Load environment variables from .env if it exists (allows runtime overrides)
set -a
[ -f .env ] && . .env
set +a

# Export configuration values (injected during deployment, can be overridden by .env)
export DB_HOST="${DB_HOST:-govcon-1.cwjbmcfdk9qo.us-east-1.rds.amazonaws.com}"
export DB_PORT="${DB_PORT:-5432}"
export DB_NAME="${DB_NAME:-postgres}"
export DB_USER="${DB_USER:-alpha}"
export DB_PASSWORD="${DB_PASSWORD:-5t3r2i66123}"
export CORS_ORIGINS="${CORS_ORIGINS:-http://localhost:10900,http://127.0.0.1:10900}"

# Set service configuration (injected during deployment, can be overridden by .env)
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-10902}"
WORKERS="${WORKERS:-2}"
RELOAD="${RELOAD:-false}"

echo "Starting FastAPI application on $HOST:$PORT with $WORKERS worker(s)..."
echo "Using Python: $(python --version)"

# Pre-check: ensure port is free
if lsof -ti:$PORT >/dev/null 2>&1; then
    echo -e "${RED}⚠️  Port $PORT is already in use. Stop the existing process or free the port, then retry.${NC}"
    exit 1
fi

# Validate that main.py can be imported
echo "Validating application configuration..."
python -c "import main; print('Application configuration validated')" || {
    echo -e "${RED}Error: Failed to validate application configuration${NC}"
    exit 1
}

# Start the FastAPI application with uvicorn
echo "Starting application..."
if [ "$RELOAD" = "true" ]; then
    nohup uvicorn main:app --host $HOST --port $PORT --reload > "$LOG_FILE" 2>&1 &
else
    nohup uvicorn main:app --host $HOST --port $PORT --workers $WORKERS > "$LOG_FILE" 2>&1 &
fi

APP_PID=$!

# Wait a moment to see if the process starts successfully
sleep 2

# Verify the process is still running
if ! ps -p $APP_PID > /dev/null 2>&1; then
    echo -e "${RED}Error: Application failed to start. Check logs for details.${NC}"
    exit 1
fi

# Save PID to file
echo $APP_PID > .app.pid

echo -e "${GREEN}✅ Auth Service started successfully!${NC}"
echo "PID: $APP_PID (saved to .app.pid)"
echo "📝 Logs: $LOG_FILE"
echo "🌐 API Documentation: http://$HOST:$PORT/docs"
echo ""
echo "💡 Use 'tail -f $LOG_FILE' to view logs"
echo "To stop the application, run: ./scripts/stop.sh"

