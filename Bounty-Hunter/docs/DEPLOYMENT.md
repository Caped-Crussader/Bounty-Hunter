# Deployment

How to run Bounty Hunter with Docker Compose or on Google Cloud Run. Commands assume you start in the
`Bounty-Hunter/` directory unless a step says otherwise.

## Docker Compose

Requires Docker Compose 2.24 or newer, and [Git LFS](https://git-lfs.com) for the model weights.

If `docker compose` reports an unknown command or flag, the Compose plugin is missing. On Fedora, install it
with `sudo dnf install docker-compose`. Elsewhere, follow the
[official instructions](https://docs.docker.com/compose/install/linux/).

```bash
git lfs pull
docker compose up --build
```

| Service | Address | Notes |
|---------|---------|-------|
| `backend` | http://localhost:8000 | API docs at `/docs` |
| `model` | http://localhost:8500 | Runs the trained AstroNet model |
| `frontend` | http://localhost:3000 | Web interface |

To change backend settings, copy `backend/.env.example` to `backend/.env` and edit it. If browsers reach the
backend at another address, copy `.env.example` to `.env` and set `VITE_API_URL` before building.

## Models

### AstroNet (light curves)

The model service image includes the AstroNet source and trained checkpoint from `backend/exoplanet-ml/`,
so it needs no setup beyond `git lfs pull`. If the model cannot load, FITS uploads return 503 with the
reason, and `docker compose logs model` has the details.

To develop without TensorFlow, copy `.env.example` to `.env` and set `USE_DUMMY_MODEL=true`. Scores are
then placeholders, marked `"is_placeholder": true`.

### `model.pkl` (tabular features)

No trained model exists for tabular features yet. To add one, place a scikit-learn classifier at
`backend/model.pkl` before building the image. It must predict `1` for a candidate and `0` for a false
positive. If the file is missing, the image build generates a placeholder that always predicts
`CANDIDATE`.

`model.pkl` is ignored by git, so copy it to each machine that builds the image. Only load pickle files
you trust: unpickling can run arbitrary code.

`"is_placeholder"` in the `/health` response shows whether this model is a placeholder. It does not
describe AstroNet.

## Database

PostgreSQL is optional. Without it the API still serves predictions but does not save them.

1. Set `DATABASE_URL` in `backend/.env`. Any PostgreSQL host works, including Cloud SQL and Supabase.
2. Create the table:

   ```bash
   docker compose run --rm backend python migrations/apply_migrations.py
   ```

`/health` reports `"db": "ok"` when the connection works.

## Google Cloud Run

You need the [gcloud CLI](https://cloud.google.com/sdk/docs/install) and a project with billing enabled.

### 1. Set up the project

```bash
export PROJECT_ID=your-project-id
export REGION=us-central1
export REPO=$REGION-docker.pkg.dev/$PROJECT_ID/bounty-hunter

gcloud auth login
gcloud config set project $PROJECT_ID
gcloud services enable run.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com
gcloud artifacts repositories create bounty-hunter --repository-format=docker --location=$REGION
gcloud auth configure-docker $REGION-docker.pkg.dev
```

### 2. Store the database URL as a secret

Skip this step, and the `--set-secrets` flag below, if you are not using a database.

```bash
printf '%s' 'postgresql://user:password@host:5432/dbname' | \
  gcloud secrets create DATABASE_URL --data-file=-
```

The Cloud Run service account needs the *Secret Manager Secret Accessor* role on this secret.

### 3. Build and deploy the model service

```bash
git lfs pull
docker build --platform linux/amd64 -t $REPO/model -f backend/model_service/Dockerfile backend
docker push $REPO/model

gcloud run deploy bounty-hunter-model \
  --image $REPO/model \
  --region $REGION \
  --port 8500 \
  --memory 2Gi \
  --allow-unauthenticated

MODEL_URL=$(gcloud run services describe bounty-hunter-model --region $REGION --format 'value(status.url)')
```

This service must allow unauthenticated requests because the backend does not send Google credentials.

### 4. Build and deploy the backend

Build the image locally. `gcloud builds submit` and `gcloud run deploy --source` skip files listed in
`.gitignore`, so they would leave out `model.pkl` and deploy the placeholder model instead.

```bash
docker build --platform linux/amd64 -t $REPO/backend backend
docker push $REPO/backend

gcloud run deploy bounty-hunter-backend \
  --image $REPO/backend \
  --region $REGION \
  --memory 1Gi \
  --set-env-vars MODEL_SERVICE_URL=$MODEL_URL \
  --set-secrets DATABASE_URL=DATABASE_URL:latest \
  --allow-unauthenticated
```

`--allow-unauthenticated` makes the API public. To limit which websites can call it from a browser, use
`--set-env-vars MODEL_SERVICE_URL=$MODEL_URL,CORS_ORIGINS=https://your-frontend.example`.

### 5. Check the deployment

```bash
URL=$(gcloud run services describe bounty-hunter-backend --region $REGION --format 'value(status.url)')
curl $URL/health
gcloud run services logs read bounty-hunter-backend --region $REGION --limit 50
```

### 6. Build and deploy the frontend

```bash
docker build --platform linux/amd64 -t $REPO/frontend --build-arg VITE_API_URL=$URL frontend
docker push $REPO/frontend

gcloud run deploy bounty-hunter-frontend \
  --image $REPO/frontend \
  --region $REGION \
  --port 80 \
  --allow-unauthenticated
```

`VITE_API_URL` is written into the files at build time, so setting it with `--set-env-vars` has no effect.
Rebuild the image if the backend address changes.

Cloud Run rejects requests larger than 32 MiB. A star with all 17 quarters of long-cadence data is about
8 MB, so this only matters for much larger uploads.

## Before going live

- A FITS upload returns `"is_placeholder": false`.
- `/health` returns `"is_placeholder": false`, if you use tabular features.
- No `.env` file is committed: `git ls-files | grep -E '\.env$'` prints nothing.
- `CORS_ORIGINS` lists only your own sites.
