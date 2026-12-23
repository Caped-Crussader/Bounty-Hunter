import os

# Set before `main` is imported: load_dotenv() does not override existing
# variables, so a developer's .env can never point the tests at a real service.
os.environ["DATABASE_URL"] = ""
os.environ["MODEL_SERVICE_URL"] = ""

import numpy as np
import pytest
from fastapi.testclient import TestClient

import main


class RecordingModel:
    """Predicts CANDIDATE when the first feature is positive; records its input."""

    n_features_in_ = 3

    def __init__(self):
        self.rows = []

    def predict(self, x):
        x = np.asarray(x)
        if x.shape[1] != self.n_features_in_:
            raise ValueError(f"X has {x.shape[1]} features, expecting {self.n_features_in_}")
        self.rows.extend(x.tolist())
        return (x[:, 0] > 0).astype(int)

    def predict_proba(self, x):
        positive = np.asarray(x)[:, 0] > 0
        return np.where(positive[:, None], [[0.2, 0.8]], [[0.9, 0.1]])


@pytest.fixture
def model(monkeypatch):
    recording_model = RecordingModel()
    monkeypatch.setattr(main, "model", recording_model)
    return recording_model


@pytest.fixture
def client():
    return TestClient(main.app, raise_server_exceptions=False)
