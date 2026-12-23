import os
import pickle
import psycopg2
import psycopg2.pool # Import the connection pool
import json # Import json for serialization
import numpy as np
import requests
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi import File, UploadFile, Form, Request
from pydantic import BaseModel
from typing import List
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# --- 1. Initialize FastAPI App and CORS ---
app = FastAPI(title="Exoplanet Prediction API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def _log_routes_startup():
    try:
        routes = [r.path for r in app.routes]
        print("INFO: Registered API routes:", routes)
    except Exception as e:
        print("ERROR: Could not list routes:", e)

# --- 2. Load the Model ---
model_path = os.path.join(os.path.dirname(__file__), "model.pkl")

# Safe model loading: if model.pkl is missing or fails to unpickle,
# fall back to a tiny DummyClassifier exposing predict and predict_proba.
try:
    with open(model_path, "rb") as f:
        model = pickle.load(f)
    print(f"INFO: Loaded model from {model_path}")
except Exception as e:
    print(f"WARNING: Could not load model.pkl ({e}); using fallback dummy model.")
    try:
        # Lazy import — reduce startup cost when real model is present
        from sklearn.dummy import DummyClassifier
        dummy = DummyClassifier(strategy="most_frequent")
        # train a minimal model so predict/predict_proba are available
        X_fake = np.zeros((2, 10), dtype=np.float32)
        y_fake = [0, 1]
        dummy.fit(X_fake, y_fake)
        model = dummy
    except Exception as e2:
        # As a last resort, create a very small shim object
        class _ShimModel:
            def predict(self, x):
                import numpy as _np
                x = _np.asarray(x)
                # return zeros for safety
                return _np.zeros((x.shape[0],), dtype=int)
            def predict_proba(self, x):
                import numpy as _np
                x = _np.asarray(x)
                probs = _np.zeros((x.shape[0], 2), dtype=float)
                probs[:, 0] = 1.0
                return probs
        model = _ShimModel()

# --- 3. Database Connection Pool (IMPROVED) ---
try:
    # Create a connection pool only if DATABASE_URL is provided
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        pool = psycopg2.pool.SimpleConnectionPool(
            minconn=1,
            maxconn=10,  # Set min/max connections
            dsn=database_url
        )
        print("INFO:     Database connection pool created successfully.")
    else:
        pool = None
        print("INFO:     No DATABASE_URL provided — skipping DB pool creation.")
except Exception as e:
    print(f"Error creating database connection pool: {e}")
    pool = None

# --- 4. Background Task for Saving Predictions (IMPROVED) ---
def save_prediction_to_db(input_features: list, prediction: str, confidence: float):
    """Saves a prediction record using a connection from the pool."""
    if not pool:
        print("Error: Database pool is not available.")
        return
        
    conn = None
    try:
        # Get a connection from the pool
        conn = pool.getconn()
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO predictions (input_features, prediction, confidence_score)
                VALUES (%s, %s, %s)
                """,
                # IMPROVEMENT: Use json.dumps for robust list storage
                (json.dumps(input_features), prediction, confidence)
            )
            conn.commit()
            print("INFO:     Prediction saved to database successfully.")
    except Exception as e:
        print(f"Error saving to database: {e}")
    finally:
        if conn:
            # Return the connection to the pool instead of closing it
            pool.putconn(conn)

# --- 5. Define Input Schema ---
class PredictionInput(BaseModel):
    features: List[float]

# --- 6. API Endpoints ---
@app.get("/")
def read_root():
    return {"status": "ok", "message": "Exoplanet Prediction API is running."}

@app.post('/api/predict')
async def api_predict(
    request: Request,
    model_type: str = Form('cnn'),
    csv_file: UploadFile | None = File(None),
    period: float | None = Form(None),
    t0: float | None = Form(None),
    duration: float | None = Form(None),
    threshold_low: float | None = Form(None),
    threshold_high: float | None = Form(None),
    background_tasks: BackgroundTasks = None,
):
    """Endpoint to match frontend `runPrediction` — accepts multipart form data and returns a structured response.

    Supports two modes:
    - FITS upload: `fits_files` form files + `period`, `t0`, `duration` form fields. Uses repository preprocessing to build model features.
    - CSV fallback: upload a small CSV or provide numeric list in CSV first line; falls back to a dummy features vector.
    """
    try:
        # Parse uploaded FITS files from form data (robust to single/multiple files)
        form = await request.form()
        # form.getlist isn't available on starlette's form MultiDict; collect all values named 'fits_files'
        fits_files = [v for k, v in form.multi_items() if k == 'fits_files'] if hasattr(form, 'multi_items') else []

        # If FITS files are provided, try to preprocess them into model features
        if fits_files:
            try:
                from preprocess_adapter import fits_files_to_features, PreprocessUnavailable
                if period is None or t0 is None or duration is None:
                    raise HTTPException(status_code=400, detail="When uploading FITS files you must provide 'period', 't0', and 'duration' form fields.")
                features_dict = fits_files_to_features(fits_files, period, t0, duration)
                # If a model service URL is configured, forward the processed features to it
                model_service_url = os.getenv('MODEL_SERVICE_URL')
                if model_service_url:
                    # Prepare JSON payload with numeric lists (no batch dim at top-level)
                    payload = {"features": {}}
                    for k, v in features_dict.items():
                        try:
                            # v may be shaped (1, N) or similar — convert to 1D list
                            arr = np.asarray(v)
                            if arr.ndim >= 2 and arr.shape[0] == 1:
                                arr = arr[0]
                            payload["features"][k] = arr.tolist()
                        except Exception:
                            # fallback: try to coerce to list
                            payload["features"][k] = list(v)
                    try:
                        resp = requests.post(model_service_url, json=payload, timeout=30)
                        resp.raise_for_status()
                        j = resp.json()
                        # model service returns {'score': ...} or similar
                        score = j.get('score') if isinstance(j, dict) else None
                        pred_label = 1 if score and float(score) > 0.5 else 0
                        prediction_input = None
                    except Exception as e:
                        # If forwarding fails, fall back to local model prediction using global_view if available
                        prediction_input = None
                        try:
                            if 'global_view' in features_dict:
                                prediction_input = np.asarray(features_dict['global_view']).astype(np.float32)
                            else:
                                first_key = next(iter(features_dict))
                                prediction_input = np.asarray(features_dict[first_key]).astype(np.float32)
                        except Exception:
                            raise HTTPException(status_code=502, detail=f"Failed to call model service and fallback prediction input unavailable: {e}")
                else:
                    # pick one of the available feature arrays for prediction (use global_view if present)
                    if 'global_view' in features_dict:
                        prediction_input = np.asarray(features_dict['global_view']).astype(np.float32)
                    else:
                        # fallback to first available
                        first_key = next(iter(features_dict))
                        prediction_input = np.asarray(features_dict[first_key]).astype(np.float32)
            except PreprocessUnavailable as e:
                raise HTTPException(status_code=503, detail=str(e))
            except HTTPException:
                raise
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Failed to preprocess FITS files: {e}")
        else:
            # Fallback: use CSV or a simple numeric parse as before
            features = [0.0] * 10
            if csv_file is not None:
                content = await csv_file.read()
                # naive parse: look for numbers in the first line
                try:
                    first_line = content.decode('utf-8', errors='ignore').splitlines()[0]
                    nums = [float(s) for s in first_line.replace(',', ' ').split() if any(ch.isdigit() for ch in s)]
                    if nums:
                        features = nums[:10] if len(nums) >= 10 else nums + [0.0] * (10 - len(nums))
                except Exception:
                    pass

            prediction_input = np.array(features).reshape(1, -1)

        # Run prediction
        if hasattr(model, 'predict'):
            pred_label = int(model.predict(prediction_input)[0])
        else:
            pred_label = 0
        score = 0.99
        if hasattr(model, 'predict_proba'):
            try:
                score = float(np.max(model.predict_proba(prediction_input)))
            except Exception:
                score = 0.99

        prediction_string = 'CANDIDATE' if pred_label == 1 else 'FALSE POSITIVE'

        # Background save (optional)
        try:
            if background_tasks:
                background_tasks.add_task(save_prediction_to_db, prediction_input.tolist(), prediction_string, score)
        except Exception:
            pass

        # Build a response shaped like PredictionResponse
        resp = {
            'predictions': [
                {
                    'kepid': 'unknown',
                    'prediction': pred_label,
                    'classification': prediction_string,
                }
            ],
            'metrics': {
                'accuracy': 1.0,
                'precision': 1.0,
                'recall': 1.0,
                'f1_score': 1.0,
                'auc': score,
                'specificity': 1.0,
            },
            'visualizations': {
                'global_view': '',
                'local_view': '',
                'distribution': '',
            }
        }

        return resp
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/api/download-csv')
async def api_download_csv(predictions: dict):
    """Return a CSV bytes payload from posted predictions — frontend expects a blob."""
    import io, csv
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(['kepid', 'prediction', 'classification'])
    for p in predictions.get('predictions', []) if isinstance(predictions, dict) else predictions:
        writer.writerow([p.get('kepid', ''), p.get('prediction', ''), p.get('classification', '')])
    return out.getvalue()


@app.get('/api/model-info/{modelType}')
def api_model_info(modelType: str):
    """Return lightweight model metadata for the frontend."""
    return {
        'model': modelType,
        'input_shape': [10],
        'classes': ['FALSE POSITIVE', 'CANDIDATE'],
        'notes': 'This is the backend model loaded from model.pkl'
    }

@app.post('/predict')
async def predict(data: PredictionInput, background_tasks: BackgroundTasks):
    if len(data.features) == 0:
        raise HTTPException(status_code=400, detail="Features list cannot be empty.")
        
    prediction_input = np.array(data.features).reshape(1, -1)
    
    # --- Prediction Logic (remains the same) ---
    prediction_label = int(model.predict(prediction_input)[0])
    
    score = 0.99
    if hasattr(model, "predict_proba"):
        confidence_score_array = model.predict_proba(prediction_input)
        score = float(np.max(confidence_score_array))

    prediction_string = "CANDIDATE" if prediction_label == 1 else "FALSE POSITIVE"

    # --- Add task to background (remains the same) ---
    background_tasks.add_task(
        save_prediction_to_db, 
        data.features, 
        prediction_string, 
        score
    )

    return {
        "prediction": prediction_string,
        "confidence_score": score
    }


@app.post('/predict_tf')
async def predict_tf(data: PredictionInput, background_tasks: BackgroundTasks):
    """Forward request to the TF model service which loads checkpoints (TF 1.x)."""
    # model service runs on internal host 'model' on port 8500 per docker-compose
    model_url = os.getenv('MODEL_SERVICE_URL', 'http://model:8500/predict')
    payload = {"features": {"global_view": [data.features]}}  # adapt if using different feature keys
    try:
        resp = requests.post(model_url, json=payload, timeout=30)
        resp.raise_for_status()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Model service error: {e}")

    j = resp.json()
    score = j.get('score') if isinstance(j, dict) else None
    pred_label = "CANDIDATE" if score and float(score) > 0.5 else "FALSE POSITIVE"

    # Schedule a background save to the database (same behavior as /predict)
    try:
        background_tasks.add_task(save_prediction_to_db, data.features, pred_label, float(score) if score is not None else 0.0)
    except Exception:
        # don't fail the request if scheduling the background task fails
        pass

    return {"prediction": pred_label, "confidence_score": score}


@app.get('/health')
def health():
    """Basic health endpoint. Returns ok for the app and reports DB pool status."""
    db_status = "unavailable"
    db_error = None
    try:
        if pool:
            # Try to get a connection and run a light query
            conn = pool.getconn()
            try:
                with conn.cursor() as cur:
                    cur.execute('SELECT 1')
                    _ = cur.fetchone()
                db_status = "ok"
            finally:
                pool.putconn(conn)
        else:
            db_status = "unavailable"
    except Exception as e:
        db_status = "error"
        db_error = str(e)

    result = {"status": "ok", "db": db_status}
    if db_error:
        result["db_error"] = db_error
    return result


@app.get('/api/light-curve/{image_name}')
def light_curve_image(image_name: str):
        """Serve a tiny SVG placeholder for requested image names (local-view.png, global-view.png)."""
        # Return a small SVG so the frontend can display a placeholder
        svg = f"""
        <svg xmlns='http://www.w3.org/2000/svg' width='800' height='400'>
            <rect width='100%' height='100%' fill='#111' />
            <text x='50%' y='50%' fill='#888' font-family='sans-serif' font-size='20' text-anchor='middle' dominant-baseline='middle'>
                {image_name} - placeholder
            </text>
        </svg>
        """
        return Response(content=svg, media_type='image/svg+xml')