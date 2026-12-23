# Backend

FastAPI service that classifies Kepler threshold crossing events (TCEs). For the API reference, see the
[main README](../../README.md). For Docker and Cloud Run, see the
[deployment guide](../docs/DEPLOYMENT.md).

## Layout

| Path | Purpose |
|------|---------|
| `main.py` | API endpoints, model loading, CSV parsing and database access |
| `model_service/` | Separate Python 3.7 service that preprocesses FITS files and runs AstroNet on TensorFlow 1.x |
| `migrations/` | SQL schema and the script that applies it |
| `tools/` | Helper scripts for the database |
| `exoplanet-ml/` | AstroNet source and trained checkpoint (Git LFS) |
| `tests/` | Test suite |

## Local development

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn main:app --reload --port 8000
```

Virtual environments cannot be moved between operating systems. If `.venv` was created on another one,
delete it and create it again.

Light-curve classification also needs the model service. TensorFlow 1.x only runs on old Python versions,
so start it with Docker from the `Bounty-Hunter/` directory: `docker compose up --build model`. Then set
`MODEL_SERVICE_URL=http://localhost:8500`.

## Tests

```bash
pytest
```

The tests use stand-ins for the database, TensorFlow and AstroNet. They ignore your `.env` file, so they
never touch a real database. They check how the API behaves, not how accurate a model is.

## Configuration

All settings are optional. Set them as environment variables or in `.env` (copy `.env.example`).

| Variable | Default | Purpose |
|----------|---------|---------|
| `DATABASE_URL` | none | PostgreSQL connection string; predictions are saved when set |
| `MODEL_SERVICE_URL` | none | Address of the model service; needed for FITS uploads and `/predict_tf` |
| `CORS_ORIGINS` | `*` | Comma-separated origins allowed to call the API from a browser |

The model service has its own settings:

| Variable | Default | Purpose |
|----------|---------|---------|
| `USE_DUMMY_MODEL` | `false` | Return placeholder scores instead of loading AstroNet |
| `MODEL_DIR` | `/app/exoplanet-ml/astronet/model` | Directory containing the checkpoint |
| `MODEL_NAME` | `AstroCNNModel` | AstroNet model class |
| `CONFIG_NAME` | `local_global` | AstroNet model configuration |
