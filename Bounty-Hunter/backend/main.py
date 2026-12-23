"""Exoplanet Prediction API.

Classifies Kepler threshold crossing events (TCEs) as CANDIDATE or FALSE POSITIVE.
Tabular features are scored by the scikit-learn model in model.pkl; light curves
are scored by the TensorFlow model service at MODEL_SERVICE_URL.
"""
import csv
import io
import json
import logging
import math
import os
import pickle
import threading
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import Any, Literal

import numpy as np
import psycopg2
import psycopg2.pool
import requests
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
from sklearn.dummy import DummyClassifier

load_dotenv()

logger = logging.getLogger("uvicorn.error")

MODEL_PATH = Path(__file__).with_name("model.pkl")
MODEL_SERVICE_TIMEOUT_SECONDS = 120
POOL_SIZE = 10
ID_COLUMNS = {"kepid", "kepler_id"}

ModelType = Literal["cnn", "fc"]


# --- Model ----------------------------------------------------------------------

def placeholder_model() -> DummyClassifier:
    """A stand-in that ignores its input, so the API can run without a trained model."""
    return DummyClassifier(strategy="constant", constant=1).fit(np.zeros((2, 10)), [0, 1])


def load_model(path: Path = MODEL_PATH):
    try:
        with open(path, "rb") as f:
            loaded = pickle.load(f)
        logger.info("Loaded model from %s", path)
    except Exception as e:
        logger.warning("Could not load %s (%s)", path, e)
        loaded = placeholder_model()
    if is_placeholder(loaded):
        logger.warning(
            "model.pkl is a placeholder, so /predict and CSV predictions are not real. "
            "Light-curve predictions use the model service and are not affected."
        )
    return loaded


def is_placeholder(candidate) -> bool:
    return isinstance(candidate, DummyClassifier)


model = load_model()


def classification(label: int) -> str:
    return "CANDIDATE" if label == 1 else "FALSE POSITIVE"


def classify(rows: list[list[float]]) -> list[tuple[int, float | None]]:
    """Return (label, confidence in that label) for each row of features."""
    x = np.array(rows, dtype=float)
    try:
        labels = [int(label) for label in model.predict(x)]
        if not hasattr(model, "predict_proba"):
            return [(label, None) for label in labels]
        confidences = np.max(model.predict_proba(x), axis=1)
    except ValueError as e:
        # scikit-learn raises ValueError for a wrong feature count or invalid values.
        raise HTTPException(status_code=400, detail=f"The model rejected the features: {e}")
    return [(label, float(confidence)) for label, confidence in zip(labels, confidences)]


# --- TensorFlow model service ---------------------------------------------------

def classify_with_model_service(path: str, **request) -> tuple[int, float, dict]:
    """POST to the model service. Return (label, confidence in that label, response body)."""
    url = os.getenv("MODEL_SERVICE_URL", "").strip().rstrip("/").removesuffix("/predict")
    if not url:
        raise HTTPException(
            status_code=503,
            detail="The TensorFlow model service is not configured. Set MODEL_SERVICE_URL.",
        )
    try:
        response = requests.post(url + path, timeout=MODEL_SERVICE_TIMEOUT_SECONDS, **request)
        body = response.json()
        if not isinstance(body, dict):
            raise ValueError("the response is not a JSON object")
        if response.ok:
            score = float(body["score"])  # probability that the TCE is a planet candidate
            if not math.isfinite(score):
                raise ValueError(f"invalid score {score}")
    except (requests.RequestException, KeyError, TypeError, ValueError) as e:
        logger.error("Model service request failed: %r", e)
        raise HTTPException(status_code=502, detail="The model service did not return a score.")
    if not response.ok:
        raise HTTPException(
            status_code=response.status_code if response.status_code in (400, 503) else 502,
            detail=f"Model service error: {body.get('error')}",
        )
    label = 1 if score > 0.5 else 0
    return label, score if label == 1 else 1 - score, body


# --- Database -------------------------------------------------------------------

pool = None
pool_slots = threading.BoundedSemaphore(POOL_SIZE)


def create_pool():
    """Connect to PostgreSQL. The API still serves predictions if this fails."""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        logger.info("DATABASE_URL is not set; predictions will not be saved.")
        return None
    try:
        # Background tasks and sync endpoints run in worker threads, so the pool
        # must be the thread-safe variant.
        return psycopg2.pool.ThreadedConnectionPool(
            1, POOL_SIZE, database_url, connect_timeout=5
        )
    except psycopg2.Error as e:
        logger.error("Could not connect to the database; predictions will not be saved: %s", e)
        return None


@contextmanager
def db_connection():
    """Borrow a connection, waiting for a free one.

    psycopg2's pool raises an error instead of waiting when every connection is in use.
    """
    with pool_slots:
        conn = pool.getconn()
        try:
            yield conn
        finally:
            pool.putconn(conn)


def save_predictions(records: list[tuple[Any, str, float | None]]) -> None:
    """Insert (features, prediction, confidence) records."""
    if pool is None:
        return
    try:
        with db_connection() as conn:
            with conn.cursor() as cur:
                cur.executemany(
                    """
                    INSERT INTO predictions (input_features, prediction, confidence_score)
                    VALUES (%s, %s, %s)
                    """,
                    [(json.dumps(features), label, score) for features, label, score in records],
                )
            conn.commit()
    except Exception:
        logger.exception("Could not save predictions")


# --- CSV parsing ----------------------------------------------------------------

def is_number(cell: str) -> bool:
    try:
        float(cell)
        return True
    except ValueError:
        return False


def parse_feature_csv(text: str) -> tuple[list[str], list[list[float]]]:
    """Parse an uploaded CSV into (Kepler IDs, feature rows).

    A header row is optional. With a header, a `kepid` or `kepler_id` column is used
    as the row's ID and every other column is a feature. Blank lines and lines
    starting with `#` (as in NASA Exoplanet Archive exports) are skipped.
    """
    lines = [line.strip() for line in text.lstrip("\ufeff").splitlines()]
    lines = [line for line in lines if line and not line.startswith("#")]
    table = [next(csv.reader([line])) if "," in line else line.split() for line in lines]

    header = None
    if table and not all(is_number(cell) for cell in table[0]):
        header = [cell.strip() for cell in table.pop(0)]
    if not table:
        raise ValueError("The CSV has no data rows.")

    width = len(header or table[0])
    id_index = next(
        (i for i, name in enumerate(header or []) if name.lower() in ID_COLUMNS), None
    )
    if width == (0 if id_index is None else 1):
        raise ValueError("The CSV has no feature columns.")

    ids, rows = [], []
    for number, cells in enumerate(table, start=1):
        if len(cells) != width:
            raise ValueError(f"Data row {number} has {len(cells)} columns, expected {width}.")
        ids.append("unknown" if id_index is None else cells[id_index].strip())
        features = []
        for i, cell in enumerate(cells):
            if i == id_index:
                continue
            if not is_number(cell) or not math.isfinite(float(cell)):
                column = header[i] if header else i + 1
                raise ValueError(
                    f"Data row {number}, column {column}: {cell!r} is not a finite number."
                )
            features.append(float(cell))
        rows.append(features)
    return ids, rows


# --- Application ----------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    global pool
    pool = create_pool()
    yield
    if pool is not None:
        pool.closeall()
        pool = None


app = FastAPI(title="Exoplanet Prediction API", version="1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)


class PredictionInput(BaseModel):
    features: list[float]


class LightCurveInput(PredictionInput):
    """`features` is the 2001-bin global view; AstroNet also needs the 201-bin local view."""

    local_view: list[float] | None = None


class PredictionExport(BaseModel):
    predictions: list[dict[str, Any]]


# Endpoints that do blocking work are plain functions, so FastAPI runs them in a
# thread pool instead of stalling the event loop.

@app.get("/")
def read_root():
    return {"status": "ok", "message": "Exoplanet Prediction API is running."}


@app.get("/health")
def health():
    """Report whether the app, database and model are usable."""
    db_status = "unavailable"
    if pool is not None:
        try:
            with db_connection() as conn, conn.cursor() as cur:
                cur.execute("SELECT 1")
            db_status = "ok"
        except Exception:
            logger.exception("Database health check failed")
            db_status = "error"
    return {"status": "ok", "db": db_status, "is_placeholder": is_placeholder(model)}


@app.post("/predict")
def predict(data: PredictionInput, background_tasks: BackgroundTasks):
    """Classify one row of tabular features."""
    if not data.features:
        raise HTTPException(status_code=400, detail="Features list cannot be empty.")
    [(label, confidence)] = classify([data.features])
    prediction = classification(label)
    background_tasks.add_task(save_predictions, [(data.features, prediction, confidence)])
    return {
        "prediction": prediction,
        "confidence_score": confidence,
        "is_placeholder": is_placeholder(model),
    }


@app.post("/predict_tf")
def predict_tf(data: LightCurveInput, background_tasks: BackgroundTasks):
    """Classify one preprocessed light curve with the TensorFlow model service."""
    if not data.features:
        raise HTTPException(status_code=400, detail="Features list cannot be empty.")
    views = {"global_view": [data.features]}
    if data.local_view:
        views["local_view"] = [data.local_view]
    label, confidence, body = classify_with_model_service("/predict", json={"features": views})
    prediction = classification(label)
    background_tasks.add_task(save_predictions, [(data.features, prediction, confidence)])
    return {
        "prediction": prediction,
        "confidence_score": confidence,
        "is_placeholder": bool(body.get("is_placeholder")),
    }


@app.post("/api/predict")
def api_predict(
    background_tasks: BackgroundTasks,
    model_type: ModelType = Form("cnn"),
    csv_file: UploadFile | None = File(None),
    fits_files: list[UploadFile] = File([]),
    period: float | None = Form(None, gt=0),
    t0: float | None = Form(None),
    duration: float | None = Form(None, gt=0),
):
    """Classify every row of a CSV file, or one TCE from its Kepler FITS files.

    FITS uploads also need the model service and `period`, `t0` and `duration`, all in
    days. The Kepler catalogue lists durations in hours, so divide those by 24.
    `model_type` is accepted for the frontend; one model currently serves both types.
    """
    views = {}
    if fits_files:
        if period is None or t0 is None or duration is None:
            raise HTTPException(
                status_code=400,
                detail="FITS uploads need the 'period', 't0' and 'duration' form fields.",
            )
        if duration >= period:
            raise HTTPException(
                status_code=400,
                detail="'duration' must be shorter than 'period'. Both are in days; "
                "the Kepler catalogue lists durations in hours, so divide those by 24.",
            )
        transit = {"period": period, "t0": t0, "duration": duration}
        label, confidence, body = classify_with_model_service(
            "/predict_fits",
            data=transit,
            files=[("fits_files", (upload.filename, upload.file)) for upload in fits_files],
        )
        inputs = [{"fits_files": [upload.filename for upload in fits_files], **transit}]
        ids, results = ["unknown"], [(label, confidence)]
        views, placeholder = body.get("views") or {}, bool(body.get("is_placeholder"))
    elif csv_file is not None:
        text = csv_file.file.read().decode("utf-8", errors="replace")
        try:
            ids, inputs = parse_feature_csv(text)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        results = classify(inputs)
        placeholder = is_placeholder(model)
    else:
        raise HTTPException(status_code=400, detail="Upload a CSV file or FITS files.")

    background_tasks.add_task(
        save_predictions,
        [(row, classification(label), score) for row, (label, score) in zip(inputs, results)],
    )
    return {
        "predictions": [
            {
                "kepid": kepid,
                "prediction": label,
                "classification": classification(label),
                "confidence_score": confidence,
            }
            for kepid, (label, confidence) in zip(ids, results)
        ],
        # Uploads carry no ground-truth labels, so these cannot be computed.
        "metrics": dict.fromkeys(
            ["accuracy", "precision", "recall", "f1_score", "auc", "specificity"]
        ),
        # The preprocessed light curve that was scored; empty for tabular predictions.
        "visualizations": {name: views.get(name, []) for name in ("global_view", "local_view")},
        "is_placeholder": placeholder,
    }


@app.post("/api/download-csv")
def api_download_csv(export: PredictionExport):
    """Return the posted predictions as a CSV file."""
    optional = [
        name
        for name in ("period", "t0", "duration", "score")
        if any(name in row for row in export.predictions)
    ]
    out = io.StringIO()
    writer = csv.DictWriter(
        out,
        fieldnames=["kepid", *optional, "prediction", "classification"],
        extrasaction="ignore",
    )
    writer.writeheader()
    writer.writerows(export.predictions)
    return Response(
        content=out.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="predictions.csv"'},
    )


@app.get("/api/model-info/{model_type}")
def api_model_info(model_type: ModelType):
    """Describe the loaded model."""
    placeholder = is_placeholder(model)
    n_features = getattr(model, "n_features_in_", None)
    return {
        "model": model_type,
        "input_shape": None if n_features is None else [n_features],
        "classes": ["FALSE POSITIVE", "CANDIDATE"],
        "is_placeholder": placeholder,
        "notes": (
            "Placeholder model: predictions ignore the input."
            if placeholder
            else "Model loaded from model.pkl."
        ),
    }
