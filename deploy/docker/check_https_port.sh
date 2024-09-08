#!/bin/sh

echo "Checking if port 443 is in use..."

if command -v lsof >/dev/null 2>&1; then
    if lsof -iTCP:443 -sTCP:LISTEN >/dev/null 2>&1; then
        echo "❌ Port 443 is already in use."
        exit 1
    else
        echo "✅ Port 443 is free."
        exit 0
    fi
elif command -v ss >/dev/null 2>&1; then
    if ss -tuln | grep -q ':443'; then
        echo "❌ Port 443 is already in use."
        exit 1
    else
        echo "✅ Port 443 is free."
        exit 0
    fi
else
    echo "⚠️ Neither lsof nor ss is available. Cannot check port."
    exit 2
fi