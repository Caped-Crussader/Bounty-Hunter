#!/usr/bin/env python3
"""
Label Astronet predictions as CONFIRMED / CANDIDATE / FP
based on Gaussian Mixture Model thresholds.
"""

import numpy as np
import pandas as pd
from sklearn.mixture import GaussianMixture
import scipy.stats as st
import matplotlib.pyplot as plt
import os

# ---------------- CONFIG ----------------
INPUT_CSV  = "/workspace/astronet/predictions_batch.csv"   # your predictions file
OUTPUT_CSV = "/workspace/astronet/predictions_labeled.csv" # output file
DELTA = 0.05  # width of the "candidate" band around the GMM intersection
PLOT_PATH = "/workspace/astronet/score_distribution/score_distribution.png"   # optional plot
# ----------------------------------------

def fit_gmm_threshold(scores):
    """Fit a 2-component Gaussian Mixture Model to scores and find intersection threshold."""
    gm = GaussianMixture(n_components=2, covariance_type='full', random_state=42)
    gm.fit(scores.reshape(-1, 1))

    means = gm.means_.ravel()
    covs = gm.covariances_.ravel()
    weights = gm.weights_.ravel()

    # Build PDFs
    xs = np.linspace(0, 1, 10001)
    pdf0 = weights[0] * st.norm.pdf(xs, loc=means[0], scale=np.sqrt(covs[0]))
    pdf1 = weights[1] * st.norm.pdf(xs, loc=means[1], scale=np.sqrt(covs[1]))

    # Find intersection point
    ix = np.argmin(np.abs(pdf0 - pdf1))
    threshold = xs[ix]

    return threshold, means, covs, weights, xs, pdf0, pdf1

def label_scores(df, scores, t_cut, delta):
    """Assign CONFIRMED / CANDIDATE / FP labels based on thresholds."""
    t_high = min(1.0, t_cut + delta)
    t_low  = max(0.0, t_cut - delta)

    labels = []
    for s in scores:
        if s >= t_high:
            labels.append("CONFIRMED")
        elif s <= t_low:
            labels.append("FALSE POSITIVE")
        else:
            labels.append("CANDIDATE")

    df["label"] = labels
    df["threshold_cut"] = t_cut
    df["t_low"] = t_low
    df["t_high"] = t_high

    print(f"✅ GMM intersection threshold: {t_cut:.4f}")
    print(f"   -> t_low={t_low:.4f}, t_high={t_high:.4f}")
    print("Label counts:")
    print(df["label"].value_counts())

    return df, (t_low, t_cut, t_high)

def plot_distribution(scores, xs, pdf0, pdf1, t_cut, savepath):
    """Plot the score histogram + GMM PDFs and threshold."""
    plt.figure(figsize=(8, 5))
    plt.hist(scores, bins=50, density=True, alpha=0.5, label="Scores histogram")
    plt.plot(xs, pdf0, label="GMM Component 1", lw=2)
    plt.plot(xs, pdf1, label="GMM Component 2", lw=2)
    plt.axvline(t_cut, color="k", linestyle="--", label=f"Threshold = {t_cut:.3f}")
    plt.xlabel("Prediction Score")
    plt.ylabel("Density")
    plt.title("Score Distribution with GMM Components")
    plt.legend()
    plt.tight_layout()
    plt.savefig(savepath, dpi=150)
    print(f"📈 Saved plot to: {savepath}")

def main():
    if not os.path.exists(INPUT_CSV):
        raise FileNotFoundError(f"Input CSV not found: {INPUT_CSV}")

    df = pd.read_csv(INPUT_CSV)
    if "score" not in df.columns:
        raise ValueError("Input CSV must contain a 'score' column with model predictions.")

    scores = df["score"].astype(float).values
    t_cut, means, covs, weights, xs, pdf0, pdf1 = fit_gmm_threshold(scores)
    df_labeled, (t_low, t_cut, t_high) = label_scores(df, scores, t_cut, DELTA)

    # Save labeled CSV
    df_labeled.to_csv(OUTPUT_CSV, index=False)
    print(f"💾 Saved labeled CSV to: {OUTPUT_CSV}")

    # Optional plot
    plot_distribution(scores, xs, pdf0, pdf1, t_cut, PLOT_PATH)

if __name__ == "__main__":
    main()
