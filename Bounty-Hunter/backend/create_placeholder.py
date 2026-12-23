import pickle
import numpy as np
from sklearn.dummy import DummyClassifier

# The number of features the real model will expect.
# Change this value if you know the exact number.
import os

# The number of features the real model will expect.
# Prefer environment override, default to 10 to match tests.
NUM_FEATURES = int(os.getenv('FEATURE_DIM', '10'))

# Create a dummy classifier that always predicts '1' (CANDIDATE)
dummy_model = DummyClassifier(strategy="constant", constant=1)

# "Train" the dummy model on data with the correct shape
X_fake = np.random.rand(10, NUM_FEATURES)
y_fake = np.random.randint(0, 2, 10)
dummy_model.fit(X_fake, y_fake)

# Save the placeholder model to model.pkl
with open("model.pkl", "wb") as f:
    pickle.dump(dummy_model, f)

print(f"Placeholder 'model.pkl' created successfully.")