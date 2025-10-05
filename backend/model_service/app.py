from flask import Flask, request, jsonify
import os
import sys
import traceback

# Make sure exoplanet-ml package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'exoplanet-ml'))

# Defensive imports for optional/heavy dependencies. If these packages are missing in
# the environment (for example, editor/CI without TF 1.x), importing this module
# should still succeed. Runtime endpoints that need these libs will return a 503
# with a helpful message if they're not available.
np = None
tf = None
models = None
preprocess = None
estimator_util = None
config_util = None
configdict = None

_missing_imports = []
try:
    import numpy as _np
    np = _np
except Exception as _e:
    _missing_imports.append(f'numpy: {_e}')
try:
    import tensorflow as _tf
    tf = _tf
except Exception as _e:
    _missing_imports.append(f'tensorflow: {_e}')
try:
    from astronet import models
except Exception as _e:
    models = None
    _missing_imports.append(f'astronet.models: {_e}')
try:
    from astronet.data import preprocess
except Exception as _e:
    preprocess = None
    _missing_imports.append(f'astronet.data.preprocess: {_e}')
try:
    from astronet.predict import process_single_tce_from_params
except Exception:
    # If the function cannot be imported at build time, define a thin wrapper
    def process_single_tce_from_params(feature_config, kepler_id, kepler_data_dir, period, t0, duration, save_image_path=None):
        # This fallback is only used as a placeholder; real processing requires the full package
        raise RuntimeError('process_single_tce_from_params not available in this build environment')
try:
    from astronet.util import estimator_util
except Exception as _e:
    estimator_util = None
    _missing_imports.append(f'astronet.util.estimator_util: {_e}')
try:
    from tf_util import config_util
    from tf_util import configdict
except Exception as _e:
    config_util = None
    configdict = None
    _missing_imports.append(f'tf_util: {_e}')

app = Flask(__name__)

# Expect MODEL_DIR env var pointing to checkpoint directory
MODEL_DIR = os.environ.get('MODEL_DIR', '/app/checkpoints')
MODEL_NAME = os.environ.get('MODEL_NAME', 'AstroCNNModel')
CONFIG_NAME = os.environ.get('CONFIG_NAME', None)
USE_DUMMY = os.environ.get('USE_DUMMY_MODEL', 'true').lower() in ('1','true','yes')

# We mimic the CLI flow: create estimator from checkpoints
try:
    # If checkpoints are not present, optionally run a dummy model for testing
    if USE_DUMMY:
        print('USE_DUMMY_MODEL enabled: model service will return deterministic dummy scores')
        estimator = None
    else:
        # Look for checkpoint files in MODEL_DIR
        ckpt_files = []
        try:
            for root, dirs, files in os.walk(MODEL_DIR):
                for f in files:
                    if f.endswith('.meta') or f.endswith('.index') or f == 'checkpoint':
                        ckpt_files.append(os.path.join(root, f))
        except Exception:
            ckpt_files = []

        if not ckpt_files:
            print(f'WARNING: USE_DUMMY_MODEL is false but no TF checkpoint files found in {MODEL_DIR}.')
            print('Model service will return 503 until checkpoints are provided.')
            estimator = None
            # Keep a helpful message available for requests
            missing_ckpt_message = f'No TF checkpoint files found in {MODEL_DIR}. Please mount your checkpoints there and restart the model service.'
        else:
            # Note: estimator requires TF 1.x API
            if tf is None or models is None or estimator_util is None:
                missing_ckpt_message = 'Required ML libraries (tensorflow/astronet) not importable. See logs for details.'
                print('Missing imports detected while attempting to initialize estimator:', _missing_imports)
                estimator = None
            else:
                try:
                    tf.logging.set_verbosity(tf.logging.ERROR)
                except Exception:
                    # TF may not expose logging in some builds; ignore
                    pass
                model_class = models.get_model_class(MODEL_NAME)
            # Load a default config if CONFIG_NAME provided, else expect user to set
            if CONFIG_NAME:
                config = models.get_model_config(MODEL_NAME, CONFIG_NAME)
            else:
                config = None
                estimator = estimator_util.create_estimator(model_class, config.hparams if config else None, model_dir=MODEL_DIR)
                # Warm up: no-op predict to initialize graph
                print('Model estimator initialized, model_dir=', MODEL_DIR)
                missing_ckpt_message = None
except Exception as e:
    traceback.print_exc()
    estimator = None


@app.route('/predict', methods=['POST'])
def predict():
    data = request.get_json(force=True)
    if estimator is None:
        if USE_DUMMY:
            # Return a deterministic dummy score based on kepler_id or features
            if data and 'features' in data:
                arr = data['features'].get('global_view') if isinstance(data['features'], dict) else data['features']
                # If wrapping like [features], unwrap
                if isinstance(arr, list) and len(arr) == 1 and isinstance(arr[0], list):
                    arr = arr[0]
                try:
                    score = float(np.mean(arr)) if hasattr(arr, '__iter__') else float(arr)
                except Exception:
                    score = 0.42
            else:
                score = 0.42
            return jsonify({'score': float(score)})
        # Not in dummy mode and estimator could not be initialized
        msg = globals().get('missing_ckpt_message', 'Model estimator not initialized. Provide TF 1.x checkpoints and restart the model service.')
        return jsonify({'error': msg}), 503
    # Expect input in the same format as the CLI: kepler_id, period, t0, duration or a precomputed features dict
    try:
        if 'features' in data:
            features = data['features']
            # Convert numpy lists to np arrays and ensure float32
            for k, v in features.items():
                features[k] = np.asarray(v, dtype=np.float32)

            def input_fn():
                return tf.data.Dataset.from_tensors({'time_series_features': features})

            preds = estimator.predict(input_fn)
            pred = next(preds)
            # Attempt to extract a score
            score = None
            if isinstance(pred, dict):
                for k in ('probabilities', 'probability', 'score'):
                    if k in pred:
                        score = pred[k]
                        break
            else:
                score = pred
            return jsonify({'score': float(score) if score is not None else None})

        # else, expect kepler params
        kepler_id = int(data['kepler_id'])
        period = float(data['period'])
        t0 = float(data['t0'])
        duration = float(data['duration'])
        kepler_data_dir = data.get('kepler_data_dir', '/app/kepler')

        # Process TCE into features
        features = process_single_tce_from_params(config.inputs.features, kepler_id, kepler_data_dir, period, t0, duration)
        for k in list(features.keys()):
            features[k] = np.asarray(features[k]).astype(np.float32)

        def input_fn():
            return tf.data.Dataset.from_tensors({'time_series_features': features})

        preds = estimator.predict(input_fn)
        pred = next(preds)
        score = None
        if isinstance(pred, dict):
            for k in ('probabilities', 'probability', 'score'):
                if k in pred:
                    score = pred[k]
                    break
        else:
            score = pred
        return jsonify({'score': float(score) if score is not None else None})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 400


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8500)
