# Copyright 2018 The Exoplanet ML Authors.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Generate predictions for a Threshold Crossing Event using a trained model."""

from __future__ import absolute_import
from __future__ import division
from __future__ import print_function

import argparse
import sys
import csv
import os
import traceback
import logging
import pandas as pd

import matplotlib.pyplot as plt
import numpy as _np
import numpy as np
import tensorflow as tf

from astronet import models
from astronet.data import preprocess
from astronet.util import estimator_util
from tf_util import config_util
from tf_util import configdict

# build a list of accepted kepler_id header names (lowercase)
KEP_COLS = {"kepid", "kep_id", "kep", "keplerid", "keplerid"}
PERIOD_COLS = {"tce_period ", "tce_period_err"}
T0_COLS = {"tce_time0bk", "tce_time0"}
DUR_COLS = {"tce_duration", "tce_duration_err"}

parser = argparse.ArgumentParser()

parser.add_argument(
    "--input_csv",
    type=str,
    default=None,
    help="Path to CSV file with TCE rows. Each row must contain kepler_id,period,t0,duration "
         "(header supported: kepler_id,period,t0,duration).")

parser.add_argument(
    "--output_csv",
    type=str,
    default=None,
    help="Optional path to write predictions CSV with columns: kepler_id,period,t0,duration,score.")


parser.add_argument(
    "--model", type=str, help="Name of the model class.")

parser.add_argument(
    "--config_name",
    type=str,
    help="Name of the model and training configuration. Exactly one of "
    "--config_name or --config_json is required.")

parser.add_argument(
    "--config_json",
    type=str,
    help="JSON string or JSON file containing the model and training "
    "configuration. Exactly one of --config_name or --config_json is required.")

parser.add_argument(
    "--model_dir",
    type=str,
    help="Directory containing a model checkpoint.")

parser.add_argument(
    "--kepler_data_dir",
    type=str,
    help="Base folder containing Kepler data.")

parser.add_argument(
    "--kepler_id",
    type=int,
    help="Kepler ID of the target star.")

parser.add_argument(
    "--period", type=float, help="Period of the TCE, in days.")

parser.add_argument("--t0", type=float, help="Epoch of the TCE.")

parser.add_argument(
    "--duration",
    type=float,
    help="Duration of the TCE, in days.")

parser.add_argument(
    "--output_image_file",
    type=str,
    help="If specified, path to an output image file containing feature plots. "
    "Must end in a valid image extension, e.g. png.")


def process_single_tce_from_params(feature_config, kepler_id, kepler_data_dir, period, t0, duration,
                                   save_image_path=None):
  """Process a single TCE into the features dict expected by the model.

  Returns dict like {'global_view': np.array([..]), 'local_view': np.array([..])}
  (batch dim == 1).
  """
  # Read and process the light curve (uses existing preprocess functions)
  all_time, all_flux = preprocess.read_light_curve(int(kepler_id), kepler_data_dir)
  time, flux = preprocess.process_light_curve(all_time, all_flux)
  time, flux = preprocess.phase_fold_and_sort_light_curve(time, flux, float(period), float(t0))

  features = {}
  if "global_view" in feature_config:
    global_view = preprocess.global_view(time, flux, float(period))
    features["global_view"] = _np.expand_dims(global_view, 0)  # batch dim
  if "local_view" in feature_config:
    local_view = preprocess.local_view(time, flux, float(period), float(duration))
    features["local_view"] = _np.expand_dims(local_view, 0)

  # optionally save image
  if save_image_path:
    try:
      import matplotlib.pyplot as plt
      ncols = len(features)
      fig, axes = plt.subplots(1, ncols, figsize=(10 * ncols, 5), squeeze=False)
      for i, name in enumerate(sorted(features)):
        ax = axes[0][i]
        ax.plot(features[name][0], ".")
        ax.set_title(name)
        ax.set_xlabel("Bucketized Time (days)")
        ax.set_ylabel("Normalized Flux")
      fig.tight_layout()
      fig.savefig(save_image_path, bbox_inches="tight")
      plt.close(fig)
    except Exception:
      # don't fail prediction on image save problems
      pass

  return features


def _process_tce(feature_config):
  """Reads and process the input features of a Threshold Crossing Event.

  Args:
    feature_config: ConfigDict containing the feature configurations.

  Returns:
    A dictionary of processed light curve features.

  Raises:
    ValueError: If feature_config contains features other than 'global_view'
    and 'local_view'.
  """
  if not {"global_view", "local_view"}.issuperset(feature_config.keys()):
    raise ValueError(
        "Only 'global_view' and 'local_view' features are supported.")

  # Read and process the light curve.
  all_time, all_flux = preprocess.read_light_curve(FLAGS.kepler_id,
                                                   FLAGS.kepler_data_dir)
  time, flux = preprocess.process_light_curve(all_time, all_flux)
  time, flux = preprocess.phase_fold_and_sort_light_curve(
      time, flux, FLAGS.period, FLAGS.t0)

  # Generate the local and global views.
  features = {}

  if "global_view" in feature_config:
    global_view = preprocess.global_view(time, flux, FLAGS.period)
    # Add a batch dimension.
    features["global_view"] = np.expand_dims(global_view, 0)

  if "local_view" in feature_config:
    local_view = preprocess.local_view(time, flux, FLAGS.period, FLAGS.duration)
    # Add a batch dimension.
    features["local_view"] = np.expand_dims(local_view, 0)

  # Possibly save plots.
  if FLAGS.output_image_file:
    ncols = len(features)
    fig, axes = plt.subplots(1, ncols, figsize=(10 * ncols, 5), squeeze=False)

    for i, name in enumerate(sorted(features)):
      ax = axes[0][i]
      ax.plot(features[name][0], ".")
      ax.set_title(name)
      ax.set_xlabel("Bucketized Time (days)")
      ax.set_ylabel("Normalized Flux")

    fig.tight_layout()
    fig.savefig(FLAGS.output_image_file, bbox_inches="tight")

  return features


def main(_):
  model_class = models.get_model_class(FLAGS.model)

  # Look up the model configuration.
  assert (FLAGS.config_name is None) != (FLAGS.config_json is None), (
      "Exactly one of --config_name or --config_json is required.")
  config = (
      models.get_model_config(FLAGS.model, FLAGS.config_name)
      if FLAGS.config_name else config_util.parse_json(FLAGS.config_json))
  config = configdict.ConfigDict(config)
  # Require either --input_csv OR all of kepler_id, period, t0, duration
  if not FLAGS.input_csv:
    missing = []
    if FLAGS.kepler_id is None:
        missing.append('--kepler_id')
    if FLAGS.period is None:
        missing.append('--period')
    if FLAGS.t0 is None:
        missing.append('--t0')
    if FLAGS.duration is None:
        missing.append('--duration')
    if missing:
        raise ValueError("When --input_csv is not provided you must pass: "
                         "{}".format(", ".join(missing)))
  else:
    # --input_csv provided: we do batch mode, single-TCE flags are ignored if present
    pass


  # --- Force Keras/TF default floatx to float32 BEFORE creating the estimator ---
  try:
    from tensorflow.keras import backend as K
    K.set_floatx('float32')
  except Exception:
    pass

  # Create the estimator (after setting K.floatx)
  estimator = estimator_util.create_estimator(
      model_class, config.hparams, model_dir=FLAGS.model_dir)




  # If user provided a single TCE (old behaviour) -- keep support
  if FLAGS.kepler_id is not None:
    # Read and process the single TCE (existing behaviour)
    features = _process_tce(config.inputs.features)

    # Ensure feature arrays are float32
    for key in list(features.keys()):
      val = features[key]
      try:
        if isinstance(val, _np.ndarray):
          features[key] = val.astype(_np.float32)
        else:
          features[key] = _np.asarray(val, dtype=_np.float32)
      except Exception:
        pass

    def input_fn_single():
      return tf.data.Dataset.from_tensors({"time_series_features": features})

    for predictions in estimator.predict(input_fn_single):
      assert len(predictions) == 1
      print("Prediction:", predictions[0])
    return

    # --- CSV / batch mode using pandas (replace older csv.reader code) ---
  if FLAGS.input_csv:
    inp = FLAGS.input_csv
    out = FLAGS.output_csv
    results = []

    # --- improved column detection and extraction (handles tce_time0bk etc.) ---
    # Read CSV robustly with pandas (handles headers, delimiting, quoting)
    try:
      df = pd.read_csv(inp, dtype=str)  # read everything as string so we can parse flexibly
    except Exception as e:
      raise RuntimeError("Failed to read input_csv {}: {}".format(inp, e))

    # Normalize column names mapping: original -> normalized
    norm_cols = {c: c.strip() for c in df.columns}
    normalized = {c.strip().lower().replace(' ', '').replace('-', '').replace('__','_'): c for c in df.columns}

    # Helper to find first matching original column name from a list of normalized candidates
    def find_col(candidates):
      for cand in candidates:
        # exact normalized match
        if cand in normalized:
          return normalized[cand]
      # substring match fallback
      for cand in candidates:
        for norm, orig in normalized.items():
          if cand in norm:
            return orig
      return None

    # Expanded candidate lists (include your actual header names)
    kep_candidates = ['kepid', 'keplerid', 'kepler_id', 'kep_id', 'kep']
    period_candidates = ['tce_period', 'period', 'per', 'tceperiod', 'period_days']
    t0_candidates = [
      'tce_time0bk', 'tce_rb_tcount0', 't0', 'epoch', 't0bk', 't0_bkjd', 't0bkjd', 'time0bk'
    ]
    dur_candidates = ['tce_duration', 'duration', 'dur', 'duration_days']

    kep_col = find_col(kep_candidates)
    period_col = find_col(period_candidates)
    t0_col = find_col(t0_candidates)
    dur_col = find_col(dur_candidates)

    if kep_col is None:
      raise ValueError("Could not find a kepler id column in CSV. Columns: {}".format(list(df.columns)))

    print("Using columns -> kepid: {}, period: {}, t0: {}, duration: {}".format(
      kep_col, period_col, t0_col, dur_col))

    # Iterate rows
    for idx, row in df.iterrows():
      try:
        kepler_id_raw = row.get(kep_col, "")
        kepler_id = str(kepler_id_raw).strip()
        if not kepler_id or kepler_id.lower() in ('nan','none',''):
          print("Skipping row {}: empty kepler_id".format(idx))
          continue

        # Use pandas-safe numeric parsing; coerce invalid -> NaN
        period_val = None
        t0_val = None
        dur_val = None

        if period_col:
          period_val = pd.to_numeric(row.get(period_col), errors='coerce')
        if t0_col:
          t0_val = pd.to_numeric(row.get(t0_col), errors='coerce')
        if dur_col:
          dur_val = pd.to_numeric(row.get(dur_col), errors='coerce')

        # If required fields are missing, print row preview and skip
        if pd.isna(period_val) or pd.isna(t0_val) or pd.isna(dur_val):
          print("Skipping kepler_id {} (row {}): missing or invalid period/t0/duration".format(kepler_id, idx))
          # debug preview of available columns for this row (helpful to inspect unexpected header names)
          preview = {c: row[c] for c in df.columns[:10]}  # show first 10 cols for brevity
          print("  row preview (first cols):", preview)
          continue

        # Convert numeric values to native python floats/strings as needed
        period = float(period_val)
        t0 = float(t0_val)
        duration = float(dur_val)
        if dur_col.lower() == 'tce_duration':
          duration /= 24  # The Kepler TCE catalogue lists durations in hours.

        # Prepare per-row image save path if requested and if output_image_file is a directory
        save_img = None
        if FLAGS.output_image_file and os.path.isdir(FLAGS.output_image_file):
          save_img = os.path.join(FLAGS.output_image_file, "{}.png".format(kepler_id))

        # Process TCE into features (uses preprocess functions)
        features = process_single_tce_from_params(config.inputs.features, kepler_id,
                                                  FLAGS.kepler_data_dir, period, t0, duration,
                                                  save_image_path=save_img)

        # Cast feature arrays to float32
        for key in list(features.keys()):
          val = features[key]
          try:
            if isinstance(val, _np.ndarray):
              features[key] = val.astype(_np.float32)
            else:
              features[key] = _np.asarray(val, dtype=_np.float32)
          except Exception:
            pass

        # Predict as before
        def make_input_fn(f):
          return lambda: tf.data.Dataset.from_tensors({"time_series_features": f})
        input_fn = make_input_fn(features)
        preds_iter = estimator.predict(input_fn)
        pred = next(preds_iter)

        # Extract score
        score = None
        if isinstance(pred, dict):
          for k in ('probabilities', 'probability', 'score', 'scores', 'logits'):
            if k in pred:
              val = pred[k]
              try:
                if hasattr(val, '__len__') and len(val) > 1:
                  score = float(val[1])
                else:
                  score = float(val)
                break
              except Exception:
                continue
          if score is None:
            for v in pred.values():
              try:
                score = float(v)
                break
              except Exception:
                continue
        else:
          try:
            score = float(pred)
          except Exception:
            score = None

        print("{},{},{},{},{}".format(kepler_id, period, t0, duration, score))
        results.append((kepler_id, period, t0, duration, score))

      except Exception as e:
        print("ERROR processing kepler_id:", locals().get('kepler_id', '<unknown>'), " — skipping")
        print("  error:", str(e))
        continue

    # write output CSV if requested
    if out:
      with open(out, 'w', newline='') as ofh:
        w = csv.writer(ofh)
        w.writerow(['kepler_id', 'period', 't0', 'duration', 'score'])
        for r in results:
          w.writerow(r)

    return

  # If neither single kepid nor CSV provided
  raise ValueError("Either --kepler_id or --input_csv must be provided.")

if __name__ == "__main__":
  tf.logging.set_verbosity(tf.logging.INFO)
  FLAGS, unparsed = parser.parse_known_args()
  tf.app.run(main=main, argv=[sys.argv[0]] + unparsed)
