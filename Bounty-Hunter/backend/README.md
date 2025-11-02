# Backend (Exoplanet Prediction API)

This README explains how to build, run, and test the backend service locally and in Docker.

## What changed
- Fixed dependency pins in `requirements.txt` so runtime packages are compatible.
- Moved developer/CLI packages to `requirements-dev.txt` to avoid runtime conflicts with `httpx`/`httpcore`.
- Dockerfile updated:
  - Base: `python:3.11-slim`
  - Installs system build packages required to compile `psycopg2` (`build-essential`, `libpq-dev`, `python3-dev`, `libffi-dev`, `libssl-dev`).
  - Installs `numpy==2.3.3` explicitly before other deps.
  - Copies `model.pkl` into the image so the app can load the model at startup.
  - Removed large/unneeded TensorFlow installs that previously caused long builds/timeouts.
- `compose.yml` updated to map host port `8000` to container port `8080` (Dockerfile runs uvicorn on port 8080).

## Quick run (Docker)
From the repository root (or `backend`), build and start the service:

PowerShell:
```
cd backend
docker compose -f compose.yml build --no-cache
docker compose -f compose.yml up -d
```

Check logs:
```
docker compose -f compose.yml logs -f api
```

Test endpoints (PowerShell examples):
```
# GET root
(Invoke-WebRequest -UseBasicParsing http://localhost:8000/).Content

# POST predict (example body)
$body = '{"features": [0.1, 0.2, 0.3, 0.4]}'
Invoke-WebRequest -UseBasicParsing -Method POST -Uri http://localhost:8000/predict -Body $body -ContentType 'application/json' | Select-Object -ExpandProperty Content
```

Expected responses:
- GET / -> {"status":"ok","message":"Exoplanet Prediction API is running."}
- POST /predict -> JSON with prediction and confidence_score

## Run in a local virtualenv (developer)
Create a venv and install runtime dependencies only:

PowerShell:
```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If you need the developer CLI tools (they may require different httpx/httpcore versions), install them into a separate dev environment:
```
# in a separate env
pip install -r requirements-dev.txt
```

## Environment variables
- The app reads `DATABASE_URL` from the environment (compose loads from `.env` if present). If no database is available the app will log a connection error but will still serve predictions (it uses the DB only to save predictions asynchronously).

## Notes and follow-ups
- I verified locally (via Docker) that endpoints respond and model predictions return JSON.
- Consider adding a Docker `HEALTHCHECK` in `compose.yml` for readiness.
- For production, consider using `psycopg2` binary wheels or a prepared base image to avoid compiling from source during builds.

If you want, I can:
- Add `backend/README.md` examples in other shells (bash),
- Add a `HEALTHCHECK` to `compose.yml`,
- Add a CI job to build the image and run the smoke tests automatically.
