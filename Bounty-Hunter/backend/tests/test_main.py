import csv
import io
import json
import threading
import time

import numpy as np
import pytest
import requests

import main


def upload_csv(client, text):
    return client.post("/api/predict", files={"csv_file": ("tces.csv", text, "text/csv")})


def upload_fits(client, **form):
    return client.post("/api/predict", files=[("fits_files", ("a.fits", b"x"))], data=form)


@pytest.fixture
def model_service(monkeypatch):
    """Replace the HTTP call to the model service and record what was sent."""

    class Service:
        def __init__(self):
            self.status, self.reply, self.calls = 200, {"score": 0.02}, []

        def post(self, url, timeout, **kwargs):
            self.calls.append((url, kwargs))
            response = requests.Response()
            response.status_code = self.status
            response._content = json.dumps(self.reply).encode()
            return response

    service = Service()
    monkeypatch.setenv("MODEL_SERVICE_URL", "http://model:8500")
    monkeypatch.setattr(main.requests, "post", service.post)
    return service


# --- Service status -----------------------------------------------------------

def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "Exoplanet Prediction API is running."}


def test_health_reports_database_and_placeholder_model(client, monkeypatch):
    monkeypatch.setattr(main, "model", main.placeholder_model())
    assert client.get("/health").json() == {
        "status": "ok",
        "db": "unavailable",
        "is_placeholder": True,
    }


def test_health_does_not_leak_database_errors(client, monkeypatch):
    class BrokenPool:
        def getconn(self):
            raise RuntimeError("could not connect to secret-host.example")

    monkeypatch.setattr(main, "pool", BrokenPool())
    response = client.get("/health")
    assert response.json()["db"] == "error"
    assert "secret-host" not in response.text


def test_model_info(client, model):
    body = client.get("/api/model-info/cnn").json()
    assert body["model"] == "cnn"
    assert body["input_shape"] == [3]
    assert body["is_placeholder"] is False


def test_model_info_rejects_unknown_type(client):
    assert client.get("/api/model-info/banana").status_code == 422


# --- POST /predict ------------------------------------------------------------

def test_predict_candidate(client, model):
    response = client.post("/predict", json={"features": [1, 2, 3]})
    assert response.status_code == 200
    assert response.json() == {
        "prediction": "CANDIDATE",
        "confidence_score": 0.8,
        "is_placeholder": False,
    }


def test_predict_false_positive(client, model):
    body = client.post("/predict", json={"features": [-1, 2, 3]}).json()
    assert body["prediction"] == "FALSE POSITIVE"
    assert body["confidence_score"] == 0.9


def test_predict_flags_placeholder_model(client, monkeypatch):
    monkeypatch.setattr(main, "model", main.placeholder_model())
    assert client.post("/predict", json={"features": [1] * 10}).json()["is_placeholder"] is True


def test_predict_rejects_empty_features(client):
    response = client.post("/predict", json={"features": []})
    assert response.status_code == 400
    assert response.json() == {"detail": "Features list cannot be empty."}


def test_predict_wrong_feature_count_is_a_client_error(client, model):
    response = client.post("/predict", json={"features": [1, 2]})
    assert response.status_code == 400
    assert "2 features" in response.json()["detail"]


def test_confidence_is_null_when_the_model_has_no_probabilities(client, monkeypatch):
    class LabelsOnly:
        def predict(self, x):
            return np.ones(len(x), dtype=int)

    monkeypatch.setattr(main, "model", LabelsOnly())
    assert client.post("/predict", json={"features": [1]}).json()["confidence_score"] is None


# --- POST /api/predict with CSV -------------------------------------------------

def test_csv_with_header_classifies_every_row(client, model):
    response = upload_csv(client, "kepid,period,t0,duration\n111,1.5,2,3\n222,-1.5,5,6\n")
    assert response.status_code == 200
    assert response.json()["predictions"] == [
        {"kepid": "111", "prediction": 1, "classification": "CANDIDATE", "confidence_score": 0.8},
        {"kepid": "222", "prediction": 0, "classification": "FALSE POSITIVE", "confidence_score": 0.9},
    ]
    assert model.rows == [[1.5, 2, 3], [-1.5, 5, 6]]


@pytest.mark.parametrize("text", ["1,2,3", "1 2 3\n", "# comment\n\n1,2,3\r\n", "\ufeff1,2,3\n"])
def test_csv_without_header(client, model, text):
    assert upload_csv(client, text).status_code == 200
    assert model.rows == [[1, 2, 3]]


@pytest.mark.parametrize(
    "text, message",
    [
        ("", "no data rows"),
        ("kepid,a,b,c\n", "no data rows"),
        ("a,b,c\n1,oops,3\n", "oops"),
        ("a,b,c\n1,nan,3\n", "nan"),
        ("1,2,3\n4,5\n", "columns"),
        ("kepid\n111\n", "no feature columns"),
    ],
)
def test_bad_csv_is_rejected_with_a_reason(client, model, text, message):
    response = upload_csv(client, text)
    assert response.status_code == 400
    assert message in response.json()["detail"]
    assert model.rows == []


def test_api_predict_requires_a_file(client):
    assert client.post("/api/predict", data={"model_type": "cnn"}).status_code == 400


def test_metrics_are_null_without_ground_truth(client, model):
    metrics = upload_csv(client, "1,2,3").json()["metrics"]
    assert set(metrics) == {"accuracy", "precision", "recall", "f1_score", "auc", "specificity"}
    assert set(metrics.values()) == {None}


# --- POST /api/predict with FITS ------------------------------------------------

FITS_FORM = {"period": "1.5", "t0": "0", "duration": "0.1"}


def test_fits_files_are_scored_by_the_model_service(client, model_service):
    response = upload_fits(client, **FITS_FORM)
    assert response.status_code == 200
    [prediction] = response.json()["predictions"]
    assert prediction["classification"] == "FALSE POSITIVE"
    assert prediction["confidence_score"] == pytest.approx(0.98)
    [(url, sent)] = model_service.calls
    assert url == "http://model:8500/predict_fits"
    assert sent["data"] == {"period": 1.5, "t0": 0.0, "duration": 0.1}
    assert [name for name, _ in sent["files"]] == ["fits_files"]


def test_fits_response_includes_the_light_curve_views(client, model_service):
    views = {"global_view": [0.0, -1.0], "local_view": [-1.0]}
    model_service.reply = {"score": 0.9, "views": views}
    assert upload_fits(client, **FITS_FORM).json()["visualizations"] == views


def test_visualizations_are_empty_without_a_light_curve(client, model):
    empty = {"global_view": [], "local_view": []}
    assert upload_csv(client, "1,2,3").json()["visualizations"] == empty


def test_fits_requires_transit_parameters(client, model_service):
    assert upload_fits(client).status_code == 400
    assert model_service.calls == []


def test_fits_rejects_non_positive_period(client, model_service):
    assert upload_fits(client, period="0", t0="0", duration="1").status_code == 422


def test_fits_rejects_a_duration_in_hours(client, model_service):
    """The Kepler catalogue lists durations in hours, which are easy to pass by mistake."""
    response = upload_fits(client, period="0.759", t0="132.157", duration="2.336")
    assert response.status_code == 400
    assert "hours" in response.json()["detail"]
    assert model_service.calls == []


def test_fits_needs_the_model_service(client):
    response = upload_fits(client, **FITS_FORM)
    assert response.status_code == 503
    assert "MODEL_SERVICE_URL" in response.json()["detail"]


@pytest.mark.parametrize("service_status, status", [(400, 400), (503, 503), (500, 502)])
def test_model_service_errors_keep_their_meaning(client, model_service, service_status, status):
    model_service.status, model_service.reply = service_status, {"error": "the reason"}
    response = upload_fits(client, **FITS_FORM)
    assert response.status_code == status
    assert "the reason" in response.json()["detail"]


# --- POST /predict_tf ---------------------------------------------------------

@pytest.mark.parametrize("url", ["http://model:8500", "http://model:8500/", "http://model:8500/predict"])
def test_predict_tf_accepts_base_or_full_url(client, model_service, monkeypatch, url):
    monkeypatch.setenv("MODEL_SERVICE_URL", url)
    assert client.post("/predict_tf", json={"features": [1, 2]}).status_code == 200
    assert model_service.calls[0][0] == "http://model:8500/predict"


@pytest.mark.parametrize(
    "score, label, confidence",
    [(0.02, "FALSE POSITIVE", 0.98), (0.0, "FALSE POSITIVE", 1.0), (0.9, "CANDIDATE", 0.9)],
)
def test_predict_tf_confidence_is_for_the_predicted_class(
    client, model_service, score, label, confidence
):
    model_service.reply = {"score": score, "is_placeholder": True}
    body = client.post("/predict_tf", json={"features": [1, 2]}).json()
    assert body["prediction"] == label
    assert body["confidence_score"] == pytest.approx(confidence)
    assert body["is_placeholder"] is True


def test_predict_tf_sends_both_views(client, model_service):
    client.post("/predict_tf", json={"features": [1, 2], "local_view": [3]})
    assert model_service.calls[0][1]["json"] == {
        "features": {"global_view": [[1, 2]], "local_view": [[3]]}
    }


def test_predict_tf_missing_score_is_an_error_not_a_false_positive(client, model_service):
    model_service.reply = {"score": None}
    assert client.post("/predict_tf", json={"features": [1]}).status_code == 502


def test_predict_tf_unreachable_service(client, monkeypatch):
    def post(*args, **kwargs):
        raise requests.ConnectionError("refused")

    monkeypatch.setenv("MODEL_SERVICE_URL", "http://model:8500")
    monkeypatch.setattr(main.requests, "post", post)
    assert client.post("/predict_tf", json={"features": [1]}).status_code == 502


def test_predict_tf_not_configured(client):
    assert client.post("/predict_tf", json={"features": [1]}).status_code == 503


# --- CSV export -----------------------------------------------------------------

def test_download_csv_returns_real_csv(client):
    rows = [{"kepid": "1", "prediction": 1, "classification": "CANDIDATE"}]
    response = client.post("/api/download-csv", json={"predictions": rows})
    assert response.headers["content-type"].startswith("text/csv")
    assert list(csv.reader(io.StringIO(response.text))) == [
        ["kepid", "prediction", "classification"],
        ["1", "1", "CANDIDATE"],
    ]


def test_download_csv_rejects_unknown_payload(client):
    assert client.post("/api/download-csv", json={"results": []}).status_code == 422


def test_download_csv_includes_transit_columns_when_present(client):
    row = {
        "kepid": "1", "period": 2.5, "t0": 130, "duration": 0.1,
        "score": 0.9, "prediction": 1, "classification": "CONFIRMED", "extra": "dropped",
    }
    response = client.post("/api/download-csv", json={"predictions": [row]})
    assert list(csv.reader(io.StringIO(response.text))) == [
        ["kepid", "period", "t0", "duration", "score", "prediction", "classification"],
        ["1", "2.5", "130", "0.1", "0.9", "1", "CONFIRMED"],
    ]


# --- Saving predictions -------------------------------------------------------

class FakePool:
    """Mimics psycopg2's pool: hands out one connection and records inserts."""

    def __init__(self):
        self.inserts, self.returned, self.lock = [], 0, threading.Lock()

    def getconn(self):
        return self

    def putconn(self, conn):
        self.returned += 1

    def cursor(self):
        return self

    def commit(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def executemany(self, sql, rows):
        self.inserts.extend(rows)


def test_every_csv_row_is_saved(client, model, monkeypatch):
    pool = FakePool()
    monkeypatch.setattr(main, "pool", pool)
    upload_csv(client, "1,2,3\n-1,5,6\n")
    assert pool.inserts == [
        ("[1.0, 2.0, 3.0]", "CANDIDATE", 0.8),
        ("[-1.0, 5.0, 6.0]", "FALSE POSITIVE", 0.9),
    ]
    assert pool.returned == 1


def test_pool_is_safe_to_share_between_threads(monkeypatch):
    created = {}
    monkeypatch.setenv("DATABASE_URL", "postgresql://example")
    monkeypatch.setattr(
        main.psycopg2.pool, "ThreadedConnectionPool", lambda *a, **k: created.setdefault("pool", object())
    )
    assert main.create_pool() is created["pool"]


def test_saving_waits_for_a_free_connection(monkeypatch):
    """psycopg2's pool raises when it is exhausted, which would lose predictions."""

    class LimitedPool(FakePool):
        in_use = 0

        def getconn(self):
            with self.lock:
                if self.in_use >= main.POOL_SIZE:
                    raise main.psycopg2.pool.PoolError("connection pool exhausted")
                self.in_use += 1
            return self

        def putconn(self, conn):
            with self.lock:
                self.in_use -= 1

        def commit(self):
            time.sleep(0.005)

    pool = LimitedPool()
    monkeypatch.setattr(main, "pool", pool)
    count = main.POOL_SIZE * 4
    threads = [
        threading.Thread(target=main.save_predictions, args=([([i], "CANDIDATE", 1.0)],))
        for i in range(count)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(pool.inserts) == count
