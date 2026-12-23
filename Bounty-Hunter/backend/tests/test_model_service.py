"""Tests for the TensorFlow model service, with TensorFlow and AstroNet stubbed."""
import importlib.util
import io
import sys
import types
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("flask")
APP_PATH = Path(__file__).resolve().parents[1] / "model_service" / "app.py"


def load_app(monkeypatch, **env):
    for name in ("USE_DUMMY_MODEL", "MODEL_DIR", "MODEL_NAME", "CONFIG_NAME"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    monkeypatch.syspath_prepend(str(APP_PATH.parent))
    spec = importlib.util.spec_from_file_location("model_service_app", APP_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def stubs(monkeypatch):
    """Minimal stand-ins for the TensorFlow 1.x and AstroNet APIs the service uses."""
    seen = types.SimpleNamespace(config_name=None, hparams=None, features=None)

    class Dataset:
        @staticmethod
        def from_tensors(value):
            return value

    class Estimator:
        def predict(self, input_fn):
            seen.features = input_fn()["time_series_features"]
            yield np.array([0.7], dtype=np.float32)

    def get_model_config(model_name, config_name):
        seen.config_name = config_name
        return {"hparams": {"batch_size": 64}, "inputs": {"features": {"global_view": {"length": 3}}}}

    def create_estimator(model_class, hparams, model_dir=None):
        seen.hparams = hparams
        return Estimator()

    class ConfigDict(dict):
        def __getattr__(self, name):
            value = self[name]
            return ConfigDict(value) if isinstance(value, dict) else value

    def module(name, **attributes):
        stub = types.ModuleType(name)
        stub.__dict__.update(attributes)
        monkeypatch.setitem(sys.modules, name, stub)
        return stub

    module("tensorflow", data=types.SimpleNamespace(Dataset=Dataset))
    models = module("astronet.models", get_model_class=lambda name: name, get_model_config=get_model_config)
    estimator_util = module("astronet.util.estimator_util", create_estimator=create_estimator)
    module("astronet.util", estimator_util=estimator_util)
    module("astronet", models=models)
    configdict = module("tf_util.configdict", ConfigDict=ConfigDict)
    module("tf_util", configdict=configdict)
    return seen


@pytest.fixture
def checkpoint(tmp_path):
    (tmp_path / "model.ckpt-625.index").touch()
    (tmp_path / "model.ckpt-625.data-00000-of-00001").write_bytes(bytes(2048))
    return str(tmp_path)


def test_dummy_score_is_a_probability_and_is_flagged(monkeypatch):
    client = load_app(monkeypatch, USE_DUMMY_MODEL="true").app.test_client()
    body = client.post("/predict", json={"features": {"global_view": [[5, 7]]}}).get_json()
    assert body == {"score": 1.0, "is_placeholder": True}


@pytest.mark.parametrize("env", [{}, {"CONFIG_NAME": ""}, {"CONFIG_NAME": "local_global"}])
def test_real_model_is_loaded_whether_or_not_a_config_is_named(monkeypatch, stubs, checkpoint, env):
    service = load_app(monkeypatch, USE_DUMMY_MODEL="false", MODEL_DIR=checkpoint, **env)
    response = service.app.test_client().post("/predict", json={"features": {"global_view": [[1, 2, 3]]}})
    assert response.status_code == 200
    assert response.get_json()["score"] == pytest.approx(0.7)
    assert response.get_json()["is_placeholder"] is False
    assert stubs.config_name == "local_global"
    assert stubs.hparams == {"batch_size": 64}


def test_batch_dimension_is_added_when_missing(monkeypatch, stubs, checkpoint):
    service = load_app(monkeypatch, USE_DUMMY_MODEL="false", MODEL_DIR=checkpoint)
    service.app.test_client().post("/predict", json={"features": {"global_view": [1, 2, 3]}})
    assert stubs.features["global_view"].shape == (1, 3)


def test_missing_checkpoint_returns_503(monkeypatch, stubs, tmp_path):
    client = load_app(monkeypatch, USE_DUMMY_MODEL="false", MODEL_DIR=str(tmp_path)).app.test_client()
    response = client.post("/predict", json={"features": {"global_view": [1]}})
    assert response.status_code == 503
    assert "checkpoint" in response.get_json()["error"]


def test_weights_not_downloaded_from_git_lfs_return_503(monkeypatch, stubs, checkpoint):
    pointer = Path(checkpoint) / "model.ckpt-625.data-00000-of-00001"
    pointer.write_text("version https://git-lfs.github.com/spec/v1\n")
    client = load_app(monkeypatch, USE_DUMMY_MODEL="false", MODEL_DIR=checkpoint).app.test_client()
    response = client.post("/predict", json={"features": {"global_view": [1, 2, 3]}})
    assert response.status_code == 503
    assert "git lfs pull" in response.get_json()["error"]


def test_real_model_is_the_default(monkeypatch, stubs, checkpoint):
    assert load_app(monkeypatch, MODEL_DIR=checkpoint).USE_DUMMY is False


def test_missing_libraries_return_503(monkeypatch, checkpoint):
    client = load_app(monkeypatch, USE_DUMMY_MODEL="false", MODEL_DIR=checkpoint).app.test_client()
    response = client.post("/predict", json={"features": {"global_view": [1]}})
    assert response.status_code == 503
    assert "tensorflow" in response.get_json()["error"]


@pytest.mark.parametrize(
    "body",
    [
        {},
        [],
        {"features": []},
        {"kepler_id": 1},
        {"features": {"global_view": [1, 2]}},
        {"features": {"local_view": [1, 2, 3]}},
    ],
)
def test_malformed_request_is_a_client_error(monkeypatch, stubs, checkpoint, body):
    client = load_app(monkeypatch, USE_DUMMY_MODEL="false", MODEL_DIR=checkpoint).app.test_client()
    assert client.post("/predict", json=body).status_code == 400


# --- POST /predict_fits ---------------------------------------------------------

FORM = {"period": "10", "t0": "1", "duration": "0.5"}


def post_fits(client, filename="a.fits", **form):
    return client.post("/predict_fits", data={**form, "fits_files": [(io.BytesIO(b"data"), filename)]})


@pytest.fixture
def light_curves(monkeypatch, stubs):
    """Stub AstroNet's preprocessing and record which files it was asked to read."""
    read = []

    def read_kepler_light_curve(paths):
        assert all(Path(path).read_bytes() == b"data" for path in paths)
        read.extend(paths)
        return [np.arange(130.0, 135.0)], [np.ones(5)]

    preprocess = types.ModuleType("astronet.data.preprocess")
    preprocess.process_light_curve = lambda time, flux: (time[0], flux[0])
    preprocess.phase_fold_and_sort_light_curve = lambda time, flux, period, t0: (time, flux)
    preprocess.global_view = lambda time, flux, period: np.full(3, period)
    preprocess.local_view = lambda time, flux, period, duration: np.full(2, duration)
    data = types.ModuleType("astronet.data")
    data.preprocess = preprocess
    light_curve = types.ModuleType("light_curve")
    light_curve.kepler_io = types.SimpleNamespace(read_kepler_light_curve=read_kepler_light_curve)
    monkeypatch.setitem(sys.modules, "astronet.data", data)
    monkeypatch.setitem(sys.modules, "astronet.data.preprocess", preprocess)
    monkeypatch.setitem(sys.modules, "light_curve", light_curve)
    return read


def test_fits_files_are_preprocessed_and_scored(monkeypatch, stubs, light_curves, checkpoint):
    client = load_app(monkeypatch, USE_DUMMY_MODEL="false", MODEL_DIR=checkpoint).app.test_client()
    response = post_fits(client, **FORM)
    assert response.status_code == 200, response.get_json()
    assert response.get_json()["is_placeholder"] is False
    assert response.get_json()["views"] == {"global_view": [10, 10, 10], "local_view": [0.5, 0.5]}
    # Only the views the model is configured for are passed on.
    assert {name: view.tolist() for name, view in stubs.features.items()} == {"global_view": [[10, 10, 10]]}


def test_client_filenames_are_never_used_as_paths(monkeypatch, light_curves, checkpoint, tmp_path):
    client = load_app(monkeypatch, USE_DUMMY_MODEL="false", MODEL_DIR=checkpoint).app.test_client()
    target = tmp_path / "overwritten"
    assert post_fits(client, filename=str(target), **FORM).status_code == 200
    assert not target.exists()


@pytest.mark.parametrize(
    "times",
    [
        [130.0, 130.02, 130.02],
        [1e9, 1e9 + 0.02, 130.0],
        [130.0, 130.02, 1e9],
        [-5.0, 130.0, 130.02],
    ],
    ids=["repeated", "backwards", "too late", "negative"],
)
def test_implausible_times_are_rejected_before_processing(monkeypatch, light_curves, checkpoint, times):
    """AstroNet allocates memory for the whole time span, so a tiny file could exhaust the server."""
    client = load_app(monkeypatch, USE_DUMMY_MODEL="false", MODEL_DIR=checkpoint).app.test_client()
    kepler_io = sys.modules["light_curve"].kepler_io
    kepler_io.read_kepler_light_curve = lambda paths: ([np.array(times)], [np.ones(3)])

    def process_light_curve(time, flux):
        raise AssertionError("processed an implausible light curve")

    sys.modules["astronet.data.preprocess"].process_light_curve = process_light_curve
    response = post_fits(client, **FORM)
    assert response.status_code == 400
    assert "TIME" in response.get_json()["error"]


@pytest.mark.parametrize("form", [{}, {**FORM, "period": "0"}, {**FORM, "duration": "-1"}, {**FORM, "t0": "x"}])
def test_fits_with_bad_parameters_is_a_client_error(monkeypatch, light_curves, checkpoint, form):
    client = load_app(monkeypatch, USE_DUMMY_MODEL="false", MODEL_DIR=checkpoint).app.test_client()
    assert post_fits(client, **form).status_code == 400


def test_fits_in_dummy_mode_is_flagged(monkeypatch):
    client = load_app(monkeypatch, USE_DUMMY_MODEL="true").app.test_client()
    assert post_fits(client, **FORM).get_json() == {"score": 0.5, "is_placeholder": True}
