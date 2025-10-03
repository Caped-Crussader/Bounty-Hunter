# Launch iPython (or Python) from the exoplanet-ml directory.


from light_curve import kepler_io
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns  

KEPLER_DATA_DIR = "/workspace/astronet/kepler/"
KEPLER_ID = 11442793  # Kepler-90.


# Read the light curve.
file_names = kepler_io.kepler_filenames(KEPLER_DATA_DIR, KEPLER_ID)
assert file_names, "Failed to find .fits files in {}".format(KEPLER_DATA_DIR)
all_time, all_flux = kepler_io.read_kepler_light_curve(file_names)
print("Read light curve with {} segments".format(len(all_time)))


sns.set_style("whitegrid")           # grid + light background
sns.set_context("talk")              # larger fonts for titles/labels


# Segment 4
fig, ax = plt.subplots(figsize=(16, 5), dpi=200, constrained_layout=True)  # replace layout=...
ax.scatter(all_time[3], all_flux[3], s=12, alpha=0.7)  # smaller, semi-transparent points
ax.set_title("Kepler-90 Q4: Brightness vs Time")
ax.set_xlabel("Time (days)")
ax.set_ylabel("Brightness")
ax.set_facecolor("#f5f5f5")
ax.grid(True, color="#d0d0d0", alpha=0.6)
fig.savefig("kepler90_segment4_hi.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.show()

# If constrained_layout isn't supported in the env, fall back to:
# fig, ax = plt.subplots(figsize=(16, 5), dpi=200)
# ... plotting commands ...
# fig.tight_layout()  # fallback
# fig.savefig("kepler90_segment4_hi.png", dpi=300, bbox_inches="tight", facecolor="white")

# All segments (normalized)
all_flux = [f / np.median(f) for f in all_flux]
t = np.concatenate(all_time)
y = np.concatenate(all_flux)

fig, ax = plt.subplots(figsize=(16, 5), dpi=200, constrained_layout=True)
ax.scatter(t, y, s=8, alpha=0.6)
ax.set_title("Kepler-90: Brightness vs Time (all segments)")
ax.set_xlabel("Time (days)")
ax.set_ylabel("Relative Brightness")
ax.set_facecolor("#f5f5f5")
ax.grid(True, color="#d0d0d0", alpha=0.6)
fig.savefig("kepler90_all_hi.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.show()