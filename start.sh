#!/usr/bin/env bash

# TRMNL Calendar Plugin - Local Development Startup Script

set -e

echo "Starting TRMNL Calendar Plugin..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "Warning: .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "Error: Please edit .env file with your ICAL_URL and API_KEY before continuing."
    exit 1
fi

# Check if virtual environment exists
if [ ! -d .venv ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source .venv/bin/activate

# Install/upgrade dependencies
echo "Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements-dev.txt

# Load environment variables
echo "Loading environment variables..."
export $(grep -v '^#' .env | xargs)

# Use port 9680 (same as production)
PORT="${PORT:-9680}"

echo "Starting Gunicorn server on port ${PORT}..."
echo "Server available at: http://127.0.0.1:${PORT}"
echo "API Key: ${API_KEY}"
echo ""
echo "Available endpoints:"
echo "  GET /fetch-events?days=<int>"
echo "  GET /fetch-weather?latitude=<float>&longitude=<float>"
echo "  (Both require X-API-KEY header)"
echo ""
echo "Press CTRL+C to stop the server"
echo ""

# Start Gunicorn with auto-reload for development
gunicorn -w 2 -b "0.0.0.0:${PORT}" --reload --log-level info wsgi:app
