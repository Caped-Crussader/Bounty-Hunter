"""HTTP wrapper around the AstroNet TensorFlow 1.x model (Python 3.7).

POST /predict       JSON: {"features": {"global_view": [...], "local_view": [...]}}
POST /predict_fits  Form: Kepler light curves as `fits_files`, plus the transit's
                    `period`, `t0` and `duration` in days.

Both return {"score": <probability of a planet candidate>, "is_placeholder": <bool>}.
/predict_fits also returns the preprocessed `views` that were scored.
With USE_DUMMY_MODEL=true no TensorFlow model is loaded and the score is only a
placeholder.
"""
import glob
import os
import sys

import numpy as np
from flask import Flask, jsonify, request

from fits_preprocessing import fits_files_to_features

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'exoplanet-ml'))

MODEL_DIR = os.environ.get('MODEL_DIR') or '/app/exoplanet-ml/astronet/model'
MODEL_NAME = os.environ.get('MODEL_NAME') or 'AstroCNNModel'
CONFIG_NAME = os.environ.get('CONFIG_NAME') or 'local_global'
USE_DUMMY = os.environ.get('USE_DUMMY_MODEL', 'false').lower() in ('1', 'true', 'yes')

app = Flask(__name__)
tf = None
view_lengths = {}  # the views the loaded model needs, and their lengths


def load_estimator():
    """Create the AstroNet estimator from the checkpoint in MODEL_DIR."""
    global tf, view_lengths
    if not glob.glob(os.path.join(MODEL_DIR, '*.index')):
        raise RuntimeError('No TensorFlow checkpoint found in {}.'.format(MODEL_DIR))
    for weights in glob.glob(os.path.join(MODEL_DIR, '*.data-*')):
        if os.path.getsize(weights) < 1024:  # a Git LFS pointer, not the real file
            raise RuntimeError('The model weights are not downloaded. Run: git lfs pull')

    import tensorflow
    from astronet import models
    from astronet.util import estimator_util
    from tf_util import configdict

    tf = tensorflow
    config = configdict.ConfigDict(models.get_model_config(MODEL_NAME, CONFIG_NAME))
    view_lengths = {name: spec['length'] for name, spec in config.inputs.features.items()}
    return estimator_util.create_estimator(
        models.get_model_class(MODEL_NAME), config.hparams, model_dir=MODEL_DIR)


estimator = None
load_error = None
if USE_DUMMY:
    print('USE_DUMMY_MODEL is enabled: scores are placeholders.')
else:
    try:
        estimator = load_estimator()
        print('Loaded {} ({}) from {}'.format(MODEL_NAME, CONFIG_NAME, MODEL_DIR))
    except Exception as e:
        app.logger.exception('Could not load the model')
        load_error = 'Model not loaded: {}'.format(e)


def parse_features(data):
    """Return the request's features as float32 arrays with a batch dimension."""
    features = data.get('features') if isinstance(data, dict) else None
    if not isinstance(features, dict) or not features:
        raise ValueError("Expected a JSON object with a non-empty 'features' object.")
    arrays = {}
    for name, values in features.items():
        array = np.asarray(values, dtype=np.float32)
        if array.size == 0:
            raise ValueError("Feature '{}' is empty.".format(name))
        arrays[name] = array[np.newaxis] if array.ndim == 1 else array
    return arrays


def score_response(features, **extra):
    """Score one light curve with the TensorFlow model."""
    features = {name: view for name, view in features.items() if name in view_lengths}
    for name, length in view_lengths.items():
        if name not in features or features[name].shape != (1, length):
            return jsonify({'error': "The model needs '{}' with {} values.".format(name, length)}), 400
    try:
        predictions = estimator.predict(
            lambda: tf.data.Dataset.from_tensors({'time_series_features': features}))
        score = float(np.squeeze(next(predictions)))
    except Exception as e:
        app.logger.exception('Prediction failed')
        return jsonify({'error': 'Prediction failed: {}'.format(e)}), 500
    return jsonify({'score': score, 'is_placeholder': False, **extra})


@app.route('/predict', methods=['POST'])
def predict():
    if load_error:
        return jsonify({'error': load_error}), 503
    try:
        features = parse_features(request.get_json(force=True))
    except (TypeError, ValueError) as e:
        return jsonify({'error': str(e)}), 400
    if USE_DUMMY:
        values = features.get('global_view', next(iter(features.values())))
        return jsonify({'score': float(np.clip(np.mean(values), 0, 1)), 'is_placeholder': True})
    return score_response(features)


@app.route('/predict_fits', methods=['POST'])
def predict_fits():
    if load_error:
        return jsonify({'error': load_error}), 503
    uploads = request.files.getlist('fits_files')
    try:
        period, t0, duration = (float(request.form[name]) for name in ('period', 't0', 'duration'))
        valid = period > 0 and duration > 0 and np.all(np.isfinite([period, t0, duration]))
    except (KeyError, ValueError):
        valid = False
    if not uploads or not valid:
        return jsonify({'error': "Expected 'fits_files', 't0', and a positive 'period' and "
                                 "'duration'."}), 400
    if USE_DUMMY:
        return jsonify({'score': 0.5, 'is_placeholder': True})
    try:
        views = fits_files_to_features(uploads, period, t0, duration)
    except Exception as e:
        app.logger.exception('FITS preprocessing failed')
        return jsonify({'error': 'Could not preprocess the FITS files: {}'.format(e)}), 400
    return score_response(
        {name: view.astype(np.float32) for name, view in views.items()},
        views={name: view[0].tolist() for name, view in views.items()})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8500)
