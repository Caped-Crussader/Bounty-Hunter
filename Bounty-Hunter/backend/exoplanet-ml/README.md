# AstroNet

Source code and trained checkpoint for the light-curve model. The code comes from
[google-research/exoplanet-ml](https://github.com/google-research/exoplanet-ml) and is licensed under
Apache 2.0 (see `LICENSE`). Tests and unrelated packages are left out.

Changes from the original:

- `astronet/predict.py` can score a whole CSV of TCEs with `--input_csv` and `--output_csv`.
- `astronet/label_predictions.py` is new. It sorts batch scores into three classes.

The checkpoint in `astronet/model/` was trained for 625 steps on the Kepler DR24 TCE catalogue with the
`local_global` configuration of `AstroCNNModel`.
