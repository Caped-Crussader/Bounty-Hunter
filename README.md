# Bounty Hunter

An exoplanet candidate classifier built for the NASA Space Apps Challenge 2025.

Bounty Hunter takes Kepler threshold crossing events (TCEs), the periodic dips in a star's brightness that
may be caused by an orbiting planet, and classifies each one as `CANDIDATE` or `FALSE POSITIVE`. It has a
React web interface and a FastAPI backend, with a TensorFlow service that runs our trained
[AstroNet](https://github.com/google-research/exoplanet-ml), the convolutional network from Google Research.

<img width="854" height="480" alt="Screenshot of Bounty Hunter" src="https://github.com/user-attachments/assets/b5d3fc99-7213-4946-824a-0f0acb7712ab" />

## Results

Measured on 1,574 held-out TCEs from the Kepler DR24 catalogue, 360 of them labelled as planet candidates:

| Accuracy | Precision | Recall | AUC |
|----------|-----------|--------|-----|
| 96.3% | 90.0% | 94.4% | 0.989 |

## Project status

This is a hackathon prototype. Light-curve classification works end to end, but some parts are not ready:

| Part | Status |
|------|--------|
| Web interface | Working |
| Light-curve classification from FITS files | Working, with the trained AstroNet model |
| Saving predictions to PostgreSQL | Working, optional |
| Classification from tabular features (JSON or CSV) | Placeholder only: no trained `model.pkl` exists yet, so it always predicts `CANDIDATE` |

Responses contain `"is_placeholder": true` whenever a prediction did not come from a trained model.

## Quick start

You need [Git LFS](https://git-lfs.com) to download the model weights, and
[Docker Compose](https://docs.docker.com/compose/install/) 2.24 or newer.

```bash
git lfs install
git clone https://github.com/Caped-Crussader/Bounty-Hunter.git
cd Bounty-Hunter/Bounty-Hunter
docker compose up --build
```

Then open http://localhost:3000 for the web interface, or http://localhost:8000/docs for the API.

Or run only the backend, without light-curve classification, with Python 3.11 or newer:

```bash
cd Bounty-Hunter/Bounty-Hunter/backend
pip install -r requirements.txt
uvicorn main:app --port 8000
```

## Using the web interface

1. Export the signals you want to check from the
   [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) TCE table as a CSV file. It needs the
   `kepid`, `tce_period`, `tce_time0bk` and `tce_duration` columns.
2. Put the long-cadence FITS files (`kplr*_llc.fits`) for the same stars in one folder. Subfolders are fine.
3. Upload both and select **Run analysis**. Signals without matching FITS files are left out.

You can then inspect each light curve, move the classification thresholds and export the results. Expect
about 5 seconds per signal for a star with all 17 quarters of data.

The interface labels scores above the upper threshold as "Confirmed". That describes the score only:
confirming a planet takes follow-up observations.

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Service status |
| `GET` | `/health` | Status of the app, database and model |
| `POST` | `/predict` | Classify one row of features (JSON) |
| `POST` | `/predict_tf` | Classify one preprocessed light curve (JSON) |
| `POST` | `/api/predict` | Classify every row of a CSV file, or one TCE from FITS files |
| `POST` | `/api/download-csv` | Convert predictions to a CSV file |
| `GET` | `/api/model-info/{model_type}` | Model details (`cnn` or `fc`) |

### Classify a light curve

Upload the Kepler FITS files for one star, with the transit's period, epoch and duration in days:

```bash
curl -X POST http://localhost:8000/api/predict \
  -F "fits_files=@kplr003529290-2009166043257_llc.fits" \
  -F "fits_files=@kplr003529290-2009259160929_llc.fits" \
  -F period=13.7281 -F t0=143.553 -F duration=0.2206
```

The response also contains the two preprocessed light-curve views under `visualizations`.

Repeat `fits_files` for each file; more quarters of data give a more reliable result. The Kepler catalogue
lists `tce_duration` in hours, so divide it by 24. Passing hours makes real candidates look like false
positives.

If you have already preprocessed the light curve, send it to `/predict_tf` as JSON: `features` is the
2001-value global view and `local_view` is the 201-value local view.

### Classify one row

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"features": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]}'
```

```json
{
  "prediction": "CANDIDATE",
  "confidence_score": 1.0,
  "is_placeholder": true
}
```

`confidence_score` is the probability of the predicted class, not the probability of a planet.

### Classify a CSV file

```bash
curl -X POST http://localhost:8000/api/predict -F "csv_file=@tces.csv"
```

Each row is one TCE. The header is optional. A `kepid` or `kepler_id` column is used as the row's ID, and
every other column must be a numeric feature, in the order the model was trained on. Lines starting with
`#` are skipped.

`metrics` values in the response are `null`, because accuracy cannot be measured without known labels.

## Repository layout

```
Bounty-Hunter/
├── backend/             FastAPI service, tests and migrations
│   ├── exoplanet-ml/    AstroNet source and trained checkpoint (Git LFS)
│   └── model_service/   TensorFlow 1.x service
├── docs/DEPLOYMENT.md   Docker Compose, models, database and Google Cloud Run
├── frontend/            React web interface
└── docker-compose.yml
```

See the [backend](Bounty-Hunter/backend/README.md) and [frontend](Bounty-Hunter/frontend/README.md) READMEs
for local development and tests, and the [deployment guide](Bounty-Hunter/docs/DEPLOYMENT.md) for running it elsewhere.

## Credits

The web interface is built on a mock-up contributed by
[Pratik Bhandare](https://github.com/a-dev-enture) in
[#1](https://github.com/Caped-Crussader/Bounty-Hunter/pull/1).
