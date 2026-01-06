#!/bin/bash
# Status script for Auth Service Service

PORT=10902

if lsof -ti:$PORT >/dev/null 2>&1; then
    echo "✅ Auth Service is running on port $PORT"
    PID=$(lsof -ti:$PORT)
    echo "   PID: $PID"
else
    echo "❌ Auth Service is not running"
fi

