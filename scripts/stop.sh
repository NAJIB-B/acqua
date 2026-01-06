#!/bin/bash
# Stop script for Auth Service Service

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

PORT=10902

echo -e "${BLUE}🛑 Stopping Auth Service...${NC}"

# Check PID file first
PID_FILE=".app.pid"
if [ -f "$PID_FILE" ]; then
    PID=$(cat "$PID_FILE")
    if ps -p $PID > /dev/null 2>&1; then
        echo "Found process with PID $PID from PID file"

        # Kill the entire process group (parent + all worker children)
        # This is critical for uvicorn with --workers flag
        PGID=$(ps -o pgid= -p $PID | tr -d ' ')
        if [ -n "$PGID" ]; then
            echo "Stopping process group $PGID (includes all uvicorn workers)..."
            kill -TERM -$PGID 2>/dev/null || true
            sleep 3

            # Check if still running
            if ps -p $PID > /dev/null 2>&1; then
                echo "Force stopping process group..."
                kill -KILL -$PGID 2>/dev/null || true
                sleep 1
            fi
        else
            # Fallback to single process kill
            kill -TERM $PID 2>/dev/null || kill -KILL $PID 2>/dev/null
            sleep 2

            if ps -p $PID > /dev/null 2>&1; then
                echo "Force stopping..."
                kill -KILL $PID 2>/dev/null || true
            fi
        fi

        rm -f "$PID_FILE"
        echo -e "${GREEN}✅ Auth Service stopped${NC}"
        exit 0
    else
        rm -f "$PID_FILE"
    fi
fi

# Fallback: check by port
PID=$(lsof -ti:$PORT 2>/dev/null || true)

if [ -n "$PID" ]; then
    echo "Found process on port $PORT (PID: $PID)"
    kill -TERM $PID 2>/dev/null || kill -KILL $PID 2>/dev/null
    sleep 2
    
    if lsof -ti:$PORT >/dev/null 2>&1; then
        echo "Force stopping..."
        kill -KILL $PID 2>/dev/null || true
    fi
    
    echo -e "${GREEN}✅ Auth Service stopped${NC}"
else
    echo -e "${YELLOW}Auth Service is not running${NC}"
fi

