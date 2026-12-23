"""Write a placeholder model.pkl that always predicts CANDIDATE.

Lets the API run before a trained model is available. The API reports
`is_placeholder: true` while this model is loaded.
"""
import os
import pickle
from pathlib import Path

import numpy as np
from sklearn.dummy import DummyClassifier

NUM_FEATURES = int(os.getenv("FEATURE_DIM", "10"))
MODEL_PATH = Path(__file__).with_name("model.pkl")

if __name__ == "__main__":
    if MODEL_PATH.exists():
        raise SystemExit(f"{MODEL_PATH} already exists; delete it first to replace it.")
    placeholder = DummyClassifier(strategy="constant", constant=1)
    placeholder.fit(np.zeros((2, NUM_FEATURES)), [0, 1])
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(placeholder, f)
    print(f"Wrote placeholder model to {MODEL_PATH}")
