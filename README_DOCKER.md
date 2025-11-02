# Running the project with Docker Compose

This file describes how to run the frontend, backend and model service together using Docker Compose.

1. Copy the sample env file for backend and edit any variables you need:

   cp backend/.env.sample backend/.env

2. Build and start everything (from project root):

   docker compose build --no-cache
   docker compose up -d

3. Frontend will be available on http://localhost:3000 (or port mapped in compose)
   Backend API will be available at http://localhost:8000

Notes:
- The backend image exposes Uvicorn on container port 8080. The compose file maps host 8000 -> container 8080.
- The frontend is configured to talk to backend via the internal network name `backend` (VITE_API_URL=http://backend:8080). When running locally outside Docker, set VITE_API_URL to http://localhost:8000.
- The model service is set to use a dummy model by default (USE_DUMMY_MODEL=true) so it works without TensorFlow checkpoints. To use a real model, mount `checkpoints/` and set `USE_DUMMY_MODEL=false`.

Enabling real model service (TF checkpoints)
-------------------------------------------

1. Place your TensorFlow 1.x checkpoint files under the repository `checkpoints/` directory (for example `checkpoints/model.ckpt-625.*`). The model service expects the checkpoint files to be available at `/app/checkpoints` inside the container.

2. Set the `USE_DUMMY_MODEL` environment variable to `false` in a top-level `.env` file (or export it in your shell) so Docker Compose will start the model service in real mode:

   Example `.env` (in repo root):

   USE_DUMMY_MODEL=false

3. Rebuild and restart the stack:

   docker compose build --no-cache
   docker compose up -d

4. Check the model service logs to ensure the estimator initialized and checkpoints were found:

   docker compose logs -f model

Notes:
- TensorFlow 1.x and its dependencies are pinned in `backend/model_service/requirements.txt`. Building the image may be slow and require sufficient disk space (TF 1.x and scientific libs are large).
- If the model fails to initialize because of missing Python packages, consider running the model service in a separate environment with the `working-requirements.txt` from `backend/exoplanet-ml` or using a prebuilt image that already includes TF 1.x.

Troubleshooting:
- If you get DB connection errors, either provide a running Postgres instance and set `DATABASE_URL` appropriately, or leave it unset — the backend will still serve predictions but skip saving to DB.

