#!/usr/bin/env bash

# TRMNL Calendar Plugin - Testing Script

set -e

echo "TRMNL Calendar Plugin - Test Suite"
echo ""

# Check if virtual environment exists
if [ ! -d .venv ]; then
    echo "Warning: Virtual environment not found. Run ./start.sh first."
    exit 1
fi

# Activate virtual environment
source .venv/bin/activate

# Load environment variables if .env exists
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Set PYTHONPATH to include the project root
export PYTHONPATH="${PWD}:${PYTHONPATH}"

# Run pytest
echo "Running unit tests..."
pytest -v

echo ""
echo "Tests completed!"
echo ""

# Check if server is running on port 9680
PORT=9680
if curl -s "http://127.0.0.1:${PORT}/fetch-weather?latitude=0&longitude=0" -H "X-API-KEY: ${API_KEY}" > /dev/null 2>&1; then
    echo "Flask server detected on port ${PORT}. Here are some example API calls:"
    echo ""
    
    echo "Example 1: Fetch Weather (San Francisco)"
    echo "curl -s 'http://127.0.0.1:${PORT}/fetch-weather?latitude=37.7749&longitude=-122.4194' \\"
    echo "  -H 'X-API-KEY: ${API_KEY}' | python3 -m json.tool"
    echo ""
    
    echo "Example 2: Fetch Calendar Events (7 days)"
    echo "curl -s 'http://127.0.0.1:${PORT}/fetch-events?days=7' \\"
    echo "  -H 'X-API-KEY: ${API_KEY}' | python3 -m json.tool"
    echo ""
    
    echo "Example 3: Test without API key (should return 401)"
    echo "curl -i 'http://127.0.0.1:${PORT}/fetch-weather?latitude=37.7749&longitude=-122.4194'"
    echo ""
    
    echo "Would you like to run these tests? (y/n)"
    read -r response
    
    if [[ "$response" =~ ^[Yy]$ ]]; then
        echo ""
        echo "Testing Weather Endpoint..."
        curl -s "http://127.0.0.1:${PORT}/fetch-weather?latitude=37.7749&longitude=-122.4194" \
          -H "X-API-KEY: ${API_KEY}" | python3 -m json.tool | head -30
        
        echo ""
        echo "Testing Calendar Endpoint..."
        curl -s "http://127.0.0.1:${PORT}/fetch-events?days=7" \
          -H "X-API-KEY: ${API_KEY}" | python3 -m json.tool | head -30
        
        echo ""
        echo "Testing Auth (should fail)..."
        curl -i "http://127.0.0.1:${PORT}/fetch-weather?latitude=37.7749&longitude=-122.4194" 2>&1 | head -15
    fi
else
    echo "Server is not running on port ${PORT}. Start it with: ./start.sh"
fi
