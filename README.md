# TRMNL Calendar Plugin

Flask application that exposes TRMNL-friendly endpoints for calendar events and weather. It fetches an iCal feed, normalises events (including recurring entries), and proxies weather data from Open-Meteo. The service now supports both local development and containerised deployments.

## Features
- Calendar endpoint with recurrence expansion and chronological sorting.
- Weather endpoint backed by cached Open-Meteo requests.
- API key guard on both endpoints.
- Docker and non-Docker workflows using the same code base.

## Configuration
Environment variables drive runtime behaviour. Copy the template and update the values before running locally or in Docker:

```sh
cp .env.example .env
# edit .env with your ICAL_URL and API_KEY
```

| Variable | Description |
| --- | --- |
| `ICAL_URL` | Public iCal URL (iCloud, Google, etc.). |
| `API_KEY` | Shared secret sent as `X-API-KEY`. |
| `WEATHER_CACHE_DIR` | Directory for cached weather responses (defaults to `.cache`). |
| `LOG_LEVEL` | Logging verbosity (`INFO`, `DEBUG`, ...). |

## Local Development (no Docker)

### Quick Start
The easiest way to start the development server:
```sh
./start.sh
```

This script will:
- Create `.env` from `.env.example` if it doesn't exist
- Set up a Python virtual environment
- Install all dependencies
- Start Gunicorn on port 9680 (same as production)

### Manual Setup
If you prefer to set up manually:
```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
export $(grep -v '^#' .env | xargs)  # load env vars
gunicorn -w 2 -b "0.0.0.0:9680" --reload --log-level info wsgi:app
```

- Adjust `WEATHER_CACHE_DIR` in `.env` if you prefer a different cache location.

## Docker Deployment
```sh
docker compose build
docker compose up -d
```

- Exposes `http://<host>:9680`.
- Persists weather cache in `./data/cache`.
- Review `docker-compose.yml` for optional overrides.

## Endpoints
- `GET /fetch-events?days=<int>` — returns JSON for the TRMNL calendar card.
- `GET /fetch-weather?latitude=<float>&longitude=<float>` — returns current/today/tomorrow forecasts.
- Both endpoints require the `X-API-KEY` header matching your `.env`.

## Testing

### Quick Test
Run the test suite and get example API calls:
```sh
./test.sh
```

This script will:
- Run all unit tests with pytest
- Provide example curl commands for testing endpoints
- Optionally run live API tests if the server is running

### Manual Testing
Run pytest directly:
```sh
source .venv/bin/activate
pytest -v
```

### API Testing Examples
```sh
# Test weather endpoint (San Francisco)
curl -s 'http://127.0.0.1:9680/fetch-weather?latitude=37.7749&longitude=-122.4194' \
  -H 'X-API-KEY: your-api-key' | python3 -m json.tool

# Test calendar endpoint (7 days)
curl -s 'http://127.0.0.1:9680/fetch-events?days=7' \
  -H 'X-API-KEY: your-api-key' | python3 -m json.tool
```

Tests exercise the calendar parser, ensuring recurring events expand and sort correctly.

## Project Structure
```
app/
  __init__.py          # Flask app factory
  config.py            # Environment-driven settings
  routes/              # Flask blueprints
  services/            # Calendar & weather helpers
wsgi.py                # Gunicorn entrypoint
```
