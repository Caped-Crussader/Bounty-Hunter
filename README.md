# 🪐 Bounty Hunter

> **Exoplanet candidate classifier and inference pipeline — built for the NASA Space Apps Challenge 2025.**

Bounty Hunter is an end-to-end ML application that classifies Kepler light curve data to identify potential exoplanet candidates. It wraps a retrained [AstroNet](https://github.com/google-research/exoplanet-ml) CNN model in a FastAPI service, pairs it with a React frontend, and ships everything in Docker.


<img width="854" height="480" alt="c_b_h" src="https://github.com/user-attachments/assets/93016439-3608-4bcd-a2a5-f3616a819f11" />


---

## ✨ Features

- **AstroNet-based CNN** — classifies Kepler TCEs as `CANDIDATE` or `FALSE POSITIVE`
- **Dual input modes** — single JSON prediction or bulk CSV/FITS upload
- **Light curve visualisation** — returns SVG global- and local-view plots per prediction
- **Metrics endpoint** — accuracy, precision, recall, F1, and AUC per batch
- **PostgreSQL logging** — every prediction is persisted (degrades gracefully without a DB)
- **Interactive API docs** — Swagger UI at `/docs`, ReDoc at `/redoc`

---

## 🏗️ Architecture

```
Bounty-Hunter/
├── backend/          # FastAPI ML service (Python, TensorFlow 1.x)
│   ├── Dockerfile
│   └── compose.yml
└── frontend/         # React + TypeScript UI (Vite)
    ├── Dockerfile
    └── docker-compose.yml
```

---

## 🔌 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | API info |
| `GET` | `/health` | Health check (app + database) |
| `POST` | `/predict` | Single prediction (JSON features) |
| `POST` | `/predict_tf` | TensorFlow service proxy |
| `POST` | `/api/predict` | Batch prediction (CSV/FITS upload) |
| `GET` | `/api/model-info/{modelType}` | Model metadata (`cnn` or `fc`) |
| `GET` | `/api/light-curve/{image_name}` | SVG light curve plot |
| `POST` | `/api/download-csv` | Export predictions as CSV |

### Example — single prediction

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"features": [0.1, 0.2, ..., 0.n]}'
```

```json
{
  "prediction": "CANDIDATE",
  "confidence": 0.9973
}
```

---

## 🚀 Quickstart

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) & Docker Compose
- (Optional) Python 3.8+ and Node 18+ for local development

### Run with Docker

```bash
# Backend
cd backend
docker build -t bounty-hunter-backend .
docker run -p 8000:8080 bounty-hunter-backend

# Frontend (separate terminal)
cd frontend
docker build -t bounty-hunter-frontend .
docker run -p 3000:80 bounty-hunter-frontend
```

Visit `http://localhost:3000` for the UI, or `http://localhost:8000/docs` for the API explorer.

### Local development (without Docker)

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

---

## ⚙️ Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | PostgreSQL connection string | No (degrades gracefully) |
| `VITE_API_URL` | Backend base URL for the frontend | Yes (frontend) |
| `TF_SERVICE_URL` | URL of the TensorFlow inference service | No |

---

## ☁️ Cloud Deployment (Google Cloud Run)

```bash
# Backend
cd backend
gcloud builds submit --tag gcr.io/YOUR_PROJECT/bounty-hunter-backend
gcloud run deploy bounty-hunter-backend \
  --image gcr.io/YOUR_PROJECT/bounty-hunter-backend \
  --set-env-vars DATABASE_URL=postgresql://...

# Frontend
cd frontend
gcloud builds submit --tag gcr.io/YOUR_PROJECT/bounty-hunter-frontend
gcloud run deploy bounty-hunter-frontend \
  --image gcr.io/YOUR_PROJECT/bounty-hunter-frontend \
  --set-env-vars VITE_API_URL=https://your-backend-url
```

---

## 🧪 Testing

Three test suites, 36 tests, 100% pass rate.

```bash
cd backend
pytest tests/
```

| Suite | Tests | Status |
|-------|-------|--------|
| Comprehensive random tests | 22 | ✅ |
| Deployment validation | 6 | ✅ |
| Integration tests | 8 | ✅ |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| ML model | AstroNet CNN (TensorFlow 1.x) |
| Backend | FastAPI, Python |
| Database | PostgreSQL |
| Frontend | React, TypeScript, Vite |
| Containerisation | Docker, Docker Compose |

---

## 📄 License

This project was built for the **NASA Space Apps Challenge 2025**. See `LICENSE` for details.
