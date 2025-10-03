# Launch iPython (or Python) from the exoplanet-ml directory.


import matplotlib.pyplot as plt
import numpy as np
import os.path
import tensorflow as tf


KEPLER_ID = 11442793  # Kepler-90
TFRECORD_DIR = "/workspace/astronet/tfrecord"


# Helper function to find the tf.Example corresponding to a particular TCE.
def find_tce(kepid, tce_plnt_num, filenames):
  for filename in filenames:
    for record in tf.python_io.tf_record_iterator(filename):
      ex = tf.train.Example.FromString(record)
      if (ex.features.feature["kepid"].int64_list.value[0] == kepid and
          ex.features.feature["tce_plnt_num"].int64_list.value[0] == tce_plnt_num):
        print("Found {}_{} in file {}".format(kepid, tce_plnt_num, filename))
        return ex
  raise ValueError("{}_{} not found in files: {}".format(kepid, tce_plnt_num, filenames))


# Find Kepler-90 g.
filenames = tf.gfile.Glob(os.path.join(TFRECORD_DIR, "*"))
assert filenames, "No files found in {}".format(TFRECORD_DIR)
ex = find_tce(KEPLER_ID, 1, filenames)


# Plot the global and local views.
global_view = np.array(ex.features.feature["global_view"].float_list.value)
local_view = np.array(ex.features.feature["local_view"].float_list.value)
fig, axes = plt.subplots(1, 2, figsize=(20, 6))
axes[0].plot(global_view, ".")
axes[1].plot(local_view, ".")
plt.show()


# Extract arrays from tf.Example (as in the snippet above)
global_view = np.array(ex.features.feature["global_view"].float_list.value)
local_view  = np.array(ex.features.feature["local_view"].float_list.value)

# X-coordinates for scatter (index vs value)
xg = np.arange(global_view.size)
xl = np.arange(local_view.size)

# Create a wide, high-DPI figure; share y so scales match
fig, axes = plt.subplots(
    1, 2, figsize=(20, 6), dpi=200, constrained_layout=True, sharey=True
)

# Global view
axes[0].scatter(xg, global_view, s=10, alpha=0.6)
axes[0].set_title("Global view")
axes[0].set_xlabel("Index")
axes[0].set_ylabel("Flux")
axes[0].set_facecolor("#f5f5f5")
axes[0].grid(True, color="#d0d0d0", alpha=0.6)

# Local view
axes[1].scatter(xl, local_view, s=10, alpha=0.6)
axes[1].set_title("Local view")
axes[1].set_xlabel("Index")
axes[1].set_facecolor("#f5f5f5")
axes[1].grid(True, color="#d0d0d0", alpha=0.6)

# High‑resolution save (crisp export) and display
fig.savefig("g_l_views.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.show()